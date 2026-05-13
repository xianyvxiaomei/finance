import ast
from pathlib import Path


CHART_FUNCTIONS = {
    "bar_line_chart",
    "bar_line_mixed_date_chart",
    "grouped_bar_chart",
    "growth_bar_chart",
    "line_bar_chart",
    "line_chart",
    "snapshot_bar_chart",
    "valuation_chart",
}


def chart_calls(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in CHART_FUNCTIONS:
            calls.append(node.func.id)
    return calls


def main():
    errors = []
    for path in sorted(Path(__file__).resolve().parent.glob("plot_*.py")):
        calls = chart_calls(path)
        if len(calls) != 1:
            errors.append(f"{path.name}: expected 1 chart call, found {len(calls)} ({', '.join(calls)})")
    if errors:
        raise SystemExit("\n".join(errors))
    print("OK: every scripts/plot_*.py file contains exactly one chart call.")


if __name__ == "__main__":
    main()
