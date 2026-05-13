from _common import company, merge_frames, read_series, ttm_yiyuan
from src.plot_style import COLORS, bar_line_chart


CHART = "成本和毛利率分析"
NOTE = "滚动营业总收入来自 main.xlsx 的“营业总收入”；滚动营业成本来自 income.xlsx 的“其中：营业成本(元)”；销售毛利率来自 main.xlsx 的“销售毛利率”。收入和成本均采用最近四个季度加总并转换为亿元，毛利率直接使用财报披露值。"


def main():
    cfg = company()
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xlsx", value_col="revenue")
    cost, _, _ = read_series(cfg, "income", ["其中：营业成本(元)", "营业成本(元)", "*营业成本(元)"], preferred="income.xlsx", value_col="cost")
    margin, _, _ = read_series(cfg, "main", ["销售毛利率"], preferred="main.xlsx", value_col="gross_margin")
    margin = margin.rename(columns={"gross_margin": "gross_margin_pct"})
    df = merge_frames(
        ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan"),
        ttm_yiyuan(cost, "cost", "cost_ttm_yiyuan"),
        margin[["report_date", "gross_margin_pct"]],
    )
    bar_line_chart(
        cfg,
        CHART,
        df,
        bars=[
            {"col": "revenue_ttm_yiyuan", "label": "滚动营业总收入", "color": COLORS["blue"]},
            {"col": "cost_ttm_yiyuan", "label": "滚动营业成本", "color": COLORS["orange"]},
        ],
        lines=[{"col": "gross_margin_pct", "label": "销售毛利率", "color": COLORS["yellow"]}],
        left_ylabel="金额（亿元）",
        right_ylabel="销售毛利率",
        note=NOTE,
        right_ymin=0,
    )


if __name__ == "__main__":
    main()
