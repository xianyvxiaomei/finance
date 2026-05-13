import pandas as pd

from _common import company
from src.data_loader import locate_statement_file, read_statement_long
from src.financial_metrics import to_yiyuan
from src.plot_style import COLORS, snapshot_bar_chart
from src.utils import normalize_text, warn_missing_fields


CHART = "最新季度资产负债表结构图"
NOTE = "本图基于 balance.xlsx 最新季度数据，将资产负债表科目合并为简化栏目，金额单位为亿元。蓝色代表资产类项目，红色代表负债类项目。"

ASSET_GROUPS = [
    ("现金", ["货币资金", "结算备付金", "交易性金融资产"]),
    ("应收款", [{"fields": ["应收票据", "应收账款"], "fallback": ["应收票据及应收账款"]}, "应收款项融资", "其他应收款"]),
    ("预付款", ["预付账款"]),
    ("存货", ["存货"]),
    ("其他流动", ["其他流动资产", "买入返售金融资产"]),
    ("长期投资", ["债权投资", "长期应收款", "长期股权投资"]),
    ("固定资产", ["固定资产", "在建工程"]),
    ("无形资产&商誉", ["生物性资产", "使用权资产", "无形资产", "商誉"]),
    ("其他固定", ["长期待摊费用", "递延所得税资产", "其他非流动资产"]),
]

LIABILITY_GROUPS = [
    ("短期借款", ["短期借款", "一年内到期的非流动负债"]),
    ("应付款", [{"fields": ["应付票据", "应付账款"], "fallback": ["应付票据及应付账款"]}, "其他应付款"]),
    ("预收款", ["预收账款", "合同负债"]),
    ("薪酬&税", ["应付职工薪酬", "应交税费"]),
    ("其他负债", ["其他流动负债"]),
    ("长期借款", ["长期借款", "应付债券"]),
    ("其他非流动负债", ["租赁负债", "长期应付款", "递延所得税负债", "其他非流动负债"]),
]

FIELD_ALIASES = {
    "固定资产": ["固定资产合计"],
    "在建工程": ["在建工程合计"],
    "其他应收款": ["其他应收款合计"],
    "其他应付款": ["其他应付款合计"],
    "预付账款": ["预付款项"],
    "生物性资产": ["生产性生物资产"],
}


def latest_value(long_df, latest_date, field_name):
    account_map = long_df[["account", "account_key"]].drop_duplicates()
    aliases = [field_name, *FIELD_ALIASES.get(field_name, [])]
    candidates = []
    for alias in aliases:
        candidates.extend([alias, f"{alias}(元)", f"{alias}合计", f"{alias}合计(元)"])

    for candidate in candidates:
        key = normalize_text(candidate)
        exact = account_map[account_map["account_key"] == key]
        if exact.empty:
            continue
        account = exact.iloc[0]["account"]
        value = long_df[(long_df["report_date"] == latest_date) & (long_df["account"] == account)]["value"]
        if not value.empty and pd.notna(value.iloc[0]):
            return value.iloc[0]
    raise KeyError(field_name)


def build_item(long_df, latest_date, item):
    if isinstance(item, dict):
        found = 0
        total = 0
        missing = []
        for field in item["fields"]:
            try:
                total += latest_value(long_df, latest_date, field)
                found += 1
            except KeyError:
                missing.append(field)
        if found:
            return total, missing

        fallback_total = 0
        fallback_missing = []
        for field in item["fallback"]:
            try:
                fallback_total += latest_value(long_df, latest_date, field)
            except KeyError:
                fallback_missing.append(field)
        if fallback_total:
            return fallback_total, []
        return 0, missing + fallback_missing

    try:
        return latest_value(long_df, latest_date, item), []
    except KeyError:
        return 0, [item]


def build_group(long_df, latest_date, label, fields):
    total = 0
    missing = []
    for item in fields:
        value, item_missing = build_item(long_df, latest_date, item)
        total += value
        missing.extend(item_missing)
    warn_missing_fields(label, missing)
    return to_yiyuan(total) if total else None


def main():
    cfg = company()
    path = locate_statement_file(cfg, "balance", "balance.xlsx")
    long_df = read_statement_long(path)
    latest_date = long_df["report_date"].max()

    labels, values, colors = [], [], []
    for label, fields in ASSET_GROUPS:
        value = build_group(long_df, latest_date, label, fields)
        if value is not None:
            labels.append(label)
            values.append(value)
            colors.append(COLORS["blue"])
    asset_count = len(labels)
    for label, fields in LIABILITY_GROUPS:
        value = build_group(long_df, latest_date, label, fields)
        if value is not None:
            labels.append(label)
            values.append(value)
            colors.append(COLORS["red"])

    snapshot_bar_chart(cfg, CHART, labels, values, colors, NOTE, separator_index=asset_count)


if __name__ == "__main__":
    main()
