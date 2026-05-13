from _common import company, merge_frames, read_series, ttm_yiyuan
from src.plot_style import COLORS, line_bar_chart


CHART = "销售费用、管理费用和研发费用分析"
NOTE = "销售费用、管理费用和研发费用均来自 income.xlsx；滚动营业总收入来自 main.xlsx。所有金额指标均采用最近四个季度加总，并转换为亿元。"


def main():
    cfg = company()
    selling, _, _ = read_series(cfg, "income", ["销售费用(元)"], preferred="income.xlsx", value_col="selling_expense")
    admin, _, _ = read_series(cfg, "income", ["管理费用(元)"], preferred="income.xlsx", value_col="admin_expense")
    rd, _, _ = read_series(cfg, "income", ["研发费用(元)"], preferred="income.xlsx", value_col="rd_expense")
    revenue, _, _ = read_series(cfg, "main", ["营业总收入", "营业总收入(元)"], preferred="main.xlsx", value_col="revenue")
    df = merge_frames(
        ttm_yiyuan(selling, "selling_expense", "selling_expense_ttm_yiyuan"),
        ttm_yiyuan(admin, "admin_expense", "admin_expense_ttm_yiyuan"),
        ttm_yiyuan(rd, "rd_expense", "rd_expense_ttm_yiyuan"),
        ttm_yiyuan(revenue, "revenue", "revenue_ttm_yiyuan"),
    )
    line_bar_chart(
        cfg,
        CHART,
        df,
        lines=[
            {"col": "selling_expense_ttm_yiyuan", "label": "销售费用", "color": COLORS["red"]},
            {"col": "admin_expense_ttm_yiyuan", "label": "管理费用", "color": COLORS["gray"]},
            {"col": "rd_expense_ttm_yiyuan", "label": "研发费用", "color": COLORS["bright_yellow"]},
        ],
        bars=[{"col": "revenue_ttm_yiyuan", "label": "滚动营业总收入", "color": COLORS["blue"]}],
        left_ylabel="费用（亿元）",
        right_ylabel="营业总收入（亿元）",
        note=NOTE,
    )


if __name__ == "__main__":
    main()
