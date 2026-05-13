import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class AccountData:
    data: pd.DataFrame
    file_name: str
    account_name: str


def normalize_text(value):
    if pd.isna(value):
        return ""
    return (
        str(value)
        .replace("\n", "")
        .replace("\r", "")
        .replace(" ", "")
        .replace("\u3000", "")
        .replace("*", "")
        .strip()
    )


def strip_unit(label):
    text = normalize_text(label)
    text = re.sub(r"[（(].*?[）)]", "", text)
    return text.strip()


def parse_report_date(value):
    if pd.isna(value):
        return pd.NaT

    text = normalize_text(value)
    parsed = pd.to_datetime(text, errors="coerce")
    if pd.notna(parsed):
        return parsed

    year_match = re.search(r"(19\d{2}|20\d{2})", text)
    if not year_match:
        return pd.NaT

    year = int(year_match.group(1))
    if any(key in text for key in ["一季", "1季", "Q1", "q1"]):
        return pd.Timestamp(year, 3, 31)
    if any(key in text for key in ["中报", "半年", "二季", "2季", "Q2", "q2"]):
        return pd.Timestamp(year, 6, 30)
    if any(key in text for key in ["三季", "3季", "Q3", "q3"]):
        return pd.Timestamp(year, 9, 30)
    if any(key in text for key in ["年报", "年度", "四季", "4季", "Q4", "q4"]):
        return pd.Timestamp(year, 12, 31)
    return pd.NaT


def clean_number(value):
    if pd.isna(value):
        return np.nan
    text = str(value).strip()
    if text in ["", "-", "--", "nan", "None"]:
        return np.nan

    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = (
        text.replace(",", "")
        .replace("，", "")
        .replace("%", "")
        .replace("元", "")
        .replace("万元", "")
        .replace("亿元", "")
        .replace("亿", "")
    )
    number = pd.to_numeric(text, errors="coerce")
    if pd.isna(number):
        return np.nan
    return -number if negative else number


def infer_unit_multiplier(label):
    text = normalize_text(label)
    if "亿元" in text:
        return 1e8
    if "万元" in text:
        return 1e4
    return 1.0


def read_raw_sheet(file_path):
    df = pd.read_excel(file_path, sheet_name=0, header=None)
    return df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)


def find_date_row(df, before_row=None):
    row_range = range(0, before_row) if before_row is not None else range(len(df))
    for row_idx in row_range:
        dates = [parse_report_date(value) for value in df.iloc[row_idx].values]
        if sum(pd.notna(date) for date in dates) >= 2:
            return row_idx
    return None


def find_account_row(df, names, exclude=None):
    exclude = exclude or ["同比", "增长率", "占比"]
    normalized_names = [normalize_text(name) for name in names]

    exact_candidates = []
    fuzzy_candidates = []
    for row_idx, row in df.iterrows():
        for value in row.values:
            text = normalize_text(value)
            if not text or any(bad in text for bad in exclude):
                continue
            text_no_unit = strip_unit(text)
            if text_no_unit in normalized_names or text in normalized_names:
                exact_candidates.append((row_idx, text))
            elif any(name in text_no_unit or name in text for name in normalized_names):
                fuzzy_candidates.append((row_idx, text))

    candidates = exact_candidates or fuzzy_candidates
    if not candidates:
        return None, None
    return sorted(candidates, key=lambda item: item[0])[0]


def read_account(file_path, names, value_col="value_yuan", exclude=None):
    file_path = Path(file_path)
    df = read_raw_sheet(file_path)
    row_idx, account_name = find_account_row(df, names, exclude=exclude)
    if row_idx is None:
        return None

    date_row_idx = find_date_row(df, before_row=row_idx)
    if date_row_idx is None:
        return None

    records = []
    multiplier = infer_unit_multiplier(account_name)
    for col in df.columns:
        report_date = parse_report_date(df.iloc[date_row_idx, col])
        value = clean_number(df.iloc[row_idx, col])
        if pd.notna(report_date) and pd.notna(value):
            records.append({"report_date": report_date, value_col: value * multiplier})

    if not records:
        return None

    data = pd.DataFrame(records).drop_duplicates("report_date", keep="last")
    data = data.sort_values("report_date").reset_index(drop=True)
    return AccountData(data=data, file_name=file_path.name, account_name=account_name)


def read_ratio_account(file_path, names, value_col):
    account = read_account(file_path, names, value_col=value_col)
    if account is None:
        return None
    data = account.data.copy()
    if data[value_col].abs().max() <= 1.5:
        data[value_col] = data[value_col] * 100
    return AccountData(data=data, file_name=account.file_name, account_name=account.account_name)


def calculate_ttm(account, source_col="value_yuan", output_col="ttm_yuan"):
    data = account.data.sort_values("report_date").drop_duplicates("report_date").copy()
    data["year"] = data["report_date"].dt.year
    data["quarter"] = data["report_date"].dt.quarter
    data["quarter_yuan"] = data.groupby("year")[source_col].diff()
    data.loc[data["quarter"] == 1, "quarter_yuan"] = data.loc[data["quarter"] == 1, source_col]
    data[output_col] = data["quarter_yuan"].rolling(4).sum()
    data = data.dropna(subset=[output_col]).copy()
    data[f"{output_col}_yiyuan"] = data[output_col] / 1e8
    return data[["report_date", output_col, f"{output_col}_yiyuan"]]


def year_end(data, date_col="report_date"):
    out = data.copy()
    out[date_col] = pd.to_datetime(out[date_col], errors="coerce")
    out = out.dropna(subset=[date_col]).sort_values(date_col)
    yearly = out[out[date_col].dt.month == 12].copy()
    return yearly if not yearly.empty else out


def merge_on_report_date(frames):
    merged = None
    for frame in frames:
        merged = frame if merged is None else merged.merge(frame, on="report_date", how="inner")
    return merged.sort_values("report_date").reset_index(drop=True)
