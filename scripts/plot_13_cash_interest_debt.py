from _common import company, point_yiyuan, read_series
from src.financial_metrics import merge_on_report_date
from src.plot_style import COLORS, grouped_bar_chart


CHART = "货币资金与有息负债对比分析图"
NOTE = "货币资金来自 balance.xlsx 的“货币资金(元)”期末余额；有息负债由 balance.xlsx 中可识别的短期借款、一年内到期的非流动负债、长期借款、应付债券、租赁负债期末余额加总，所有金额统一转换为亿元。"

DEBT_FIELDS = [
    "短期借款(元)",
    "一年内到期的非流动负债(元)",
    "长期借款(元)",
    "应付债券(元)",
    "租赁负债(元)",
]


def main():
    cfg = company()
    cash, _, _ = read_series(cfg, "balance", ["货币资金(元)", "货币资金"], preferred="balance.xlsx", value_col="cash")
    debt_frames = []
    for idx, field in enumerate(DEBT_FIELDS):
        try:
            debt, _, _ = read_series(cfg, "balance", [field], preferred="balance.xlsx", value_col=f"debt_{idx}")
            debt_frames.append(debt)
        except KeyError:
            continue
    if not debt_frames:
        raise ValueError("未找到可识别的有息负债科目")

    debt_total = merge_on_report_date(debt_frames).fillna(0)
    debt_cols = [col for col in debt_total.columns if col != "report_date"]
    debt_total["interest_debt"] = debt_total[debt_cols].sum(axis=1)
    df = merge_on_report_date(
        [
            point_yiyuan(cash, "cash", "cash_yiyuan"),
            point_yiyuan(debt_total, "interest_debt", "interest_debt_yiyuan"),
        ]
    ).dropna(subset=["cash_yiyuan", "interest_debt_yiyuan"])
    grouped_bar_chart(
        cfg,
        CHART,
        df,
        [
            {"col": "cash_yiyuan", "label": "货币资金", "color": COLORS["blue"]},
            {"col": "interest_debt_yiyuan", "label": "有息负债", "color": COLORS["red"]},
        ],
        "金额（亿元）",
        NOTE,
    )


if __name__ == "__main__":
    main()
