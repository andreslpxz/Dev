import os
import re
from typing import Optional
from src.sandbox.sandbox import SandboxManager

class Toolbox:
    def __init__(self, sandbox: SandboxManager, planner=None):
        self.sandbox = sandbox
        self.planner = planner

    def read_file(self, path: str, line_start: Optional[int] = None, line_end: Optional[int] = None) -> str:
        """Reads a file or a specific range of lines."""
        try:
            content = self.sandbox.read_file(path)
            lines = content.splitlines()

            start = (line_start - 1) if line_start and line_start > 0 else 0
            end = line_end if line_end else len(lines)

            return "\n".join(lines[start:end])
        except Exception as e:
            if self.planner:
                return self.planner.trigger_fallback("read_file", e, path)
            raise e

    def edit_file(self, path: str, search_string: str, replace_string: str) -> str:
        """Replaces a specific string in a file with another string."""
        try:
            content = self.sandbox.read_file(path)
            if search_string not in content:
                return f"Error: Search string not found in {path}"

            new_content = content.replace(search_string, replace_string)
            self.sandbox.write_file(path, new_content)
            return f"Successfully edited {path}"
        except Exception as e:
            if self.planner:
                return self.planner.trigger_fallback("edit_file", e, path)
            raise e

    def execute_bash(self, command: str, timeout: int = 30) -> str:
        """Executes a bash command in the sandbox."""
        try:
            exit_code, output = self.sandbox.execute(command, timeout=timeout)
            if exit_code != 0:
                return f"Error (Exit Code {exit_code}):\n{output}"
            return output
        except Exception as e:
            if self.planner:
                return self.planner.trigger_fallback("execute_bash", e, command)
            raise e
