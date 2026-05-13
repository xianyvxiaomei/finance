from _common import company, load_market, read_series, ttm_yiyuan
from src.financial_metrics import match_latest_report
from src.plot_style import valuation_chart


CHART = "十年市盈率估值分析"
NOTE = "市盈率等于每周最后一个交易日市值除以距离该日期最近且不晚于该日期的季度滚动净利润。市值为 AkShare 百度股市通历史总市值，并按交易日行情过滤；滚动净利润来自 main.xlsx 的“净利润(元)”，采用最近四个季度加总。"


def main():
    cfg = company()
    market = load_market(cfg, years=10)
    profit, _, _ = read_series(cfg, "main", ["净利润(元)", "净利润"], preferred="main.xlsx", value_col="net_profit")
    profit_ttm = ttm_yiyuan(profit, "net_profit", "net_profit_ttm_yiyuan")
    matched = match_latest_report(market, profit_ttm)
    matched = matched[matched["net_profit_ttm_yiyuan"] > 0].copy()
    matched["pe_ratio"] = matched["marketcap_yiyuan"] / matched["net_profit_ttm_yiyuan"]
    matched = matched.rename(columns={"date": "report_date", "report_date": "matched_financial_report_date"})
    valuation_chart(cfg, CHART, matched, "pe_ratio", "市盈率", NOTE)


if __name__ == "__main__":
    main()
