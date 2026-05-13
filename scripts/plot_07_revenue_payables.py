from _common import company, merge_frames, point_yiyuan, read_series, ttm_yiyuan
from src.financial_metrics import merge_on_report_date
from src.plot_style import COLORS, grouped_bar_chart


CHART = "滚动营业总收入和应付账款对比图"
NOTE = "总应付账款由 balance.xlsx 中的“应付票据及应付账款(元)”和“其他应付款(元)”加总得到；滚动营业总收入来自 main.xlsx 的“营业总收入”，采用最近四个季度加总。"


def main():
    cfg = company()
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xlsx", value_col="revenue")
    payables, _, _ = read_series(cfg, "balance", ["应付票据及应付账款(元)"], preferred="balance.xlsx", value_col="notes_accounts_payable")
    other_payables, _, _ = read_series(cfg, "balance", ["其他应付款(元)"], preferred="balance.xlsx", value_col="other_payable")
    payable_total = merge_on_report_date([payables, other_payables]).fillna(0)
    payable_total["total_payables"] = payable_total["notes_accounts_payable"] + payable_total["other_payable"]
    df = merge_frames(
        ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan"),
        point_yiyuan(payable_total, "total_payables", "total_payables_yiyuan"),
    )
    grouped_bar_chart(
        cfg,
        CHART,
        df,
        series=[
            {"col": "revenue_ttm_yiyuan", "label": "滚动营业总收入", "color": COLORS["blue"]},
            {"col": "total_payables_yiyuan", "label": "总应付账款", "color": COLORS["bright_yellow"]},
        ],
        ylabel="金额（亿元）",
        note=NOTE,
    )


if __name__ == "__main__":
    main()
