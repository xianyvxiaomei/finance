import pandas as pd

from _common import company, load_market, read_series, ttm_yiyuan
from src.financial_metrics import cagr
from src.plot_style import COLORS, growth_bar_chart


CHART = "近五年综合增长率"
NOTE = "本图展示市值、滚动营业总收入、滚动净利润和净资产的近五年复合增长率。市值为 AkShare 百度股市通历史总市值，并按交易日行情过滤；收入和净利润采用最近四个季度加总；净资产来自 balance.xlsx 的“所有者权益（或股东权益）合计(元)”。"


def nearest_base_value(df, date_col, value_col, target_date):
    idx = (df[date_col] - target_date).abs().idxmin()
    return df.loc[idx, value_col]


def financial_cagr(df, value_col, years=5):
    df = df.dropna(subset=[value_col]).sort_values("report_date")
    latest = df.iloc[-1]
    base_target = latest["report_date"] - pd.DateOffset(years=years)
    base = nearest_base_value(df, "report_date", value_col, base_target)
    return cagr(latest[value_col], base, years)


def main():
    cfg = company()
    market = load_market(cfg, years=5, extra_months=3).dropna(subset=["marketcap_yiyuan"])
    latest_market = market.iloc[-1]
    base_target = latest_market["date"] - pd.DateOffset(years=5)
    market_growth = cagr(
        latest_market["marketcap_yiyuan"],
        nearest_base_value(market, "date", "marketcap_yiyuan", base_target),
        5,
    )

    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xlsx", value_col="revenue")
    profit, _, _ = read_series(cfg, "main", ["净利润(元)", "净利润"], preferred="main.xlsx", value_col="net_profit")
    equity, _, _ = read_series(cfg, "balance", ["所有者权益（或股东权益）合计(元)"], preferred="balance.xlsx", value_col="equity")
    equity["equity_yiyuan"] = equity["equity"] / 1e8

    labels = ["市值", "滚动营业总收入", "滚动净利润", "净资产"]
    values = [
        market_growth,
        financial_cagr(ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan"), "revenue_ttm_yiyuan"),
        financial_cagr(ttm_yiyuan(profit, "net_profit", "net_profit_ttm_yiyuan"), "net_profit_ttm_yiyuan"),
        financial_cagr(equity[["report_date", "equity_yiyuan"]], "equity_yiyuan"),
    ]
    colors = [COLORS["yellow"], COLORS["blue"], COLORS["blue"], COLORS["blue"]]
    growth_bar_chart(cfg, CHART, labels, values, colors, NOTE)


if __name__ == "__main__":
    main()
