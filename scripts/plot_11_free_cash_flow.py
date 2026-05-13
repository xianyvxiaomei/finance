from _common import company, merge_frames, read_series
from src.financial_metrics import calculate_ttm
from src.plot_style import COLORS, line_chart


CHART = "自由现金流分析图"
NOTE = "自由现金流使用 cashflow.xlsx 中的“经营活动产生的现金流量净额(元)”减去“购建固定资产、无形资产和其他长期资产支付的现金(元)”计算；两项均先还原单季度值，再滚动四个季度求和并转换为亿元。"


def main():
    cfg = company()
    ocf, _, _ = read_series(
        cfg,
        "cashflow",
        ["经营活动产生的现金流量净额(元)"],
        preferred="cashflow.xlsx",
        value_col="ocf",
    )
    capex, _, _ = read_series(
        cfg,
        "cashflow",
        ["购建固定资产、无形资产和其他长期资产支付的现金(元)"],
        preferred="cashflow.xlsx",
        value_col="capex",
    )
    df = merge_frames(
        calculate_ttm(ocf, "ocf", output_col="ocf_ttm"),
        calculate_ttm(capex, "capex", output_col="capex_ttm"),
    )
    df["free_cash_flow_yiyuan"] = (df["ocf_ttm"] - df["capex_ttm"]) / 1e8
    line_chart(
        cfg,
        CHART,
        df,
        [{"col": "free_cash_flow_yiyuan", "label": "自由现金流", "color": COLORS["blue"]}],
        "金额（亿元）",
        NOTE,
    )


if __name__ == "__main__":
    main()
