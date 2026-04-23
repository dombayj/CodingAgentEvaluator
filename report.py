import json
import sys
from pathlib import Path
from datetime import datetime

def load_results(path: str = "results.json") -> list[dict]:
    with open(path) as f:
        return json.load(f)

def render_bar(score: float, width: int = 20) -> str:
    """Render a simple ASCII progress bar for terminal output."""
    filled = int(score * width)
    empty = width - filled
    return f"[{'█' * filled}{'░' * empty}] {score:.2f}"

def print_terminal_report(results: list[dict]):
    print("\n" + "=" * 70)
    print("  MULTI-AGENT CODE EVALUATION REPORT")
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # Group by model
    models = sorted(set(r["model"] for r in results))

    for model in models:
        model_results = [r for r in results if r["model"] == model]
        print(f"\n  Model: {model}")
        print("  " + "-" * 60)

        for r in model_results:
            print(f"\n  Case: {r['case']}")
            print(f"    Correctness      {render_bar(r['correctness'])}")
            print(f"    Efficiency       {render_bar(r['efficiency'])}")
            print(f"    Relevance        {render_bar(r['relevance'])}")
            print(f"    Precision        {render_bar(r['precision'])}")
            print(f"    Error Recovery   {render_bar(r['error_recovery'])}")
            print(f"    Reasoning        {render_bar(r['reasoning_quality'])}")
            print(f"    {'─' * 40}")
            print(f"    Overall          {render_bar(r['overall'])}  ← turns: {r['turns_taken']}")
            if r.get("notes"):
                print(f"    Notes: {r['notes']}")

        # Model average
        avg_overall = sum(r["overall"] for r in model_results) / len(model_results)
        print(f"\n  Average overall for {model}: {avg_overall:.2f}")

    # Head to head comparison table
    if len(models) > 1:
        print("\n" + "=" * 70)
        print("  HEAD TO HEAD COMPARISON")
        print("=" * 70)

        cases = sorted(set(r["case"] for r in results))
        col_w = 12

        # Header
        header = f"  {'Case':<28}" + "".join(f"{m[:col_w]:<{col_w}}" for m in models)
        print(header)
        print("  " + "-" * (28 + col_w * len(models)))

        for case in cases:
            row = f"  {case:<28}"
            for model in models:
                match = next((r for r in results if r["case"] == case and r["model"] == model), None)
                if match:
                    row += f"{match['overall']:.2f}{'':>{col_w - 4}}"
                else:
                    row += f"{'N/A':<{col_w}}"
            print(row)

        # Winner per case
        print("\n  Winner per case:")
        for case in cases:
            case_results = [r for r in results if r["case"] == case]
            winner = max(case_results, key=lambda r: r["overall"])
            print(f"    {case}: {winner['model']} ({winner['overall']:.2f})")

    print("\n" + "=" * 70 + "\n")

def save_html_report(results: list[dict], output_path: str = "report.html"):
    """
    Generate a clean HTML report suitable for including in a portfolio or README.
    """
    models = sorted(set(r["model"] for r in results))
    cases = sorted(set(r["case"] for r in results))
    dimensions = ["correctness", "efficiency", "relevance", "precision", "error_recovery", "reasoning_quality"]

    def score_color(score: float) -> str:
        if score >= 0.8:
            return "#2d6a4f"  # dark green
        elif score >= 0.5:
            return "#b5830a"  # amber
        else:
            return "#9b2226"  # red

    def score_cell(score: float) -> str:
        color = score_color(score)
        bar_width = int(score * 80)
        return f"""
            <td style="padding: 8px 12px;">
                <div style="display:flex; align-items:center; gap:8px;">
                    <div style="width:80px; background:#eee; border-radius:4px; height:8px;">
                        <div style="width:{bar_width}px; background:{color}; border-radius:4px; height:8px;"></div>
                    </div>
                    <span style="font-size:13px; color:{color}; font-weight:600;">{score:.2f}</span>
                </div>
            </td>"""

    rows = ""
    for case in cases:
        for model in models:
            r = next((x for x in results if x["case"] == case and x["model"] == model), None)
            if not r:
                continue
            rows += f"<tr><td style='padding:8px 12px;font-size:13px;'>{case}</td>"
            rows += f"<td style='padding:8px 12px;font-size:13px;'>{model}</td>"
            for dim in dimensions:
                rows += score_cell(r[dim])
            rows += score_cell(r["overall"])
            rows += f"<td style='padding:8px 12px;font-size:13px;'>{r['turns_taken']}</td>"
            rows += f"<td style='padding:8px 12px;font-size:12px;color:#555;max-width:200px;'>{r.get('notes','')}</td>"
            rows += "</tr>\n"

    headers = "".join(
        f"<th style='padding:10px 12px;text-align:left;font-weight:600;'>{d.replace('_',' ').title()}</th>"
        for d in dimensions + ["overall"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Agent Eval Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
               max-width: 1200px; margin: 40px auto; padding: 0 24px; color: #1a1a1a; }}
        h1 {{ font-size: 24px; font-weight: 700; margin-bottom: 4px; }}
        .meta {{ color: #666; font-size: 14px; margin-bottom: 32px; }}
        table {{ width: 100%; border-collapse: collapse; border-radius: 8px;
                overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.1); }}
        thead {{ background: #f4f4f5; }}
        tbody tr:nth-child(even) {{ background: #fafafa; }}
        tbody tr:hover {{ background: #f0f4ff; }}
        th {{ font-size: 13px; color: #444; }}
    </style>
</head>
<body>
    <h1>Multi-Agent Code Evaluation Report</h1>
    <p class="meta">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} &nbsp;|&nbsp; {len(results)} runs &nbsp;|&nbsp; {len(models)} models &nbsp;|&nbsp; {len(cases)} cases</p>
    <table>
        <thead>
            <tr>
                <th style="padding:10px 12px;text-align:left;">Case</th>
                <th style="padding:10px 12px;text-align:left;">Model</th>
                {headers}
                <th style="padding:10px 12px;text-align:left;">Turns</th>
                <th style="padding:10px 12px;text-align:left;">Notes</th>
            </tr>
        </thead>
        <tbody>
            {rows}
        </tbody>
    </table>
</body>
</html>"""

    Path(output_path).write_text(html)
    print(f"HTML report saved to {output_path}")

if __name__ == "__main__":
    results_path = sys.argv[1] if len(sys.argv) > 1 else "results.json"
    results = load_results(results_path)
    print_terminal_report(results)
    save_html_report(results)