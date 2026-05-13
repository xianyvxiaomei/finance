from pathlib import Path

import pandas as pd

from src.charts import bar_line_chart, grouped_bar_chart, line_chart, valuation_chart
from src.company import figure_path, get_company_file
from src.financial_reader import calculate_ttm, merge_on_report_date, read_account, read_ratio_account, year_end
from src.market_data import fetch_daily_marketcap, to_weekly_last_trade_day


ACCOUNT_NAMES = {
    "revenue": ["营业总收入", "营业收入"],
    "net_profit": ["归属于母公司所有者的净利润", "净利润"],
    "cost": ["营业总成本", "营业成本", "二、营业总成本"],
    "total_assets": ["资产合计"],
    "total_liabilities": ["负债合计"],
    "equity": ["所有者权益（或股东权益）合计", "归属于母公司所有者权益合计", "所有者权益合计"],
    "cash": ["货币资金", "现金及现金等价物余额"],
    "interest_debt": ["短期借款", "一年内到期的非流动负债", "长期借款", "应付债券", "租赁负债"],
    "receivable": ["应收账款", "应收票据及应收账款", "应收款项融资"],
    "inventory": ["存货"],
    "ocf": ["经营活动产生的现金流量净额"],
    "capex": ["购建固定资产、无形资产和其他长期资产支付的现金"],
    "debt_ratio": ["资产负债率"],
}


def _read_required(file_path, names, label, value_col="value_yuan"):
    account = read_account(file_path, names, value_col=value_col)
    if account is None or account.data.empty:
        raise ValueError(f"缺少科目：{label}；候选科目：{names}")
    return account


def _read_optional(file_path, names, value_col="value_yuan"):
    return read_account(file_path, names, value_col=value_col)


def _yiyuan(df, source, target):
    out = df.copy()
    out[target] = out[source] / 1e8
    return out


def _save_csv(df, report_dir, company_code, name):
    path = report_dir / f"{company_code}_{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def _sum_accounts(accounts, output_col):
    frames = [account.data for account in accounts if account is not None and not account.data.empty]
    if not frames:
        return None
    merged = merge_on_report_date(frames)
    value_cols = [col for col in merged.columns if col != "report_date"]
    merged[output_col] = merged[value_cols].sum(axis=1)
    return merged[["report_date", output_col]]


def build_financial_context(company):
    files = {
        "main": get_company_file(company, "financial_file", "main.xlsx"),
        "income": get_company_file(company, "income_file", "income.xlsx"),
        "balance": get_company_file(company, "balance_file", "balance.xlsx"),
        "cashflow": get_company_file(company, "cashflow_file", "cashflow.xlsx"),
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"缺少原始数据文件：{missing}")

    accounts = {
        "revenue": _read_required(files["income"], ACCOUNT_NAMES["revenue"], "营业收入"),
        "net_profit": _read_required(files["income"], ACCOUNT_NAMES["net_profit"], "净利润"),
        "cost": _read_required(files["income"], ACCOUNT_NAMES["cost"], "营业成本/营业总成本"),
        "total_assets": _read_required(files["balance"], ACCOUNT_NAMES["total_assets"], "总资产"),
        "total_liabilities": _read_required(files["balance"], ACCOUNT_NAMES["total_liabilities"], "总负债"),
        "equity": _read_required(files["balance"], ACCOUNT_NAMES["equity"], "所有者权益"),
        "cash": _read_required(files["balance"], ACCOUNT_NAMES["cash"], "货币资金"),
        "receivable": _read_optional(files["balance"], ACCOUNT_NAMES["receivable"]),
        "inventory": _read_optional(files["balance"], ACCOUNT_NAMES["inventory"]),
        "ocf": _read_required(files["cashflow"], ACCOUNT_NAMES["ocf"], "经营活动现金流净额"),
        "capex": _read_optional(files["cashflow"], ACCOUNT_NAMES["capex"]),
    }
    accounts["debt_ratio"] = read_ratio_account(files["main"], ACCOUNT_NAMES["debt_ratio"], "debt_ratio_pct")
    return files, accounts


def generate_financial_charts(company, report_dir):
    files, accounts = build_financial_context(company)
    generated = []
    skipped = []

    def run(chart_info, func):
        try:
            path = figure_path(company, chart_info)
            df = func(path)
            generated.append({"chart": chart_info, "path": str(path)})
            if df is not None:
                _save_csv(df, report_dir, company["company_code"], chart_info)
        except Exception as exc:
            skipped.append({"chart": chart_info, "reason": str(exc)})

    def revenue_profit(path):
        revenue = year_end(_yiyuan(accounts["revenue"].data, "value_yuan", "revenue_yiyuan"))
        profit = year_end(_yiyuan(accounts["net_profit"].data, "value_yuan", "net_profit_yiyuan"))
        df = merge_on_report_date([revenue[["report_date", "revenue_yiyuan"]], profit[["report_date", "net_profit_yiyuan"]]])
        note = f"本图使用 {accounts['revenue'].file_name} 中的“{accounts['revenue'].account_name}”和 {accounts['net_profit'].file_name} 中的“{accounts['net_profit'].account_name}”；按年末报告期取年度披露值，金额换算为亿元，用于观察收入规模和盈利能力变化。"
        line_chart(company, "营业收入与净利润趋势分析", df, [{"col": "revenue_yiyuan", "label": "营业收入"}, {"col": "net_profit_yiyuan", "label": "净利润"}], "金额（亿元）", note, path)
        return df

    def margin(path):
        revenue = calculate_ttm(accounts["revenue"], output_col="ttm_revenue_yuan")
        cost = calculate_ttm(accounts["cost"], output_col="ttm_cost_yuan")
        profit = calculate_ttm(accounts["net_profit"], output_col="ttm_profit_yuan")
        df = merge_on_report_date([revenue, cost, profit])
        df["gross_margin_pct"] = (df["ttm_revenue_yuan"] - df["ttm_cost_yuan"]) / df["ttm_revenue_yuan"] * 100
        df["net_margin_pct"] = df["ttm_profit_yuan"] / df["ttm_revenue_yuan"] * 100
        note = f"本图使用 {accounts['revenue'].file_name} 的“{accounts['revenue'].account_name}”、{accounts['cost'].file_name} 的“{accounts['cost'].account_name}”、{accounts['net_profit'].file_name} 的“{accounts['net_profit'].account_name}”；先将累计季度值还原为单季度值，再滚动四个季度求 TTM；毛利率=(TTM营业收入-TTM营业成本)/TTM营业收入，净利率=TTM净利润/TTM营业收入。"
        line_chart(company, "毛利率与净利率趋势分析", df, [{"col": "gross_margin_pct", "label": "毛利率"}, {"col": "net_margin_pct", "label": "净利率"}], "比例", note, path, pct=True)
        return df[["report_date", "gross_margin_pct", "net_margin_pct"]]

    def returns(path):
        profit = year_end(accounts["net_profit"].data.rename(columns={"value_yuan": "net_profit_yuan"}))
        equity = year_end(accounts["equity"].data.rename(columns={"value_yuan": "equity_yuan"}))
        assets = year_end(accounts["total_assets"].data.rename(columns={"value_yuan": "assets_yuan"}))
        df = merge_on_report_date([profit, equity, assets])
        df["roe_pct"] = df["net_profit_yuan"] / df["equity_yuan"] * 100
        df["roa_pct"] = df["net_profit_yuan"] / df["assets_yuan"] * 100
        note = f"本图使用 {accounts['net_profit'].file_name} 中的“{accounts['net_profit'].account_name}”、{accounts['equity'].file_name} 中的“{accounts['equity'].account_name}”和“{accounts['total_assets'].account_name}”；按年末报告期绘制，ROE=净利润/所有者权益，ROA=净利润/总资产。"
        line_chart(company, "ROE与ROA趋势分析", df, [{"col": "roe_pct", "label": "ROE"}, {"col": "roa_pct", "label": "ROA"}], "比例", note, path, pct=True)
        return df[["report_date", "roe_pct", "roa_pct"]]

    def debt_ratio(path):
        assets = year_end(_yiyuan(accounts["total_assets"].data.rename(columns={"value_yuan": "assets_yuan"}), "assets_yuan", "assets_yiyuan"))
        liabilities = year_end(_yiyuan(accounts["total_liabilities"].data.rename(columns={"value_yuan": "liabilities_yuan"}), "liabilities_yuan", "liabilities_yiyuan"))
        df = merge_on_report_date([assets[["report_date", "assets_yiyuan", "assets_yuan"]], liabilities[["report_date", "liabilities_yiyuan", "liabilities_yuan"]]])
        df["debt_ratio_pct"] = df["liabilities_yuan"] / df["assets_yuan"] * 100
        note = f"本图使用 {accounts['total_assets'].file_name} 的“{accounts['total_assets'].account_name}”和“{accounts['total_liabilities'].account_name}”；按年末报告期绘制，资产负债率=总负债/总资产。"
        bar_line_chart(company, "资产负债率趋势分析", df, [{"col": "assets_yiyuan", "label": "总资产"}, {"col": "liabilities_yiyuan", "label": "总负债"}], [{"col": "debt_ratio_pct", "label": "资产负债率"}], "金额（亿元）", "比例", note, path, pct_right=True)
        return df[["report_date", "assets_yiyuan", "liabilities_yiyuan", "debt_ratio_pct"]]

    def ocf_profit(path):
        profit = calculate_ttm(accounts["net_profit"], output_col="ttm_profit_yuan")
        ocf = calculate_ttm(accounts["ocf"], output_col="ttm_ocf_yuan")
        df = merge_on_report_date([profit, ocf])
        note = f"本图使用 {accounts['net_profit'].file_name} 的“{accounts['net_profit'].account_name}”和 {accounts['ocf'].file_name} 的“{accounts['ocf'].account_name}”；两项均由累计季度值还原为单季度值后滚动四个季度求和，金额换算为亿元。"
        line_chart(company, "经营活动现金流与净利润对比分析", df, [{"col": "ttm_profit_yuan_yiyuan", "label": "TTM净利润"}, {"col": "ttm_ocf_yuan_yiyuan", "label": "TTM经营现金流净额"}], "金额（亿元）", note, path)
        return df

    def free_cash_flow(path):
        if accounts["capex"] is None:
            raise ValueError("缺少 cashflow.xlsx 中的“购建固定资产、无形资产和其他长期资产支付的现金”")
        ocf = calculate_ttm(accounts["ocf"], output_col="ttm_ocf_yuan")
        capex = calculate_ttm(accounts["capex"], output_col="ttm_capex_yuan")
        df = merge_on_report_date([ocf, capex])
        df["free_cash_flow_yiyuan"] = (df["ttm_ocf_yuan"] - df["ttm_capex_yuan"]) / 1e8
        note = f"本图使用 {accounts['ocf'].file_name} 中的“{accounts['ocf'].account_name}”和“{accounts['capex'].account_name}”；两项均按累计季度值还原单季度后滚动四个季度求和，自由现金流=TTM经营活动现金流净额-TTM资本开支。"
        line_chart(company, "自由现金流趋势分析", df, [{"col": "free_cash_flow_yiyuan", "label": "自由现金流"}], "金额（亿元）", note, path)
        return df[["report_date", "free_cash_flow_yiyuan"]]

    def balance_structure(path):
        assets = year_end(_yiyuan(accounts["total_assets"].data.rename(columns={"value_yuan": "assets_yuan"}), "assets_yuan", "assets_yiyuan"))
        liabilities = year_end(_yiyuan(accounts["total_liabilities"].data.rename(columns={"value_yuan": "liabilities_yuan"}), "liabilities_yuan", "liabilities_yiyuan"))
        equity = year_end(_yiyuan(accounts["equity"].data.rename(columns={"value_yuan": "equity_yuan"}), "equity_yuan", "equity_yiyuan"))
        df = merge_on_report_date([assets[["report_date", "assets_yiyuan"]], liabilities[["report_date", "liabilities_yiyuan"]], equity[["report_date", "equity_yiyuan"]]])
        note = f"本图使用 {accounts['total_assets'].file_name} 中的“{accounts['total_assets'].account_name}”“{accounts['total_liabilities'].account_name}”“{accounts['equity'].account_name}”；按年末资产负债表时点余额绘制，并统一换算为亿元。"
        grouped_bar_chart(company, "总资产总负债所有者权益趋势分析", df, [{"col": "assets_yiyuan", "label": "总资产"}, {"col": "liabilities_yiyuan", "label": "总负债"}, {"col": "equity_yiyuan", "label": "所有者权益"}], "金额（亿元）", note, path)
        return df

    def cash_debt(path):
        cash = year_end(_yiyuan(accounts["cash"].data.rename(columns={"value_yuan": "cash_yuan"}), "cash_yuan", "cash_yiyuan"))
        debt_accounts = []
        for idx, name in enumerate(ACCOUNT_NAMES["interest_debt"]):
            account = read_account(files["balance"], [name], value_col=f"debt_{idx}_yuan")
            if account is not None:
                debt_accounts.append(account)
        debt = _sum_accounts(debt_accounts, "interest_debt_yuan")
        if debt is None:
            raise ValueError("缺少有息负债科目：短期借款、一年内到期的非流动负债、长期借款、应付债券或租赁负债")
        debt = year_end(_yiyuan(debt, "interest_debt_yuan", "interest_debt_yiyuan"))
        df = merge_on_report_date([cash[["report_date", "cash_yiyuan"]], debt[["report_date", "interest_debt_yiyuan"]]])
        note = f"本图使用 {accounts['cash'].file_name} 中的“{accounts['cash'].account_name}”以及 balance.xlsx 中可识别的短期借款、一年内到期的非流动负债、长期借款、应付债券、租赁负债；有息负债为上述科目加总，按年末时点余额换算为亿元。"
        grouped_bar_chart(company, "货币资金与有息负债对比分析", df, [{"col": "cash_yiyuan", "label": "货币资金"}, {"col": "interest_debt_yiyuan", "label": "有息负债"}], "金额（亿元）", note, path)
        return df

    def turnover(path):
        if accounts["receivable"] is None or accounts["inventory"] is None:
            raise ValueError("缺少应收账款或存货科目")
        revenue = year_end(accounts["revenue"].data.rename(columns={"value_yuan": "revenue_yuan"}))
        receivable = year_end(accounts["receivable"].data.rename(columns={"value_yuan": "receivable_yuan"}))
        inventory = year_end(accounts["inventory"].data.rename(columns={"value_yuan": "inventory_yuan"}))
        df = merge_on_report_date([revenue, receivable, inventory])
        df["receivable_turnover"] = df["revenue_yuan"] / df["receivable_yuan"]
        df["inventory_turnover"] = df["revenue_yuan"] / df["inventory_yuan"]
        note = f"本图使用 {accounts['revenue'].file_name} 的“{accounts['revenue'].account_name}”和 {accounts['receivable'].file_name} 的“{accounts['receivable'].account_name}”“{accounts['inventory'].account_name}”；按年末报告期绘制，应收账款周转率=营业收入/应收账款，存货周转率=营业收入/存货。"
        line_chart(company, "应收账款与存货周转指标分析", df, [{"col": "receivable_turnover", "label": "应收账款周转率"}, {"col": "inventory_turnover", "label": "存货周转率"}], "周转次数", note, path)
        return df[["report_date", "receivable_turnover", "inventory_turnover"]]

    run("营业收入与净利润趋势分析", revenue_profit)
    run("毛利率与净利率趋势分析", margin)
    run("ROE与ROA趋势分析", returns)
    run("资产负债率趋势分析", debt_ratio)
    run("经营活动现金流与净利润对比分析", ocf_profit)
    run("自由现金流趋势分析", free_cash_flow)
    run("总资产总负债所有者权益趋势分析", balance_structure)
    run("货币资金与有息负债对比分析", cash_debt)
    run("应收账款与存货周转指标分析", turnover)
    return generated, skipped, accounts


def generate_market_charts(company, accounts, report_dir, period_years=5):
    generated = []
    skipped = []
    chart_info = f"近{period_years}年市盈率估值分析"
    try:
        end = pd.Timestamp.today().normalize()
        start = end - pd.DateOffset(years=period_years, months=6)
        daily = fetch_daily_marketcap(company["stock_code"], start, end, company.get("exchange", ""))
        weekly = to_weekly_last_trade_day(daily)
        weekly = weekly[weekly["date"] >= end - pd.DateOffset(years=period_years)].copy()
        profit = calculate_ttm(accounts["net_profit"], output_col="ttm_profit_yuan")
        profit = profit[profit["ttm_profit_yuan"] > 0].sort_values("report_date")
        pe = pd.merge_asof(
            weekly.sort_values("date"),
            profit[["report_date", "ttm_profit_yuan", "ttm_profit_yuan_yiyuan"]],
            left_on="date",
            right_on="report_date",
            direction="nearest",
        )
        pe["pe_ratio"] = pe["marketcap_yiyuan"] / pe["ttm_profit_yuan_yiyuan"]
        pe = pe.rename(columns={"date": "report_date", "report_date": "matched_profit_report_date"})
        pe["report_date"] = pe["report_date"]
        path = figure_path(company, chart_info)
        note = f"本图使用 AkShare 百度股市通历史总市值，并用交易日行情过滤为每周最后一个交易日；净利润使用 {accounts['net_profit'].file_name} 中距离该周最近季度的滚动净利润；市盈率=周度总市值/TTM净利润。"
        valuation_chart(company, chart_info, pe, "pe_ratio", "市盈率", "市盈率", note, path)
        _save_csv(pe, report_dir, company["company_code"], chart_info)
        generated.append({"chart": chart_info, "path": str(path)})
    except Exception as exc:
        skipped.append({"chart": chart_info, "reason": str(exc)})
    return generated, skipped
