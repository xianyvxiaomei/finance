from _common import company, merge_frames, read_series, ttm_yiyuan
from src.plot_style import COLORS, line_chart


CHART = "营业总收入和主业收现趋势图"
NOTE = "营业总收入来自 main.xls 的“营业总收入”；主业收现来自 cashflow.xlsm 的“销售商品、提供劳务收到的现金(元)”。两者均采用最近四个季度加总，并转换为亿元。"


def main():
    cfg = company()
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xls", value_col="revenue")
    cash, _, _ = read_series(cfg, "cashflow", ["销售商品、提供劳务收到的现金(元)"], preferred="cashflow.xlsm", value_col="cash_received")
    df = merge_frames(
        ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan"),
        ttm_yiyuan(cash, "cash_received", "cash_received_ttm_yiyuan"),
    )
    line_chart(
        cfg,
        CHART,
        df,
        [
            {"col": "revenue_ttm_yiyuan", "label": "滚动营业总收入", "color": COLORS["blue"]},
            {"col": "cash_received_ttm_yiyuan", "label": "主业收现", "color": COLORS["yellow"]},
        ],
        "金额（亿元）",
        NOTE,
    )


if __name__ == "__main__":
    main()
