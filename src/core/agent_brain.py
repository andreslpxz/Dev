import json
import re
from typing import List, Dict, Any, Optional, Callable
from src.core.llm import BaseLLM
from src.core.planner import ExecutionPlanner, TaskStatus
from src.tools.tools import Toolbox

class AgentBrain:
    def __init__(self, llm: BaseLLM, toolbox: Toolbox, planner: ExecutionPlanner):
        self.llm = llm
        self.toolbox = toolbox
        self.planner = planner
        self.history: List[Dict[str, str]] = []
        self.system_prompt = (
            "You are an elite autonomous SWE Agent. You use ReAct logic: Thought, Action, Observation, Critic.\n"
            "Tools available:\n"
            "1. read_file(path=\"file.py\", line_start=1, line_end=10)\n"
            "2. edit_file(path=\"file.py\", search_string=\"old\", replace_string=\"new\")\n"
            "3. execute_bash(command=\"ls -l\", timeout=30)\n\n"
            "ALWAYS respond in this format:\n"
            "Thought: <your reasoning>\n"
            "Action: <tool_name>(<args>)\n"
            "Critic: <evaluation of previous result>\n\n"
            "If you have finished the task, use Action: finish()"
        )
        self.max_history_len = 10

    def run_cycle(self, user_input: str, stream_callback: Optional[Callable] = None):
        # Initial Planning
        if stream_callback:
            stream_callback({"type": "status", "content": "Generating execution plan..."})

        plan_msg = [
            {"role": "system", "content": "You are a senior software architect. Break down the user request into a clear DAG of technical tasks. Format: 'Task N: Description'"},
            {"role": "user", "content": user_input}
        ]
        plan_resp = self.llm.complete(plan_msg)
        self._parse_and_populate_planner(plan_resp)

        if stream_callback:
            stream_callback({"type": "plan", "content": self.planner.get_plan_summary()})

        while True:
            next_tasks = self.planner.get_next_runnable_tasks()
            if not next_tasks:
                break

            for task in next_tasks:
                if stream_callback:
                    stream_callback({"type": "status", "content": f"Executing task: {task.id}"})

                success = self._execute_task(task, stream_callback)
                if success:
                    self.planner.update_task_status(task.id, TaskStatus.COMPLETED)
                else:
                    self.planner.update_task_status(task.id, TaskStatus.FAILED)
                    if stream_callback:
                        stream_callback({"type": "error", "content": f"Task {task.id} failed after retries."})

    def _parse_and_populate_planner(self, plan_text: str):
        task_pattern = re.compile(r"Task (\d+): (.*)")
        matches = task_pattern.findall(plan_text)
        prev_id = None
        for tid, desc in matches:
            deps = [f"task_{prev_id}"] if prev_id else []
            self.planner.add_task(f"task_{tid}", desc, dependencies=deps)
            prev_id = tid

    def _execute_task(self, task: Any, stream_callback: Optional[Callable]) -> bool:
        self.planner.update_task_status(task.id, TaskStatus.RUNNING)
        step = 0
        while step < 12:
            messages = [{"role": "system", "content": self.system_prompt}]
            messages.extend(self._get_summarized_history())
            messages.append({"role": "user", "content": f"GOAL: {task.description}\nCONTEXT: Workspace ready. What is your next step?"})

            response = self.llm.complete(messages)
            thought = self._extract_field(response, "Thought")
            action = self._extract_field(response, "Action")

            if stream_callback:
                stream_callback({"type": "thought", "content": thought})
                stream_callback({"type": "action", "content": action})

            if not action or "finish()" in action:
                return True

            observation = self._run_tool(action)
            if stream_callback:
                stream_callback({"type": "observation", "content": observation})

            # Record in history
            self.history.append({"role": "assistant", "content": response})
            self.history.append({"role": "user", "content": f"Observation: {observation}"})

            # Check for errors that trigger System 2 reasoning
            if self._is_error(observation):
                if stream_callback:
                    stream_callback({"type": "system2", "content": "Error detected. Triggering System 2 Reasoning..."})

                success = self._system_2_debug(task, observation, stream_callback)
                if success:
                    return True
                # If System 2 fails, we continue the main loop or it might fail the task

            step += 1
        return False

    def _is_error(self, observation: str) -> bool:
        lower_obs = observation.lower()
        return "error" in lower_obs or "fail" in lower_obs or "exception" in lower_obs or "exit code" in lower_obs

    def _run_tool(self, action_str: str) -> str:
        try:
            if "read_file" in action_str:
                path = re.search(r'path="([^"]+)"', action_str).group(1)
                start = re.search(r'line_start=(\d+)', action_str)
                end = re.search(r'line_end=(\d+)', action_str)
                return self.toolbox.read_file(
                    path,
                    line_start=int(start.group(1)) if start else None,
                    line_end=int(end.group(1)) if end else None
                )
            elif "edit_file" in action_str:
                path = re.search(r'path="([^"]+)"', action_str).group(1)
                search = re.search(r'search_string="([^"]+)"', action_str).group(1)
                replace = re.search(r'replace_string="([^"]+)"', action_str).group(1)
                return self.toolbox.edit_file(path, search, replace)
            elif "execute_bash" in action_str:
                cmd = re.search(r'command="([^"]+)"', action_str).group(1)
                return self.toolbox.execute_bash(cmd)
        except Exception as e:
            return f"Tool Execution Error: {str(e)}"
        return f"Unknown Action format: {action_str}"

    def _system_2_debug(self, task: Any, error_msg: str, stream_callback: Optional[Callable]) -> bool:
        # Generate 3 hypotheses
        hyp_prompt = [
            {"role": "system", "content": "You are a debugging expert. Analyze the error and provide 3 distinct hypotheses to fix it. Format: H1: <hyp>, H2: <hyp>, H3: <hyp>"},
            {"role": "user", "content": f"Task: {task.description}\nError: {error_msg}"}
        ]
        hyp_resp = self.llm.complete(hyp_prompt)
        hypotheses = re.findall(r"H\d: (.*)", hyp_resp)

        for i, hyp in enumerate(hypotheses[:3]):
            branch_name = f"fix-{task.id}-h{i+1}"
            if stream_callback:
                stream_callback({"type": "system2", "content": f"Testing Hypothesis {i+1}: {hyp}"})

            # Isolation: Create temporary branch
            self.toolbox.execute_bash(f"git checkout -b {branch_name}")

            # Attempt to apply fix based on hypothesis
            fix_prompt = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"Hypothesis: {hyp}\nApply the fix now using edit_file."}
            ]
            fix_resp = self.llm.complete(fix_prompt)
            fix_action = self._extract_field(fix_resp, "Action")
            self._run_tool(fix_action)

            # Validate with tests
            test_res = self.toolbox.execute_bash("pytest")
            if "PASSED" in test_res or "100%" in test_res:
                if stream_callback:
                    stream_callback({"type": "system2", "content": f"Hypothesis {i+1} SUCCEEDED. Merging..."})
                self.toolbox.execute_bash("git add . && git commit -m 'Fix validated via System 2'")
                self.toolbox.execute_bash("git checkout main && git merge " + branch_name)
                return True

            # Rollback
            if stream_callback:
                stream_callback({"type": "system2", "content": f"Hypothesis {i+1} FAILED. Rolling back."})
            self.toolbox.execute_bash("git checkout main")
            self.toolbox.execute_bash(f"git branch -D {branch_name}")

        return False

    def _extract_field(self, text: str, field: str) -> str:
        # Improved extraction to handle multiline content
        match = re.search(rf"{field}:\s*(.*?)(?=\n[A-Z][a-z]+:|$)", text, re.DOTALL)
        return match.group(1).strip() if match else ""

    def _get_summarized_history(self) -> List[Dict[str, str]]:
        if len(self.history) > self.max_history_len:
            summary_msg = [
                {"role": "system", "content": "Summarize the following interaction into a concise state update for the agent."},
                {"role": "user", "content": str(self.history[:-4])}
            ]
            summary = self.llm.complete(summary_msg)
            return [{"role": "assistant", "content": f"HISTORY SUMMARY: {summary}"}] + self.history[-4:]
        return self.history
