import textwrap

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

from src.company import chart_title


BACKGROUND = "#2B2B2B"
GRID = "#666666"
TEXT = "white"
NOTE = "#D0D0D0"
BLUE = "#2E86DE"
YELLOW = "#F2C94C"
RED = "#EB5757"
GREEN = "#27AE60"
ORANGE = "#F2994A"
PURPLE = "#9B51E0"
GRAY = "#BDBDBD"


def setup_chinese_font():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def style_axes(fig, axes):
    fig.patch.set_facecolor(BACKGROUND)
    if not isinstance(axes, (list, tuple)):
        axes = [axes]
    for ax in axes:
        ax.set_facecolor(BACKGROUND)
        ax.tick_params(axis="x", colors=TEXT)
        ax.tick_params(axis="y", colors=TEXT)
        ax.grid(True, axis="y", linestyle="--", linewidth=0.8, color=GRID, alpha=0.45)
        for spine in ax.spines.values():
            spine.set_color("#999999")


def finish_chart(fig, ax, company, chart_info, note, output_path, bottom=0.15):
    ax.set_title(chart_title(company, chart_info), fontsize=17, fontweight="bold", color=TEXT, pad=18)
    legend = ax.get_legend()
    if legend:
        legend.get_frame().set_facecolor("#3A3A3A")
        legend.get_frame().set_edgecolor("#999999")
        for text in legend.get_texts():
            text.set_color(TEXT)
    wrapped = textwrap.fill(f"说明：{note}", width=108)
    fig.text(0.02, 0.02, wrapped, color=NOTE, fontsize=10, va="bottom")
    fig.tight_layout(rect=[0, bottom, 1, 0.98])
    fig.savefig(output_path, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)


def format_date_axis(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def line_chart(company, chart_info, df, series, ylabel, note, output_path, pct=False):
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(14, 7.6))
    style_axes(fig, ax)
    colors = [BLUE, YELLOW, GREEN, RED, PURPLE, ORANGE, GRAY]
    for idx, item in enumerate(series):
        ax.plot(
            df["report_date"],
            df[item["col"]],
            label=item["label"],
            color=colors[idx % len(colors)],
            linewidth=2.6,
            marker="o",
            markersize=4,
        )
    ax.set_ylabel(ylabel, fontsize=12, color=TEXT)
    format_date_axis(ax)
    if pct:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    ax.legend(loc="upper left", fontsize=10)
    finish_chart(fig, ax, company, chart_info, note, output_path)


def grouped_bar_chart(company, chart_info, df, series, ylabel, note, output_path):
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(14, 7.6))
    style_axes(fig, ax)
    x = np.arange(len(df))
    width = min(0.22, 0.72 / len(series))
    colors = [BLUE, RED, GREEN, YELLOW, ORANGE, PURPLE]
    for idx, item in enumerate(series):
        offset = (idx - (len(series) - 1) / 2) * width
        ax.bar(x + offset, df[item["col"]], width=width, color=colors[idx], alpha=0.88, label=item["label"])
    ax.set_xticks(x)
    ax.set_xticklabels(df["report_date"].dt.strftime("%Y"), rotation=0, color=TEXT)
    ax.set_ylabel(ylabel, fontsize=12, color=TEXT)
    ax.legend(loc="upper left", fontsize=10)
    finish_chart(fig, ax, company, chart_info, note, output_path)


def bar_line_chart(company, chart_info, df, bars, lines, ylabel_left, ylabel_right, note, output_path, pct_right=False):
    setup_chinese_font()
    fig, ax1 = plt.subplots(figsize=(14, 7.6))
    ax2 = ax1.twinx()
    style_axes(fig, [ax1, ax2])

    x = mdates.date2num(df["report_date"])
    width = 42
    bar_colors = [BLUE, ORANGE, GREEN]
    for idx, item in enumerate(bars):
        offset = (idx - (len(bars) - 1) / 2) * width
        ax1.bar(x + offset, df[item["col"]], width=width, color=bar_colors[idx], alpha=0.82, label=item["label"])

    line_colors = [YELLOW, RED, PURPLE]
    for idx, item in enumerate(lines):
        ax2.plot(df["report_date"], df[item["col"]], color=line_colors[idx], linewidth=2.7, marker="o", markersize=4, label=item["label"])

    ax1.set_ylabel(ylabel_left, fontsize=12, color=TEXT)
    ax2.set_ylabel(ylabel_right, fontsize=12, color=TEXT)
    if pct_right:
        ax2.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    ax1.xaxis_date()
    format_date_axis(ax1)

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", fontsize=10)
    finish_chart(fig, ax1, company, chart_info, note, output_path)


def valuation_chart(company, chart_info, df, value_col, ylabel, ratio_name, note, output_path):
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(14, 7.6))
    style_axes(fig, ax)
    plot_df = df.dropna(subset=[value_col]).sort_values("report_date")
    mean = plot_df[value_col].mean()
    std = plot_df[value_col].std()
    ax.plot(plot_df["report_date"], plot_df[value_col], color=TEXT, linewidth=2.5, label=ratio_name)
    ax.axhline(mean, color=YELLOW, linestyle="--", linewidth=2, label=f"均值：{mean:.2f}")
    if not np.isnan(std):
        ax.axhline(mean + std, color=RED, linestyle="--", linewidth=1.8, label=f"均值+1σ：{mean + std:.2f}")
        ax.axhline(mean - std, color=GREEN, linestyle="--", linewidth=1.8, label=f"均值-1σ：{mean - std:.2f}")
    ax.set_ylabel(ylabel, fontsize=12, color=TEXT)
    format_date_axis(ax)
    ax.legend(loc="upper left", fontsize=10)
    finish_chart(fig, ax, company, chart_info, note, output_path)
