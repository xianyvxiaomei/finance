import numpy as np
import pandas as pd


def to_yiyuan(value):
    return value / 1e8


def cumulative_to_quarterly(df, value_col):
    data = df[["report_date", value_col]].dropna().copy()
    data["report_date"] = pd.to_datetime(data["report_date"], errors="coerce")
    data = data.dropna(subset=["report_date"]).sort_values("report_date")
    data["year"] = data["report_date"].dt.year
    data["quarter"] = data["report_date"].dt.quarter
    data["quarter_value"] = data[value_col]

    by_year = {}
    for idx, row in data.iterrows():
        year = int(row["year"])
        quarter = int(row["quarter"])
        current = row[value_col]
        previous = by_year.get((year, quarter - 1))
        if quarter > 1 and previous is not None and pd.notna(current) and pd.notna(previous):
            data.loc[idx, "quarter_value"] = current - previous
        by_year[(year, quarter)] = current

    return data[["report_date", "quarter_value"]]


def calculate_ttm(df, value_col, output_col=None, min_periods=4, cumulative=True):
    output_col = output_col or f"{value_col}_ttm"
    if cumulative:
        quarterly = cumulative_to_quarterly(df, value_col)
    else:
        quarterly = df[["report_date", value_col]].dropna().copy()
        quarterly["report_date"] = pd.to_datetime(quarterly["report_date"], errors="coerce")
        quarterly = quarterly.dropna(subset=["report_date"]).sort_values("report_date")
        quarterly = quarterly.rename(columns={value_col: "quarter_value"})
    quarterly[output_col] = quarterly["quarter_value"].rolling(4, min_periods=min_periods).sum()
    return quarterly[["report_date", output_col]].dropna().reset_index(drop=True)


def merge_on_report_date(frames):
    frames = [frame.copy() for frame in frames if frame is not None and not frame.empty]
    if not frames:
        return pd.DataFrame()
    merged = frames[0]
    for frame in frames[1:]:
        merged = pd.merge(merged, frame, on="report_date", how="outer")
    return merged.sort_values("report_date").reset_index(drop=True)


def match_latest_report(market_df, financial_df, market_date_col="date", report_date_col="report_date"):
    left = market_df.sort_values(market_date_col).copy()
    right = financial_df.sort_values(report_date_col).copy()
    return pd.merge_asof(
        left,
        right,
        left_on=market_date_col,
        right_on=report_date_col,
        direction="backward",
    )


def cagr(latest, base, years=5):
    latest = float(latest) if pd.notna(latest) else np.nan
    base = float(base) if pd.notna(base) else np.nan
    if latest <= 0 or base <= 0:
        return np.nan
    return (latest / base) ** (1 / years) - 1
