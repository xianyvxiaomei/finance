import argparse
import importlib
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
for path in (PROJECT_DIR, SCRIPT_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from src.config import REPORT_DIR, ensure_output_dirs
from src.data_loader import get_company
from src.utils import figure_path


@dataclass(frozen=True)
class PlotTask:
    number: int
    module_name: str

    @property
    def label(self):
        return f"plot_{self.number:02d}"


PLOT_TASKS = [
    PlotTask(1, "plot_01_revenue_market_value"),
    PlotTask(2, "plot_02_revenue_cash_received"),
    PlotTask(3, "plot_03_net_profit_operating_cashflow"),
    PlotTask(4, "plot_04_cost_margin"),
    PlotTask(5, "plot_05_expenses_analysis"),
    PlotTask(6, "plot_06_balance_sheet_snapshot"),
    PlotTask(7, "plot_07_revenue_payables"),
    PlotTask(8, "plot_08_five_year_growth"),
    PlotTask(9, "plot_09_ps_valuation"),
    PlotTask(10, "plot_10_pe_valuation"),
    PlotTask(11, "plot_11_free_cash_flow"),
    PlotTask(12, "plot_12_dividend_payout"),
    PlotTask(13, "plot_13_cash_interest_debt"),
]


def _company_provider(company):
    return lambda: company


def _load_plot_module(task, company):
    module = importlib.import_module(task.module_name)
    if not hasattr(module, "main"):
        raise AttributeError(f"{task.module_name} does not define main()")
    if not hasattr(module, "CHART"):
        raise AttributeError(f"{task.module_name} does not define CHART")

    # The single-plot scripts import `company` into their module namespace.
    # Rebinding it here lets one batch run target any company from config/companies.yaml.
    if hasattr(module, "company"):
        module.company = _company_provider(company)
    return module


def _run_plot(task, company):
    started = time.perf_counter()
    module = _load_plot_module(task, company)
    chart_name = module.CHART
    output_path = figure_path(company, chart_name)

    module.main()

    elapsed = time.perf_counter() - started
    if not output_path.exists():
        raise FileNotFoundError(f"Expected output was not created: {output_path}")
    return {
        "plot": task.label,
        "chart": chart_name,
        "path": output_path,
        "seconds": elapsed,
    }


def _write_summary(company, generated, failed):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = REPORT_DIR / f"{company['key']}_run_summary.md"

    lines = [
        f"# {company['company_name']} {company['stock_code']} 基本面分析图表生成结果",
        "",
        f"- 公司代码: {company['key']}",
        f"- 目标图表: {len(PLOT_TASKS)} 张",
        f"- 成功生成: {len(generated)} 张",
        f"- 失败: {len(failed)} 张",
        "",
        "## 已生成图表",
    ]

    if generated:
        for item in generated:
            lines.append(
                f"- {item['plot']}: {item['chart']} -> {item['path']} ({item['seconds']:.1f}s)"
            )
    else:
        lines.append("- 无")

    lines.extend(["", "## 失败图表"])
    if failed:
        for item in failed:
            lines.append(f"- {item['plot']}: {item['chart']} -> {item['error']}")
    else:
        lines.append("- 无")

    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary_path


def run_company(company_code):
    ensure_output_dirs()
    company = get_company(company_code)

    print(f"开始生成基本面分析图表: {company['company_name']} {company['stock_code']}")
    print(f"输出目录: {figure_path(company, '_').parent}")
    print(f"计划生成: plot_01 到 plot_13 共 {len(PLOT_TASKS)} 张")

    generated = []
    failed = []
    for task in PLOT_TASKS:
        chart_name = task.module_name
        try:
            print(f"[{task.label}] running {task.module_name} ...")
            item = _run_plot(task, company)
            generated.append(item)
            print(f"[{task.label}] done: {item['path']}")
        except Exception as exc:
            failed.append(
                {
                    "plot": task.label,
                    "chart": chart_name,
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                }
            )
            print(f"[{task.label}] failed: {exc}")

    summary_path = _write_summary(company, generated, failed)
    print(f"运行摘要: {summary_path}")
    print(f"完成: 成功 {len(generated)} 张, 失败 {len(failed)} 张")

    if failed:
        print("失败明细:")
        for item in failed:
            print(f"- {item['plot']} {item['chart']}: {item['error']}")
        raise SystemExit(1)

    return generated


def main():
    parser = argparse.ArgumentParser(description="生成单家公司 plot_01 到 plot_13 共 13 张基本面分析图表")
    parser.add_argument("--company", default="byd", help="公司代码，对应 config/companies.yaml，默认 byd")
    args = parser.parse_args()
    run_company(args.company.strip())


if __name__ == "__main__":
    main()
