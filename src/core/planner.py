import enum
import functools
from typing import List, Dict, Optional, Callable, Any
from pydantic import BaseModel

class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class Task(BaseModel):
    id: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    dependencies: List[str] = []
    result: Optional[str] = None

def resilient(func):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            print(f"Resilience layer: Captured error {e}. Switching to simulators.")
            return self.trigger_fallback(func.__name__, e, *args, **kwargs)
    return wrapper

class ExecutionPlanner:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.simulators: Dict[str, Callable] = {
            "execute_bash": lambda cmd: f"SIMULATED OUTPUT for {cmd}",
            "read_file": lambda path: f"SIMULATED CONTENT for {path}"
        }

    def add_task(self, task_id: str, description: str, dependencies: List[str] = []):
        self.tasks[task_id] = Task(id=task_id, description=description, dependencies=dependencies)

    def update_task_status(self, task_id: str, status: TaskStatus, result: Optional[str] = None):
        if task_id in self.tasks:
            self.tasks[task_id].status = status
            if result:
                self.tasks[task_id].result = result

    def get_next_runnable_tasks(self) -> List[Task]:
        runnable = []
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                all_deps_done = all(
                    self.tasks[dep].status == TaskStatus.COMPLETED
                    for dep in task.dependencies if dep in self.tasks
                )
                if all_deps_done:
                    runnable.append(task)
        return runnable

    def trigger_fallback(self, func_name: str, error: Exception, *args, **kwargs):
        print(f"Fallback triggered for {func_name}")
        simulator = self.simulators.get(func_name)
        if simulator:
            return simulator(*args, **kwargs)
        return f"Fallback: No simulator available for {func_name}. Error was: {str(error)}"

    def get_plan_summary(self) -> str:
        summary = "Current Plan State:\n"
        for t in self.tasks.values():
            summary += f"- [{t.status.value}] {t.id}: {t.description}\n"
        return summary
