
import docker
from pathlib import Path

client = docker.from_env()

def run_tests_in_sandbox(repo_path: str) -> dict:
    """
    Spin up a fresh Docker container, run pytest, destroy the container.
    Returns a typed dict with exit_code (int), output (str), passed (bool).
    """
    try:
        output = client.containers.run(
            image="eval-sandbox",
            command="pytest tests/ -v --tb=short",
            volumes={
                str(Path(repo_path).resolve()): {
                    "bind": "/app",
                    "mode": "rw"
                }
            },
            working_dir="/app",
            network_disabled=True,
            mem_limit="256m",
            remove=True,
            stdout=True,
            stderr=True,
        )
        return {
            "exit_code": 0,
            "output": output.decode("utf-8"),
            "passed": True
        }

    except docker.errors.ContainerError as e:
        return {
            "exit_code": int(e.exit_status),
            "output": e.stderr.decode("utf-8") if e.stderr else str(e),
            "passed": False
        }