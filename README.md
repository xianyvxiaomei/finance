# 多公司财务基本面分析绘图工具

本项目用于基于上市公司财务报表和市场行情数据，绘制公司财务基本面分析图表，支持多公司复用。当前以比亚迪作为示例公司，后续可以通过配置文件快速切换到其他上市公司。

## 当前示例公司

- 公司名称：比亚迪
- 股票代码：002594
- 原始数据目录：`data/raw/byd`
- 图片输出目录：`outputs/figures/byd`

## 目录结构

```text
finance/
├─ config/
│  └─ companies.yaml
├─ src/
│  ├─ data_loader.py
│  ├─ financial_metrics.py
│  ├─ market_data.py
│  ├─ plot_style.py
│  └─ utils.py
├─ scripts/
│  ├─ plot_01_revenue_market_value.py
│  ├─ plot_02_revenue_cash_received.py
│  ├─ plot_03_net_profit_operating_cashflow.py
│  ├─ plot_04_cost_margin.py
│  ├─ plot_05_expenses_analysis.py
│  ├─ plot_06_balance_sheet_snapshot.py
│  ├─ plot_07_revenue_payables.py
│  ├─ plot_08_five_year_growth.py
│  ├─ plot_09_ps_valuation.py
│  └─ plot_10_pe_valuation.py
├─ data/
│  └─ raw/
│     └─ byd/
├─ outputs/
│  └─ figures/
│     └─ byd/
├─ requirements.txt
└─ README.md
```

## 数据文件要求

`data/raw/<company>/` 必须包含以下文件，格式必须为 `.xlsx`：

注意：从同花顺网站上下载的Excel表格，必须手动打开然后另存为xlsx格式才能被脚本读取。

- `main.xlsx` ：主要财务指标，例如营业总收入、净利润、销售毛利率。
- `income.xlsx`：利润表，例如营业总成本、销售费用、管理费用、研发费用。
- `balance.xlsx`：资产负债表，例如货币资金、应付账款、所有者权益。
- `cashflow.xlsx` ：现金流量表，例如主业收现、经营现金流净额。

## 安装依赖

```bash
pip install -r requirements.txt
```

依赖至少包括：`pandas`、`numpy`、`matplotlib`、`openpyxl`、`xlrd`、`akshare`、`pyyaml`。

## 运行方式

按公司批量生成图表：

```bash
python scripts/run_company_analysis.py --company byd
```

如果只想检查财报数据和非联网图表，可以先跳过需要 AkShare 行情数据的估值图：

```bash
python scripts/run_company_analysis.py --company byd --skip-market
```

单张图独立运行：

```bash
python scripts/plot_01_revenue_market_value.py
python scripts/plot_09_ps_valuation.py
```

所有脚本默认读取 `config/companies.yaml` 中的 `byd` 配置，并把图片保存到 `outputs/figures/byd`。

## 调试方法

### 1. 先检查代码是否可执行

在项目根目录执行下面的命令，先确认所有 Python 文件能被解析、每个单图脚本只调用一个绘图函数：

```bash
set PYTHONDONTWRITEBYTECODE=1
python -c "from pathlib import Path; import ast; files=list(Path('src').glob('*.py'))+list(Path('scripts').glob('*.py')); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'OK: parsed {len(files)} Python files')"
python scripts/validate_plot_scripts.py
```

PowerShell 中可以使用：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -c "from pathlib import Path; import ast; files=list(Path('src').glob('*.py'))+list(Path('scripts').glob('*.py')); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'OK: parsed {len(files)} Python files')"
python scripts/validate_plot_scripts.py
```

`PYTHONDONTWRITEBYTECODE=1` 可以避免 Python 写入 `__pycache__`，适合在 pyc 文件权限异常时做纯执行性检查。

### 2. 按公司调试

公司配置在 `config/companies.yaml`。每次调试一个公司时，先确认该公司节点包含：

- `company_name`：公司名称
- `stock_code`：股票代码
- `exchange`：交易所，例如 `sz` 或 `sh`
- `raw_data_dir`：原始财报目录，例如 `data/raw/byd`
- `output_dir`：图片输出目录，例如 `outputs/figures/byd`

推荐先运行非联网版本：

```bash
python scripts/run_company_analysis.py --company byd --skip-market
```

这一步能验证本地 Excel 财报、字段匹配、指标计算和大部分绘图逻辑。如果这里失败，优先检查报错中提到的原始文件、会计科目候选名和日期字段。

非联网图表通过后，再运行完整版本：

```bash
python scripts/run_company_analysis.py --company byd
```

完整版本会获取 AkShare 行情或估值相关数据。如果只在完整版本失败，问题通常集中在网络、AkShare 接口、股票代码、交易所或行情数据日期范围。

每次批量运行后查看：

- 图片：`outputs/figures/<company>/`
- 调试摘要：`outputs/reports/<company>_run_summary.md`
- 中间数据报表：`outputs/reports/<company>_*.csv`

### 3. 按单张图调试

单图脚本都在 `scripts/plot_XX_*.py`，每个脚本对应一幅图。调试某一幅图时，直接运行对应脚本，例如：

```bash
python scripts/plot_04_cost_margin.py
python scripts/plot_13_cash_interest_debt.py
```

单图脚本默认读取 `scripts/_common.py` 中 `company()` 返回的公司，目前默认为：

```python
def company():
    return get_company("byd")
```

如果要临时调试其他公司，可以把 `"byd"` 改成 `config/companies.yaml` 中的公司代码，例如 `"midea"` 或 `"catl"`；调试结束后再改回常用默认公司。

建议的单图排查顺序：

1. 先看脚本顶部的 `CHART` 和 `NOTE`，确认图名和口径是否正确。
2. 查看 `read_series(...)` 里的文件名和会计科目候选名，确认它们能匹配 `data/raw/<company>/` 下的 Excel。
3. 如果是 TTM 图，检查 `ttm_yiyuan(...)` 的 `cumulative` 参数是否符合原始报表口径。
4. 如果是市值、PS、PE 图，先确认 AkShare 能获取该股票的行情或估值数据。
5. 运行单图脚本后，到 `outputs/figures/<company>/` 查看生成图片，到 `outputs/reports/` 查看对应 CSV 中间结果。

### 4. 常见问题定位

- `FileNotFoundError`：检查 `raw_data_dir` 和文件名，例如 `main.xlsx`、`income.xlsx`、`balance.xlsx`、`cashflow.xlsx`。
- 找不到会计科目：在对应单图脚本的候选字段列表中补充 Excel 里的实际科目名称。
- 日期或 TTM 结果异常：检查原始报表是否为季度值或年内累计值，并核对 `cumulative` 参数。
- 行情图失败：先用 `--skip-market` 确认财报图可执行，再单独排查 AkShare、网络、股票代码和交易所。
- 图片中文乱码：检查 Matplotlib 中文字体配置，相关逻辑在 `src/plot_style.py`。

## 当前支持图表

1. 比亚迪+002594+市值与营业总收入趋势图
2. 比亚迪+002594+营业总收入和主业收现趋势图
3. 比亚迪+002594+净利润和经营现金流净额趋势图
4. 比亚迪+002594+成本和毛利率分析
5. 比亚迪+002594+销售费用、管理费用和研发费用分析
6. 比亚迪+002594+最新季度资产负债表结构图
7. 比亚迪+002594+滚动营业总收入和应付账款对比图
8. 比亚迪+002594+近五年综合增长率
9. 比亚迪+002594+五年市销率估值分析
10. 比亚迪+002594+十年市盈率估值分析

## 多公司复用方式

后续新增公司时，只需要在 `config/companies.yaml` 中新增公司名称、股票代码、交易所、原始数据目录和输出目录，例如：

```yaml
companies:
  example:
    company_name: 示例公司
    stock_code: "000001"
    exchange: sz
    raw_data_dir: data/raw/example
    output_dir: outputs/figures/example
```

然后在对应 `data/raw/example/` 放入同名财报文件即可。绘图脚本里的字段候选名保持通用，若新公司导出字段不同，再补充候选字段。

## 注意事项

- TTM 指标按任意财报期向前倒推四个季度汇总。利润表和现金流量表若为年内累计口径，会先还原为单季度值，再滚动四季度求和。
- 金额类指标统一转换为亿元。
- 市值数据通过 AkShare 获取，口径为历史总市值；交易日由日行情过滤，每周市值取每周最后一个交易日。
- 每周市值取每周最后一个交易日。
- PS/PE 估值使用距离该周交易日最近且不晚于该日期的季度 TTM 财报数据。
- 所有图表标题都按“公司名称+股票代码+具体图表名称”生成，其中 `+` 会真实显示在图片标题中。
- 所有图表底部均包含指标计算、原始文件、会计科目和滚动口径说明。
