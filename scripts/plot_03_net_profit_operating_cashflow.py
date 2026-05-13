from _common import company, merge_frames, read_series, ttm_yiyuan
from src.plot_style import COLORS, line_chart


CHART = "净利润和经营现金流净额趋势图"
NOTE = "净利润来自 main.xlsx 的“净利润(元)”字段；经营现金流净额来自 cashflow.xlsx 的“经营活动产生的现金流量净额(元)”字段。两者均采用最近四个季度加总，单位转换为亿元。"


def main():
    cfg = company()
    profit, _, _ = read_series(cfg, "main", ["净利润(元)", "净利润"], preferred="main.xlsx", value_col="net_profit")
    ocf, _, _ = read_series(cfg, "cashflow", ["经营活动产生的现金流量净额(元)"], preferred="cashflow.xlsx", value_col="ocf")
    df = merge_frames(
        ttm_yiyuan(profit, "net_profit", "net_profit_ttm_yiyuan"),
        ttm_yiyuan(ocf, "ocf", "ocf_ttm_yiyuan"),
    )
    line_chart(
        cfg,
        CHART,
        df,
        [
            {"col": "net_profit_ttm_yiyuan", "label": "滚动净利润", "color": COLORS["blue"]},
            {"col": "ocf_ttm_yiyuan", "label": "经营现金流净额", "color": COLORS["yellow"]},
        ],
        "金额（亿元）",
        NOTE,
    )


if __name__ == "__main__":
    main()
