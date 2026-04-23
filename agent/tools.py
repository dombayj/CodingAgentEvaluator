import json
from pathlib import Path
from datetime import datetime
from langchain_core.tools import tool
from sandbox.executor import run_tests_in_sandbox

# The trajectory is your internal data structure — typed, clean, never serialized
trajectory: list[dict] = []

def log(action: str, args: dict, result: any):
    trajectory.append({
        "turn": len(trajectory) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "action": action,
        "args": args,
        "result": result,
    })

def make_tools(repo_path: str):
    """
    Factory that returns the three tools bound to a specific repo path.
    Each eval run calls this fresh so tools always point to the right directory.
    """

    @tool
    def list_files() -> str:
        """List all files in the repository so you know what paths to read."""
        files = sorted(
            str(p.relative_to(repo_path))
            for p in Path(repo_path).rglob("*")
            if p.is_file() and not any(part.startswith((".pytest", "__pycache__")) for part in p.parts)
        )
        result = "\n".join(files)
        log("list_files", {}, result)
        return result

    @tool
    def read_file(path: str) -> str:
        """Read the contents of a file in the repository."""
        full_path = Path(repo_path) / path
        if not full_path.exists():
            result = f"ERROR: File not found: {path}"
        elif full_path.is_dir():
            files = [str(p.relative_to(full_path.parent)) for p in full_path.rglob("*") if p.is_file()]
            result = f"ERROR: '{path}' is a directory. Files inside: {files}"
        else:
            result = full_path.read_text()

        log("read_file", {"path": path}, result[:500])
        return result

    @tool
    def write_file(path: str, content: str) -> str:
        """Write or overwrite a file in the repository."""
        full_path = Path(repo_path) / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content)
        result = f"Successfully wrote {len(content)} chars to {path}"
        log("write_file", {"path": path, "content_preview": content[:200]}, result)
        return result

    @tool
    def run_tests() -> str:
        """Run the pytest test suite against the current state of the code."""
        raw = run_tests_in_sandbox(repo_path)

        # Store into trajectory with passed as a guaranteed bool — never a string
        log("run_tests", {}, {
            "exit_code": raw["exit_code"],
            "output": raw["output"],
            "passed": bool(raw["passed"])
        })

        # LLM gets a string because that is the tool contract — separate concern
        return json.dumps(raw)

    return [list_files, read_file, write_file, run_tests]