import docker
import os
import tarfile
import io
import time
from typing import Optional, Tuple

class SandboxManager:
    def __init__(self, image_name: str = "swe-agent-sandbox", workspace_dir: str = "/tmp/workspace"):
        self.client = docker.from_env()
        self.image_name = image_name
        self.workspace_dir = os.path.abspath(workspace_dir)
        self.container: Optional[docker.models.containers.Container] = None

        if not os.path.exists(self.workspace_dir):
            os.makedirs(self.workspace_dir)

    def build_image(self, dockerfile_path: str):
        print(f"Building docker image {self.image_name}...")
        self.client.images.build(path=os.path.dirname(dockerfile_path), tag=self.image_name, rm=True)

    def start(self):
        if self.container:
            return

        print("Starting sandbox container...")
        self.container = self.client.containers.run(
            self.image_name,
            detach=True,
            tty=True,
            volumes={self.workspace_dir: {'bind': '/workspace', 'mode': 'rw'}},
            working_dir='/workspace',
            name=f"swe-sandbox-{int(time.time())}"
        )

    def stop(self):
        if self.container:
            print("Stopping sandbox container...")
            self.container.stop()
            self.container.remove()
            self.container = None

    def execute(self, command: str, timeout: int = 30) -> Tuple[int, str]:
        if not self.container:
            raise RuntimeError("Sandbox not started")

        exec_id = self.client.api.exec_create(self.container.id, f"bash -c '{command}'")
        output = self.client.api.exec_start(exec_id)
        exit_code = self.client.api.exec_inspect(exec_id)['ExitCode']

        return exit_code, output.decode('utf-8')

    def read_file(self, path: str) -> str:
        # We can read from the host as it is volume mounted, but to be "proper"
        # let's assume we might want to read via docker API if needed.
        # For efficiency, we use the host path since it's synced.
        full_path = os.path.join(self.workspace_dir, path)
        with open(full_path, 'r') as f:
            return f.read()

    def write_file(self, path: str, content: str):
        full_path = os.path.join(self.workspace_dir, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'w') as f:
            f.write(content)
