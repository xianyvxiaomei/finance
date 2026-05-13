from _common import company, load_market, read_series, ttm_yiyuan
from src.financial_metrics import match_latest_report
from src.plot_style import valuation_chart


CHART = "十年市销率估值分析"
NOTE = "市销率等于每周最后一个交易日市值除以距离该日期最近且不晚于该日期的季度滚动营业总收入。市值为 AkShare 百度股市通历史总市值，并按交易日行情过滤；滚动营业总收入来自 main.xlsx 的“营业总收入”，采用最近四个季度加总。对于成长性公司，盈利不稳定且大部分利润用于研发时，市销率可以作为辅助估值指标。"


def main():
    cfg = company()
    market = load_market(cfg, years=10)
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xlsx", value_col="revenue")
    revenue_ttm = ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan")
    matched = match_latest_report(market, revenue_ttm)
    matched = matched[matched["revenue_ttm_yiyuan"] > 0].copy()
    matched["ps_ratio"] = matched["marketcap_yiyuan"] / matched["revenue_ttm_yiyuan"]
    matched = matched.rename(columns={"date": "report_date", "report_date": "matched_financial_report_date"})
    valuation_chart(cfg, CHART, matched, "ps_ratio", "市销率", NOTE)


if __name__ == "__main__":
    main()
