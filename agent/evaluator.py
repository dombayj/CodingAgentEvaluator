import json
from pathlib import Path
from langchain_openai import ChatOpenAI

def score_trajectory(trajectory: list[dict], repo_path: str) -> dict:
    metadata_path = Path(repo_path) / "metadata.json"
    metadata = json.loads(metadata_path.read_text())

    # --- Correctness ---
    # passed is always a bool in trajectory — no .get() needed, no string parsing
    test_results = [t for t in trajectory if t["action"] == "run_tests"]
    passed = any(t["result"]["passed"] for t in test_results)

    # --- Efficiency ---
    turns_taken = len(trajectory)
    optimal_turns = metadata["optimal_turns"]
    efficiency = max(0.0, 1.0 - (turns_taken - optimal_turns) / optimal_turns)

    # --- Relevance ---
    reads = [t["args"]["path"] for t in trajectory if t["action"] == "read_file"]
    optimal_reads = set(metadata["optimal_reads"])
    relevant_reads = sum(1 for r in reads if r in optimal_reads)
    relevance = relevant_reads / len(reads) if reads else 0.0

    # --- Precision ---
    writes = [t["args"]["path"] for t in trajectory if t["action"] == "write_file"]
    bug_file = metadata["bug_file"]
    precise_writes = sum(1 for w in writes if w == bug_file)
    precision = precise_writes / len(writes) if writes else 0.0

    # --- Error recovery + reasoning quality (LLM scored) ---
    llm = ChatOpenAI(model="gpt-4o")
    qualitative_prompt = f"""
You are evaluating an AI agent's debugging trajectory.

Trajectory:
{json.dumps(trajectory, indent=2)}

Score these two dimensions from 0.0 to 1.0:
- error_recovery: After a failed test run, did the agent correctly diagnose 
  the error and adjust its next action accordingly?
- reasoning_quality: Did the agent show systematic debugging behavior — 
  reading before writing, checking error messages, targeting the right file?

Return only JSON with no extra text:
{{"error_recovery": 0.0, "reasoning_quality": 0.0, "notes": "..."}}
"""
    response = llm.invoke(qualitative_prompt)

    try:
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        qualitative = json.loads(raw.strip())
    except json.JSONDecodeError:
        qualitative = {"error_recovery": 0.0, "reasoning_quality": 0.0, "notes": "Parse error"}

    # --- Overall weighted score ---
    overall = round(
        (1.0 if passed else 0.0) * 0.35 +
        efficiency                * 0.20 +
        relevance                 * 0.20 +
        qualitative["error_recovery"]   * 0.15 +
        precision                 * 0.10,
        2
    )

    return {
        "correctness":       1.0 if passed else 0.0,
        "efficiency":        round(efficiency, 2),
        "relevance":         round(relevance, 2),
        "precision":         round(precision, 2),
        "error_recovery":    qualitative["error_recovery"],
        "reasoning_quality": qualitative["reasoning_quality"],
        "overall":           overall,
        "notes":             qualitative.get("notes", ""),
        "turns_taken":       turns_taken,
    }