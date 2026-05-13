import pandas as pd

from src.config import COMPANY_CONFIG_FILE, FIGURE_DIR, PROJECT_DIR


def read_company_config_file():
    try:
        companies = pd.read_csv(COMPANY_CONFIG_FILE, dtype=str, encoding="utf-8-sig")
    except UnicodeDecodeError:
        companies = pd.read_csv(COMPANY_CONFIG_FILE, dtype=str, encoding="gbk")

    companies.columns = companies.columns.str.strip()
    for col in companies.columns:
        companies[col] = companies[col].fillna("").astype(str).str.strip()
    return companies


def load_company_config(company_code):
    companies = read_company_config_file()
    required = ["company_code", "company_name", "stock_code"]
    missing = [col for col in required if col not in companies.columns]
    if missing:
        raise ValueError(f"companies.csv 缺少必要列：{missing}")

    matched = companies[companies["company_code"] == company_code]
    if matched.empty:
        available = ", ".join(companies["company_code"].tolist())
        raise ValueError(f"companies.csv 中找不到公司：{company_code}。可用公司：{available}")

    company = matched.iloc[0].to_dict()
    company["stock_code"] = str(company["stock_code"]).zfill(6)
    company["exchange"] = company.get("exchange", "").lower()
    return company


def get_company_file(company, key, default_filename):
    value = str(company.get(key, "")).strip()
    if not value or value.lower() == "nan":
        value = f"data/raw/{company['company_code']}/{default_filename}"
    return PROJECT_DIR / value


def chart_title(company, chart_info):
    return f"{company['company_name']}+{company['stock_code']}+{chart_info}"


def figure_path(company, chart_info):
    out_dir = FIGURE_DIR / company["company_code"]
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"{chart_title(company, chart_info)}.png"
