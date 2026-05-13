from _common import company, load_market, read_series, ttm_yiyuan
from src.plot_style import COLORS, bar_line_mixed_date_chart


CHART = "市值与滚动营业总收入趋势图"
NOTE = "滚动营业总收入来自 main.xls 的“营业总收入”字段，采用最近四个季度加总；市值为 AkShare 百度股市通历史总市值，并按交易日行情过滤后取每周最后一个交易日。"


def main():
    cfg = company()
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xls", value_col="revenue")
    revenue_ttm = ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan")
    market = load_market(cfg, years=18).rename(columns={"date": "report_date"})
    bar_line_mixed_date_chart(
        cfg,
        CHART,
        revenue_ttm,
        market[["report_date", "marketcap_yiyuan"]],
        bar={"col": "revenue_ttm_yiyuan", "label": "滚动营业总收入", "color": COLORS["blue"]},
        line={"col": "marketcap_yiyuan", "label": "市值", "color": COLORS["yellow"]},
        left_ylabel="滚动营业总收入（亿元）",
        right_ylabel="市值（亿元）",
        note=NOTE,
    )


if __name__ == "__main__":
    main()
