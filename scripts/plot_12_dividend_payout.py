from _common import company, merge_frames, read_series, ttm_yiyuan
from src.plot_style import COLORS, bar_line_chart


CHART = "分红和分红比例分析图"
NOTE = "分红使用 cashflow.xlsx 中的“分配股利、利润或偿付利息支付的现金(元)”近四个季度滚动值并转换为亿元；分红比例=滚动分红/滚动净利润。"


def main():
    cfg = company()
    dividend, _, _ = read_series(
        cfg,
        "cashflow",
        ["分配股利、利润或偿付利息支付的现金(元)"],
        preferred="cashflow.xlsx",
        value_col="dividend",
    )
    profit, _, _ = read_series(cfg, "main", ["净利润(元)", "净利润"], preferred="main.xlsx", value_col="net_profit")
    df = merge_frames(
        ttm_yiyuan(dividend, "dividend", "dividend_ttm_yiyuan"),
        ttm_yiyuan(profit, "net_profit", "net_profit_ttm_yiyuan"),
    )
    df["dividend_ratio_pct"] = df["dividend_ttm_yiyuan"] / df["net_profit_ttm_yiyuan"] * 100
    bar_line_chart(
        cfg,
        CHART,
        df,
        bars=[{"col": "dividend_ttm_yiyuan", "label": "分红", "color": COLORS["blue"]}],
        lines=[{"col": "dividend_ratio_pct", "label": "分红比例", "color": COLORS["yellow"]}],
        left_ylabel="分红（亿元）",
        right_ylabel="分红比例",
        note=NOTE,
        pct_right=True,
        right_ymin=0,
    )


if __name__ == "__main__":
    main()
