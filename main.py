import os
from src.core.llm import LightningLLM
from src.core.planner import ExecutionPlanner
from src.tools.tools import Toolbox
from src.sandbox.sandbox import SandboxManager
from src.core.agent_brain import AgentBrain

def stream_print(data):
    print(f"\n[STREAM] {data['type'].upper()}: {data['content']}")

def main():
    api_key = os.getenv("LIGHTNING_API_KEY", "your-api-key")

    # Initialize components
    planner = ExecutionPlanner()
    # Use a real Docker Sandbox if available, else Mock for local test
    # In production: sandbox = SandboxManager(workspace_dir="./workspace")
    class DummySandbox:
        def read_file(self, p): return "print('hello')"
        def write_file(self, p, c): pass
        def execute(self, cmd, t):
            if "pytest" in cmd: return 0, "PASSED"
            return 0, "ok"

    sandbox = DummySandbox()
    toolbox = Toolbox(sandbox, planner=planner)
    llm = LightningLLM(api_key=api_key)

    brain = AgentBrain(llm, toolbox, planner)

    user_request = "Fix the bug in the math module and ensure all tests pass."
    print(f"Starting Agent for: {user_request}")

    # For a real run, this would interact with Lightning AI
    # brain.run_cycle(user_request, stream_callback=stream_print)

if __name__ == "__main__":
    main()
