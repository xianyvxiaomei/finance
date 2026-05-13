import textwrap
import math

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter
import numpy as np

from src.utils import chart_title, ensure_dir, figure_path


COLORS = {
    "blue": "#1f77b4",
    "yellow": "#f2c94c",
    "bright_yellow": "#ffd84d",
    "orange": "#f2994a",
    "red": "#eb5757",
    "gray": "#bdbdbd",
    "white": "#ffffff",
    "green": "#27ae60",
}
BACKGROUND = "#34383c"
AXIS_BG = "#3d4146"
GRID = "#70757c"
NOTE = "#d6d8da"
FIGSIZE = (9, 12)
FOOTER_WRAP_WIDTH = 46
WATERMARK = "小红书id: Justin / © 2026"
TICK_LABEL_SIZE = 14
AXIS_LABEL_SIZE = 15
LEGEND_FONT_SIZE = 14
FOOTER_FONT_SIZE = 12
BAR_LABEL_SIZE = 12
MAX_DATE_TICKS = 6
PLOT_LEFT = 0.15
PLOT_RIGHT = 0.85
PLOT_TOP = 0.88
PLOT_BOTTOM_GAP = 0.06
FOOTER_Y = 0.025
FOOTER_LINE_HEIGHT = 0.027
FOOTER_TOP_GAP = 0.035

CHART_INSIGHTS = {
    "市值与滚动营业总收入趋势图": "这张图用于观察收入增长是否被资本市场同步定价：收入持续上行而市值滞后，可能意味着估值收缩或预期偏弱；市值明显领先收入，则通常反映市场提前交易成长预期。",
    "营业总收入和主业收现趋势图": "这张图用于判断收入质量。主业收现长期贴近或高于收入，说明销售回款较扎实；若收入增长明显快于收现，需要进一步关注赊销、应收账款和现金流压力。",
    "净利润和经营现金流净额趋势图": "这张图用于比较利润与经营现金流的匹配程度。净利润和经营现金流同向增长，说明盈利质量更可靠；若净利润增长但经营现金流走弱，可能提示利润含金量下降或营运资金占用增加。",
    "成本和毛利率分析": "这张图用于观察规模扩张下的盈利弹性。收入增长、成本可控且毛利率稳定或提升，说明产品竞争力或成本控制较强；毛利率下滑则可能反映价格竞争、原材料压力或产品结构变化。",
    "销售费用、管理费用和研发费用分析": "这张图用于观察费用投入与收入规模的关系。费用随收入增长但增速可控，通常说明经营杠杆较好；研发费用持续投入则可反映公司对长期产品和技术竞争力的重视。",
    "最新季度资产负债表结构图": "这张图用于快速查看最新一期资产、负债和权益的结构。资产端可以看资金、存货、应收等占用情况；负债端可以看短债、应付款和其他负债压力，帮助判断财务结构是否稳健。",
    "滚动营业总收入和应付账款对比图": "这张图用于观察公司对供应链资金的占用能力。收入扩张同时应付款上升，可能说明公司议价能力较强；若应付款增长过快，也需要关注供应链压力和付款周期变化。",
    "近五年综合增长率": "这张图用于横向比较市值、收入、净利润和净资产的中期增长质量。净利润和收入同步增长更健康；市值增长显著高于基本面增长，可能更多来自估值提升。",
    "十年市销率估值分析": "这张图用于观察公司市销率所处的历史区间。市销率上升通常代表市场愿意为收入成长支付更高价格；市销率回落则可能反映成长预期下修或估值消化。",
    "十年市盈率估值分析": "这张图用于观察公司市盈率所处的历史区间。市盈率偏高通常意味着市场对未来盈利增长要求更高；市盈率偏低则可能反映盈利预期走弱、周期压力或估值修复机会。",
    "自由现金流分析图": "这张图用于判断公司扩张之后能否留下可自由支配的现金。自由现金流持续为正，说明经营现金流能够覆盖资本开支；长期为负则需要关注投资强度、融资需求和扩张效率。",
    "分红和分红比例分析图": "这张图用于观察公司现金回报股东的稳定性。分红金额和分红比例稳定提升，说明盈利兑现和股东回报意愿较强；分红波动较大则需要结合利润周期和现金流情况判断。",
    "货币资金与有息负债对比分析图": "这张图用于衡量短期财务安全边际。货币资金相对有息负债越充足，偿债弹性越好；若有息负债快速上升且现金覆盖不足，需要关注杠杆和再融资压力。",
}


def setup_style():
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = BACKGROUND
    plt.rcParams["axes.facecolor"] = AXIS_BG
    plt.rcParams["axes.labelsize"] = AXIS_LABEL_SIZE


def style_axes(ax):
    ax.set_facecolor(AXIS_BG)
    ax.tick_params(axis="both", colors=COLORS["white"], labelsize=TICK_LABEL_SIZE)
    ax.grid(True, axis="y", linestyle="--", linewidth=0.8, color=GRID, alpha=0.45)
    for spine in ax.spines.values():
        spine.set_color("#9aa0a6")
    ax.yaxis.label.set_color(COLORS["white"])
    ax.xaxis.label.set_color(COLORS["white"])


def format_date_axis(ax):
    left, right = ax.get_xlim()
    start = mdates.num2date(left)
    end = mdates.num2date(right)
    span_years = max(1, end.year - start.year + 1)
    interval = max(1, math.ceil(span_years / MAX_DATE_TICKS))
    ax.xaxis.set_major_locator(mdates.YearLocator(base=interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def sparse_date_tick_labels(dates, max_ticks=MAX_DATE_TICKS):
    count = len(dates)
    if count <= max_ticks:
        positions = np.arange(count)
    else:
        step = math.ceil(count / max_ticks)
        positions = list(range(0, count, step))
        if positions[-1] != count - 1:
            positions.append(count - 1)
    labels = dates.iloc[positions].dt.strftime("%Y-%m")
    return positions, labels


def _footer_text(chart_name, note):
    parts = [f"说明：{note}"]
    insight = CHART_INSIGHTS.get(chart_name)
    if insight:
        parts.append(f"图表解读：{insight}")
    return "\n".join(textwrap.fill(part, width=FOOTER_WRAP_WIDTH) for part in parts)


def _footer_bottom(wrapped):
    line_count = wrapped.count("\n") + 1
    return min(0.42, FOOTER_Y + line_count * FOOTER_LINE_HEIGHT + FOOTER_TOP_GAP)


def finish_figure(fig, ax, company, chart_name, note, output_path=None, bottom=0.18):
    output_path = output_path or figure_path(company, chart_name)
    ensure_dir(output_path.parent)
    ax.set_title(chart_title(company, chart_name), fontsize=18, color=COLORS["white"], fontweight="bold", pad=18)
    legend = ax.get_legend()
    if legend is None:
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            legend = ax.legend(handles, labels, loc="upper left", frameon=True, fontsize=LEGEND_FONT_SIZE)
    if legend is not None:
        legend.get_frame().set_facecolor("#474c52")
        legend.get_frame().set_edgecolor("#9aa0a6")
        for text in legend.get_texts():
            text.set_color(COLORS["white"])
    fig.text(
        0.5,
        0.5,
        WATERMARK,
        color=COLORS["white"],
        fontsize=24,
        fontweight="bold",
        alpha=0.18,
        ha="center",
        va="center",
        rotation=0,
        zorder=100,
    )
    wrapped = _footer_text(chart_name, note)
    bottom = max(bottom, _footer_bottom(wrapped))
    fig.text(0.02, 0.025, wrapped, color=NOTE, fontsize=FOOTER_FONT_SIZE, va="bottom", linespacing=1.35)
    fig.subplots_adjust(
        left=PLOT_LEFT,
        right=PLOT_RIGHT,
        top=PLOT_TOP,
        bottom=bottom + PLOT_BOTTOM_GAP,
    )
    fig.savefig(output_path, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)
    return output_path


def line_chart(company, chart_name, df, series, ylabel, note, output_path=None):
    setup_style()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    style_axes(ax)
    for item in series:
        ax.plot(
            df["report_date"],
            df[item["col"]],
            label=item["label"],
            color=item["color"],
            linewidth=2.6,
            marker="o",
            markersize=3.8,
        )
    ax.set_ylabel(ylabel)
    format_date_axis(ax)
    return finish_figure(fig, ax, company, chart_name, note, output_path)


def grouped_bar_chart(company, chart_name, df, series, ylabel, note, output_path=None):
    setup_style()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    style_axes(ax)
    x = np.arange(len(df))
    width = min(0.28, 0.72 / len(series))
    for idx, item in enumerate(series):
        offset = (idx - (len(series) - 1) / 2) * width
        ax.bar(x + offset, df[item["col"]], width=width, color=item["color"], alpha=0.86, label=item["label"])
    tick_positions, tick_labels = sparse_date_tick_labels(df["report_date"])
    ax.set_xticks(tick_positions)
    ax.set_xticklabels(
        tick_labels,
        rotation=35,
        ha="right",
        color=COLORS["white"],
        fontsize=TICK_LABEL_SIZE,
    )
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", fontsize=LEGEND_FONT_SIZE)
    return finish_figure(fig, ax, company, chart_name, note, output_path)


def bar_line_chart(
    company,
    chart_name,
    df,
    bars,
    lines,
    left_ylabel,
    right_ylabel,
    note,
    output_path=None,
    pct_right=False,
    right_ymin=None,
):
    setup_style()
    fig, ax1 = plt.subplots(figsize=FIGSIZE)
    ax2 = ax1.twinx()
    style_axes(ax1)
    style_axes(ax2)
    ax2.grid(False)

    x = mdates.date2num(df["report_date"])
    width = 42 if len(df) > 10 else 24
    for idx, item in enumerate(bars):
        offset = (idx - (len(bars) - 1) / 2) * width
        ax1.bar(x + offset, df[item["col"]], width=width, color=item["color"], alpha=0.86, label=item["label"])
    for item in lines:
        ax2.plot(df["report_date"], df[item["col"]], color=item["color"], linewidth=2.6, marker="o", markersize=3.8, label=item["label"])

    ax1.set_ylabel(left_ylabel)
    ax2.set_ylabel(right_ylabel)
    if pct_right:
        ax2.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.1f}%"))
    if right_ymin is not None:
        top = ax2.get_ylim()[1]
        ax2.set_ylim(bottom=right_ymin, top=top if top > right_ymin else right_ymin + 1)
    ax1.xaxis_date()
    format_date_axis(ax1)

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", fontsize=LEGEND_FONT_SIZE)
    return finish_figure(fig, ax1, company, chart_name, note, output_path)


def bar_line_mixed_date_chart(company, chart_name, bar_df, line_df, bar, line, left_ylabel, right_ylabel, note, output_path=None):
    setup_style()
    fig, ax1 = plt.subplots(figsize=FIGSIZE)
    ax2 = ax1.twinx()
    style_axes(ax1)
    style_axes(ax2)
    ax2.grid(False)

    ax1.bar(
        bar_df["report_date"],
        bar_df[bar["col"]],
        width=62,
        color=bar["color"],
        alpha=0.86,
        label=bar["label"],
    )
    ax2.plot(
        line_df["report_date"],
        line_df[line["col"]],
        color=line["color"],
        linewidth=2.4,
        label=line["label"],
    )

    ax1.set_ylabel(left_ylabel)
    ax2.set_ylabel(right_ylabel)
    format_date_axis(ax1)
    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", fontsize=LEGEND_FONT_SIZE)
    return finish_figure(fig, ax1, company, chart_name, note, output_path)


def line_bar_chart(company, chart_name, df, lines, bars, left_ylabel, right_ylabel, note, output_path=None):
    setup_style()
    fig, ax1 = plt.subplots(figsize=FIGSIZE)
    ax2 = ax1.twinx()
    style_axes(ax1)
    style_axes(ax2)
    ax2.grid(False)
    ax1.set_zorder(2)
    ax2.set_zorder(1)
    ax1.patch.set_visible(False)

    for item in lines:
        ax1.plot(
            df["report_date"],
            df[item["col"]],
            color=item["color"],
            linewidth=2.6,
            marker="o",
            markersize=3.8,
            label=item["label"],
            zorder=5,
        )
    x = mdates.date2num(df["report_date"])
    width = 42 if len(df) > 10 else 24
    for idx, item in enumerate(bars):
        offset = (idx - (len(bars) - 1) / 2) * width
        ax2.bar(x + offset, df[item["col"]], width=width, color=item["color"], alpha=0.5, label=item["label"], zorder=1)

    ax1.set_ylabel(left_ylabel)
    ax2.set_ylabel(right_ylabel)
    ax1.xaxis_date()
    format_date_axis(ax1)

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", fontsize=LEGEND_FONT_SIZE)
    return finish_figure(fig, ax1, company, chart_name, note, output_path)


def valuation_chart(company, chart_name, df, value_col, ylabel, note, output_path=None):
    setup_style()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    style_axes(ax)
    plot_df = df.dropna(subset=[value_col]).sort_values("report_date")
    mean = plot_df[value_col].mean()
    std = plot_df[value_col].std()
    ax.plot(plot_df["report_date"], plot_df[value_col], color=COLORS["white"], linewidth=2.5, label=ylabel)
    ax.axhline(mean, color=COLORS["yellow"], linestyle="--", linewidth=2, label=f"均值：{mean:.2f}")
    if pd_notna(std):
        ax.axhline(mean - std, color=COLORS["green"], linestyle="--", linewidth=1.9, label=f"均值-1σ：{mean - std:.2f}")
        ax.axhline(mean + std, color=COLORS["red"], linestyle="--", linewidth=1.9, label=f"均值+1σ：{mean + std:.2f}")
    ax.set_ylabel(ylabel)
    format_date_axis(ax)
    return finish_figure(fig, ax, company, chart_name, note, output_path)


def growth_bar_chart(company, chart_name, labels, values, colors, note, output_path=None):
    setup_style()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    style_axes(ax)
    x = np.arange(len(labels))
    bars = ax.bar(x, values, color=colors, alpha=0.9, width=0.55)
    ax.bar_label(bars, labels=[f"{value:.1%}" for value in values], padding=4, color=COLORS["white"], fontsize=BAR_LABEL_SIZE)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, color=COLORS["white"], fontsize=TICK_LABEL_SIZE)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_ylabel("近五年复合增长率")
    return finish_figure(fig, ax, company, chart_name, note, output_path)


def snapshot_bar_chart(company, chart_name, labels, values, colors, note, output_path=None, separator_index=None):
    setup_style()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    style_axes(ax)
    x = np.arange(len(labels))
    bars = ax.bar(x, values, color=colors, alpha=0.9, width=0.62)
    ax.bar_label(bars, labels=[f"{value:.1f}" for value in values], padding=4, color=COLORS["white"], fontsize=BAR_LABEL_SIZE)
    if separator_index is not None and 0 < separator_index < len(labels):
        ax.axvline(separator_index - 0.5, color=COLORS["white"], linestyle="--", linewidth=1.3, alpha=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=35, ha="right", color=COLORS["white"], fontsize=TICK_LABEL_SIZE)
    ax.set_ylabel("金额（亿元）")
    return finish_figure(fig, ax, company, chart_name, note, output_path, bottom=0.23)


def pd_notna(value):
    try:
        return not np.isnan(value)
    except TypeError:
        return value is not None
