import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_loader import get_company, locate_statement_file, read_account_series
from src.financial_metrics import calculate_ttm, merge_on_report_date, to_yiyuan
from src.market_data import fetch_weekly_marketcap


def company():
    return get_company("byd")


def read_series(company_cfg, stem, candidates, preferred=None, value_col="value"):
    path = locate_statement_file(company_cfg, stem, preferred)
    df, account = read_account_series(path, candidates, value_col=value_col)
    return df, account, path


def ttm_yiyuan(df, value_col, output_col, cumulative=True):
    out = calculate_ttm(df, value_col, output_col=f"{output_col}_yuan", cumulative=cumulative)
    out[output_col] = to_yiyuan(out[f"{output_col}_yuan"])
    return out[["report_date", output_col]]


def point_yiyuan(df, value_col, output_col):
    out = df.copy()
    out[output_col] = to_yiyuan(out[value_col])
    return out[["report_date", output_col]]


def load_market(company_cfg, years, extra_months=6):
    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=years, months=extra_months)
    weekly = fetch_weekly_marketcap(
        company_cfg["stock_code"],
        start,
        end,
        company_cfg.get("exchange"),
    )
    return weekly[weekly["date"] >= end - pd.DateOffset(years=years)].copy()


def merge_frames(*frames):
    return merge_on_report_date(list(frames)).dropna().reset_index(drop=True)
