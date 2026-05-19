import pytest
from src.sandbox.sandbox import SandboxManager
from src.tools.tools import Toolbox

def test_sandbox_file_operations(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    # We mock the docker client for local testing if needed,
    # but here we'll assume a functional environment or mock the manager.
    class MockSandbox:
        def __init__(self, workspace):
            self.workspace = workspace
        def read_file(self, path):
            with open(os.path.join(self.workspace, path), 'r') as f:
                return f.read()
        def write_file(self, path, content):
            p = os.path.join(self.workspace, path)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w') as f:
                f.write(content)
        def execute(self, cmd, timeout):
            return 0, "success"

    import os
    sandbox = MockSandbox(str(workspace))
    toolbox = Toolbox(sandbox)

    sandbox.write_file("hello.txt", "line1\nline2\nline3")

    # Test read_file
    assert toolbox.read_file("hello.txt", line_start=1, line_end=2) == "line1\nline2"

    # Test edit_file
    toolbox.edit_file("hello.txt", "line2", "patched")
    assert "patched" in sandbox.read_file("hello.txt")

def test_planner_logic():
    from src.core.planner import ExecutionPlanner, TaskStatus
    planner = ExecutionPlanner()
    planner.add_task("t1", "desc1")
    planner.add_task("t2", "desc2", dependencies=["t1"])

    next_tasks = planner.get_next_runnable_tasks()
    assert len(next_tasks) == 1
    assert next_tasks[0].id == "t1"

    planner.update_task_status("t1", TaskStatus.COMPLETED)
    next_tasks = planner.get_next_runnable_tasks()
    assert next_tasks[0].id == "t2"
