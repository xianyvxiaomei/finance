from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_path(*parts):
    return PROJECT_ROOT.joinpath(*parts)


def ensure_dir(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def normalize_text(value):
    text = str(value).strip()
    text = text.replace("*", "")
    text = text.replace("其中：", "")
    text = re.sub(r"^[一二三四五六七八九十]+、", "", text)
    text = re.sub(r"[()（）]", "", text)
    text = text.replace("元", "")
    text = re.sub(r"\s+", "", text)
    return text


def chart_title(company, chart_name):
    return f"{company['company_name']}+{company['stock_code']}+{chart_name}"


def figure_path(company, chart_name):
    output_dir = ensure_dir(project_path(company.get("output_dir", f"outputs/figures/{company['key']}")))
    return output_dir / f"{chart_title(company, chart_name)}.png"


def warn_missing_fields(group_name, missing_fields):
    if missing_fields:
        print(f"[提示] {group_name} 缺少字段，已跳过：{', '.join(missing_fields)}")
