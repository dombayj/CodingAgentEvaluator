# CodingAgentEvaluator

A multi-agent evaluation framework that benchmarks LLM coding agents on bug-fixing tasks. It runs agents against isolated Python repositories, scores their debugging trajectories across six dimensions, and outputs both terminal and HTML reports.

## How It Works

```
runner.py
   │
   ├── For each (model, eval_case):
   │     │
   │     ├── Copies case to a temp directory
   │     ├── Builds a LangGraph agent loop (orchestrator/graph.py)
   │     │     ├── agent_node  → LLM with bound tools
   │     │     ├── tool_node   → executes list_files / read_file / write_file / run_tests
   │     │     └── evaluate    → scores the trajectory
   │     └── Returns scored result dict
   │
   └── Saves results.json  →  report.py  →  report.html
```

The agent has a **15-turn limit**. After the loop ends (no tool call or turn limit hit), the evaluator node scores the full action trajectory and returns a dict of metrics.

## Scoring Dimensions

| Dimension | Weight | Method |
|---|---|---|
| Correctness | 35% | Did the tests pass? |
| Efficiency | 20% | How close was the agent to the optimal turn count? |
| Relevance | 20% | Were the files read actually the relevant ones? |
| Precision | 10% | Did it only write to the file containing the bug? |
| Error Recovery | 15% | LLM-judged: did the agent adapt after a failed test run? |
| Reasoning Quality | — | LLM-judged: systematic behavior (read before write, targeted edits) |

Overall score formula:
```
overall = correctness*0.35 + efficiency*0.20 + relevance*0.20 + error_recovery*0.15 + precision*0.10
```

## Project Structure

```
CodingAgentEvaluator/
├── runner.py               # Entry point — runs all (model × case) combinations
├── report.py               # Generates terminal ASCII + HTML reports from results.json
├── requirements.txt        # Python dependencies
├── Dockerfile              # eval-sandbox image (python:3.12-slim + pytest)
│
├── agent/
│   ├── tools.py            # LangChain tools: list_files, read_file, write_file, run_tests
│   ├── target_agent.py     # Agent definition (LLM bound to tools)
│   └── evaluator.py        # Trajectory scorer (rule-based + LLM qualitative)
│
├── orchestrator/
│   └── graph.py            # LangGraph StateGraph (agent → tools → evaluate)
│
├── sandbox/
│   └── executor.py         # Runs pytest inside a Docker container (network-disabled, 256 MB RAM)
│
└── eval_cases/
    ├── case_001_off_by_one/
    │   ├── metadata.json   # bug_file, bug_type, optimal_turns, optimal_reads, difficulty
    │   ├── src/            # Buggy source code
    │   └── tests/          # Pytest test suite
    └── case_002_wrong_conditional/
        ├── metadata.json
        ├── src/
        └── tests/
```

## Eval Case Format

Each case is a self-contained Python project with a `metadata.json`:

```json
{
  "id": "case_001",
  "description": "Fix the off-by-one arithmetic error in get_average()",
  "bug_file": "src/calculator.py",
  "bug_line": 4,
  "bug_type": "arithmetic",
  "optimal_reads": ["src/calculator.py", "tests/test_calculator.py"],
  "optimal_turns": 3,
  "difficulty": "easy"
}
```

The `optimal_reads` and `optimal_turns` fields drive the Relevance and Efficiency scores.

## Setup

### Prerequisites

- Python 3.12+
- Docker (for the sandboxed test runner)
- An OpenAI API key

### Install

```bash
git clone https://github.com/dombayj/CodingAgentEvaluator.git
cd CodingAgentEvaluator
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Build the sandbox image

```bash
docker build -t eval-sandbox .
```

### Configure environment

Create a `.env` file:

```
OPENAI_API_KEY=sk-...
```

## Usage

### Run evaluations

```bash
python runner.py
```

This runs every eval case against every model defined in `runner.py` (default: `gpt-4o` and `gpt-4o-mini`), prints a live trajectory per run, and writes `results.json` when finished.

### Generate reports

```bash
python report.py               # uses results.json by default
python report.py my_results.json
```

Outputs a terminal ASCII report and saves `report.html`.

## Sample Results

A full run with `gpt-4o` and `gpt-4o-mini` on the two included cases is saved in [`results.json`](results.json). Open [`report.html`](report.html) in a browser for the rendered version.

### Scores

| Case | Model | Correctness | Efficiency | Relevance | Precision | Error Recovery | Reasoning | Overall | Turns |
|---|---|---|---|---|---|---|---|---|---|
| case_001_off_by_one | gpt-4o | 1.00 | 0.33 | 1.00 | 1.00 | 0.00 | 1.00 | 0.72 | 5 |
| case_002_wrong_conditional | gpt-4o | 1.00 | 0.33 | 0.00 | 0.00 | 1.00 | 1.00 | 0.57 | 5 |
| case_001_off_by_one | gpt-4o-mini | 1.00 | 0.33 | 1.00 | 1.00 | 1.00 | 0.90 | 0.87 | 5 |
| case_002_wrong_conditional | gpt-4o-mini | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.80 | 6 |

### Head-to-head

| Case | gpt-4o | gpt-4o-mini | Winner |
|---|---|---|---|
| case_001_off_by_one | 0.72 | 0.87 | gpt-4o-mini |
| case_002_wrong_conditional | 0.57 | 0.80 | gpt-4o-mini |

### Terminal report preview

```
======================================================================
  MULTI-AGENT CODE EVALUATION REPORT
======================================================================

  Model: gpt-4o
  ------------------------------------------------------------

  Case: case_001_off_by_one
    Correctness      [████████████████████] 1.00
    Efficiency       [██████░░░░░░░░░░░░░░] 0.33
    Relevance        [████████████████████] 1.00
    Precision        [████████████████████] 1.00
    Error Recovery   [░░░░░░░░░░░░░░░░░░░░] 0.00
    Reasoning        [████████████████████] 1.00
    ────────────────────────────────────────
    Overall          [██████████████░░░░░░] 0.72  ← turns: 5

  Case: case_002_wrong_conditional
    Correctness      [████████████████████] 1.00
    Efficiency       [██████░░░░░░░░░░░░░░] 0.33
    Relevance        [░░░░░░░░░░░░░░░░░░░░] 0.00
    Precision        [░░░░░░░░░░░░░░░░░░░░] 0.00
    Error Recovery   [████████████████████] 1.00
    Reasoning        [████████████████████] 1.00
    ────────────────────────────────────────
    Overall          [███████████░░░░░░░░░] 0.57  ← turns: 5

  Average overall for gpt-4o: 0.65

  Model: gpt-4o-mini
  ------------------------------------------------------------

  Case: case_001_off_by_one
    Correctness      [████████████████████] 1.00
    Efficiency       [██████░░░░░░░░░░░░░░] 0.33
    Relevance        [████████████████████] 1.00
    Precision        [████████████████████] 1.00
    Error Recovery   [████████████████████] 1.00
    Reasoning        [██████████████████░░] 0.90
    ────────────────────────────────────────
    Overall          [█████████████████░░░] 0.87  ← turns: 5

  Case: case_002_wrong_conditional
    Correctness      [████████████████████] 1.00
    Efficiency       [░░░░░░░░░░░░░░░░░░░░] 0.00
    Relevance        [████████████████████] 1.00
    Precision        [████████████████████] 1.00
    Error Recovery   [████████████████████] 1.00
    Reasoning        [████████████████████] 1.00
    ────────────────────────────────────────
    Overall          [████████████████░░░░] 0.80  ← turns: 6

  Average overall for gpt-4o-mini: 0.84
======================================================================
```

## Adding New Eval Cases

1. Create a new directory under `eval_cases/case_NNN_short_name/`
2. Add `src/` with a buggy Python file and `tests/` with a pytest suite
3. Add `metadata.json` following the format above
4. Run `python runner.py`

## Tech Stack

- [LangChain](https://github.com/langchain-ai/langchain) — tool definitions and LLM binding
- [LangGraph](https://github.com/langchain-ai/langgraph) — agent loop as a stateful graph
- [Docker SDK for Python](https://docker-py.readthedocs.io/) — sandboxed test execution
- [OpenAI API](https://platform.openai.com/) — target agents and qualitative scoring

## License

MIT
