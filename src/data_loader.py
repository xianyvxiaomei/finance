from pathlib import Path
import warnings

import pandas as pd
import yaml

from src.utils import normalize_text, project_path


DATE_KEYWORDS = ("报告期", "日期", "报表日期", "时间", "date")
SUPPORTED_EXTENSIONS = (".xlsx", ".xls", ".xlsm")


def load_companies(config_path=None):
    config_path = Path(config_path) if config_path else project_path("config", "companies.yaml")
    with open(config_path, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}
    companies = data.get("companies", {})
    for key, company in companies.items():
        company.setdefault("key", key)
        company["stock_code"] = str(company["stock_code"]).zfill(6)
    return companies


def get_company(key="byd", config_path=None):
    companies = load_companies(config_path)
    if key not in companies:
        raise KeyError(f"未在 config/companies.yaml 中找到公司配置：{key}")
    return companies[key]


def locate_statement_file(company, stem, preferred=None):
    raw_dir = project_path(company["raw_data_dir"])
    candidates = []
    if preferred:
        candidates.append(raw_dir / preferred)
    candidates.extend(raw_dir / f"{stem}{ext}" for ext in SUPPORTED_EXTENSIONS)
    for path in candidates:
        if path.exists():
            return path
    names = ", ".join(path.name for path in candidates)
    raise FileNotFoundError(f"未找到 {stem} 数据文件，已尝试：{names}")


def _to_number(series):
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("--", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _looks_like_date(value):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return pd.notna(pd.to_datetime(value, errors="coerce"))


def _wide_statement_to_long(raw):
    date_row = None
    date_columns = None
    for row_idx in range(min(10, len(raw))):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            parsed = pd.to_datetime(raw.iloc[row_idx], errors="coerce")
        cols = [idx for idx, value in enumerate(parsed) if pd.notna(value)]
        if len(cols) >= 2:
            date_row = row_idx
            date_columns = cols
            break
    if date_row is None:
        raise ValueError("无法识别财报日期行，请检查是否包含报告期/日期字段")

    dates = pd.to_datetime(raw.iloc[date_row, date_columns], errors="coerce")
    records = []
    for row_idx in range(date_row + 1, len(raw)):
        account = raw.iloc[row_idx, 0]
        if pd.isna(account):
            continue
        values = _to_number(raw.iloc[row_idx, date_columns])
        for report_date, value in zip(dates, values):
            if pd.notna(report_date) and pd.notna(value):
                records.append(
                    {
                        "report_date": report_date,
                        "account": str(account).strip(),
                        "account_key": normalize_text(account),
                        "value": value,
                    }
                )
    return pd.DataFrame(records).sort_values(["account", "report_date"]).reset_index(drop=True)


def _tabular_statement_to_long(raw):
    header_row = None
    date_col = None
    for row_idx in range(min(10, len(raw))):
        row_values = raw.iloc[row_idx].astype(str).tolist()
        for col_idx, value in enumerate(row_values):
            value_clean = value.strip().lower()
            if any(keyword.lower() in value_clean for keyword in DATE_KEYWORDS):
                header_row = row_idx
                date_col = col_idx
                break
        if header_row is not None:
            break
    if header_row is None:
        raise ValueError("无法识别日期列，请检查是否包含报告期/日期/报表日期等字段")

    df = raw.iloc[header_row + 1 :].copy()
    df.columns = raw.iloc[header_row].astype(str).str.strip()
    date_name = df.columns[date_col]
    df = df.rename(columns={date_name: "report_date"})
    df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
    df = df.dropna(subset=["report_date"])
    value_columns = [col for col in df.columns if col != "report_date"]
    for col in value_columns:
        df[col] = _to_number(df[col])
    long = df.melt(id_vars="report_date", var_name="account", value_name="value").dropna(subset=["value"])
    long["account_key"] = long["account"].map(normalize_text)
    return long.sort_values(["account", "report_date"]).reset_index(drop=True)


def read_statement_long(path):
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"不支持的文件类型：{path.suffix}")
    raw = pd.read_excel(path, sheet_name=0, header=None)
    first_col = raw.iloc[:, 0].astype(str)
    if first_col.str.contains("科目", na=False).any() or raw.iloc[0].map(_looks_like_date).sum() >= 2:
        return _wide_statement_to_long(raw)
    return _tabular_statement_to_long(raw)


def match_account(long_df, candidates):
    account_map = long_df[["account", "account_key"]].drop_duplicates()
    candidate_keys = [normalize_text(candidate) for candidate in candidates]

    for key in candidate_keys:
        exact = account_map[account_map["account_key"] == key]
        if not exact.empty:
            return exact.iloc[0]["account"]

    matches = []
    for candidate, key in zip(candidates, candidate_keys):
        # 字段名来源可能有“*”“一、”“(元)”等差异；这里做轻量清洗和包含匹配。
        mask = account_map["account_key"].str.contains(key, regex=False, na=False)
        for _, row in account_map[mask].iterrows():
            if "同比增长率" not in row["account_key"] or "同比增长率" in key:
                matches.append((len(row["account_key"]), candidate, row["account"]))
    if matches:
        matches.sort(key=lambda item: item[0])
        return matches[0][2]
    raise KeyError(f"未找到字段：{candidates}")


def read_account_series(path, candidates, value_col="value"):
    long_df = read_statement_long(path)
    account = match_account(long_df, candidates)
    out = long_df[long_df["account"] == account][["report_date", "value"]].copy()
    out = out.rename(columns={"value": value_col}).sort_values("report_date").reset_index(drop=True)
    return out, account
