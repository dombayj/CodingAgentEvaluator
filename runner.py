import asyncio
import json
import os
import shutil
import stat
import tempfile
from pathlib import Path
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv



from orchestrator.graph import build_graph
from agent.tools import trajectory

load_dotenv()

def _force_rmtree(path: str):
    def _on_error(func, fpath, _):
        os.chmod(fpath, stat.S_IWRITE)
        func(fpath)
    shutil.rmtree(path, onexc=_on_error)

SYSTEM_PROMPT = """You are an expert software debugger. You have been given a Python
repository with a bug. Your tools are: list_files, read_file, write_file, run_tests.

Strategy:
1. Call list_files to see exactly what files exist in the repo
2. Read the test file to understand what correct behavior looks like
3. Read the buggy source file
4. Identify the bug and write the fix
5. Run tests to verify
6. If tests fail, read the error output carefully and try again
"""

async def run_single_eval(case_path: str, model: str) -> dict:
    runs_dir = Path("eval_runs")
    runs_dir.mkdir(exist_ok=True)
    tmp = tempfile.mkdtemp(dir=runs_dir)
    shutil.copytree(case_path, tmp, dirs_exist_ok=True)
    trajectory.clear()

    graph = build_graph(tmp, model)

    result = await graph.ainvoke({
        "messages": [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content="There is a bug in this codebase. Find it and fix it."),
        ],
        "repo_path": tmp,
        "turn_count": 0,
        "done": False,
        "final_score": None,
    })

    _force_rmtree(tmp)

    print("\n--- TRAJECTORY ---")
    for t in trajectory:
        action = t["action"]
        if action == "read_file":
            print(f"  turn {t['turn']}: READ  {t['args']['path']}")
        elif action == "write_file":
            print(f"  turn {t['turn']}: WRITE {t['args']['path']}")
            print(f"           preview: {t['args']['content_preview'][:80]!r}")
        elif action == "run_tests":
            status = "PASS" if t["result"]["passed"] else "FAIL"
            print(f"  turn {t['turn']}: TESTS [{status}]")
            print(f"           {t['result']['output'][:300]!r}")
    print("------------------\n")

    return {
        "case": Path(case_path).name,
        "model": model,
        **result["final_score"]
    }

async def main():
    cases = sorted(Path("eval_cases").iterdir())
    models = ["gpt-4o", "gpt-4o-mini"]
    results = []

    for model in models:
        for case in cases:
            print(f"\nRunning {case.name} with {model}...")
            r = await run_single_eval(str(case), model)
            results.append(r)
            print(json.dumps(r, indent=2))

    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\nDone. Results saved to results.json")

asyncio.run(main())