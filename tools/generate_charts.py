"""
YouTube Trend Charts Generator
================================
Шинжилгээний тайлангаас график/визуал үүсгэнэ.

Usage:
    python tools/generate_charts.py
    python tools/generate_charts.py --report_file .tmp/analysis_report.json
"""

import json
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
import numpy as np

ROOT_DIR = Path(__file__).parent.parent
TMP_DIR = ROOT_DIR / ".tmp"
CHARTS_DIR = TMP_DIR / "charts"

# Монгол хэлний фонт тохиргоо (fallback)
plt.rcParams["font.family"] = ["DejaVu Sans", "Arial", "sans-serif"]
sns.set_style("whitegrid")

COLORS = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", "#DDA0DD", "#98D8C8", "#F7DC6F"]


def load_report(report_file):
    """Analysis report уншиж авах."""
    with open(report_file, "r", encoding="utf-8") as f:
        return json.load(f)


def chart_engagement_by_category(report):
    """Ангилал тус бүрийн engagement bar chart."""
    data = report.get("category_performance", [])
    if not data:
        return None

    # Top 10 category
    data = sorted(data, key=lambda x: x["avg_views"], reverse=True)[:10]

    fig, ax1 = plt.subplots(figsize=(12, 6))

    categories = [d["category"] for d in data]
    avg_views = [d["avg_views"] for d in data]
    avg_engagement = [d["avg_engagement"] * 100 for d in data]

    x = np.arange(len(categories))
    width = 0.4

    bars1 = ax1.bar(x - width/2, avg_views, width, label="Дундаж үзэлт", color=COLORS[0], alpha=0.8)
    ax1.set_ylabel("Дундаж үзэлт", fontsize=12)
    ax1.tick_params(axis="y")

    ax2 = ax1.twinx()
    bars2 = ax2.bar(x + width/2, avg_engagement, width, label="Engagement %", color=COLORS[1], alpha=0.8)
    ax2.set_ylabel("Engagement Rate (%)", fontsize=12)

    ax1.set_xticks(x)
    ax1.set_xticklabels(categories, rotation=45, ha="right", fontsize=9)
    ax1.set_title("Ангилал тус бүрийн гүйцэтгэл", fontsize=14, fontweight="bold")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    plt.tight_layout()
    path = CHARTS_DIR / "engagement_by_category.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_duration_vs_views(report):
    """Duration ангилал vs views."""
    data = report.get("duration_analysis", [])
    if not data:
        return None

    fig, ax = plt.subplots(figsize=(10, 6))

    categories = [d["category"] for d in data]
    avg_views = [d["avg_views"] for d in data]
    counts = [d["count"] for d in data]

    bars = ax.bar(categories, avg_views, color=COLORS[:len(categories)], alpha=0.85, edgecolor="white", linewidth=1.5)

    for bar, count in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(avg_views)*0.02,
                f"n={count}", ha="center", va="bottom", fontsize=10)

    ax.set_title("Видео уртаар ангилсан дундаж үзэлт", fontsize=14, fontweight="bold")
    ax.set_ylabel("Дундаж үзэлт", fontsize=12)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    plt.tight_layout()
    path = CHARTS_DIR / "duration_vs_views.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_publish_time_heatmap(report):
    """Нийтлэх цаг/өдрийн heatmap."""
    timing = report.get("publish_timing", {})
    heatmap_data = timing.get("heatmap", {})
    if not heatmap_data:
        return None

    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    days_mn = ["Даваа", "Мягмар", "Лхагва", "Пүрэв", "Баасан", "Бямба", "Ням"]

    matrix = []
    for day in days_order:
        row = []
        for hour in range(24):
            val = heatmap_data.get(day, {}).get(str(hour), heatmap_data.get(day, {}).get(hour, 0))
            row.append(val)
        matrix.append(row)

    fig, ax = plt.subplots(figsize=(14, 5))
    im = ax.imshow(matrix, cmap="YlOrRd", aspect="auto")

    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h}:00" for h in range(24)], rotation=45, fontsize=8)
    ax.set_yticks(range(7))
    ax.set_yticklabels(days_mn, fontsize=10)

    ax.set_title("Нийтлэх цаг/өдрийн дундаж үзэлт (Heatmap)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Цаг (UTC)", fontsize=11)

    plt.colorbar(im, ax=ax, label="Дундаж үзэлт", shrink=0.8)

    plt.tight_layout()
    path = CHARTS_DIR / "publish_time_heatmap.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_title_length(report):
    """Title урт vs гүйцэтгэл."""
    title_data = report.get("title_analysis", {})
    bins = title_data.get("title_length_vs_views", [])
    if not bins:
        return None

    fig, ax = plt.subplots(figsize=(10, 6))

    ranges = [b["range"] for b in bins]
    avg_views = [b["avg_views"] for b in bins]
    counts = [b["count"] for b in bins]

    bars = ax.bar(ranges, avg_views, color=COLORS[2], alpha=0.85, edgecolor="white", linewidth=1.5)

    for bar, count in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(avg_views)*0.02,
                f"n={count}", ha="center", va="bottom", fontsize=10)

    ax.set_title("Гарчигийн урт vs дундаж үзэлт", fontsize=14, fontweight="bold")
    ax.set_xlabel("Гарчигийн урт (тэмдэгт)", fontsize=12)
    ax.set_ylabel("Дундаж үзэлт", fontsize=12)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    # Нэмэлт мэдээлэл
    info_text = (
        f"Асуултын тэмдэг: {title_data.get('question_mark_pct', 0)}%\n"
        f"Тоо агуулсан: {title_data.get('has_number_pct', 0)}%\n"
        f"Emoji: {title_data.get('has_emoji_pct', 0)}%"
    )
    ax.text(0.98, 0.95, info_text, transform=ax.transAxes, fontsize=9,
            verticalalignment="top", horizontalalignment="right",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))

    plt.tight_layout()
    path = CHARTS_DIR / "title_length_performance.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_shorts_vs_longform(report):
    """Shorts vs Long-form харьцуулалт."""
    data = report.get("shorts_vs_longform", [])
    if not data:
        return None

    fig, axes = plt.subplots(1, 3, figsize=(14, 5))

    types = [d["type"] for d in data]
    colors = [COLORS[0], COLORS[1]]

    # Views
    axes[0].bar(types, [d["avg_views"] for d in data], color=colors, alpha=0.85)
    axes[0].set_title("Дундаж үзэлт", fontsize=12, fontweight="bold")
    axes[0].yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    # Engagement
    axes[1].bar(types, [d["avg_engagement"] * 100 for d in data], color=colors, alpha=0.85)
    axes[1].set_title("Engagement Rate (%)", fontsize=12, fontweight="bold")

    # Likes
    axes[2].bar(types, [d["avg_likes"] for d in data], color=colors, alpha=0.85)
    axes[2].set_title("Дундаж Like", fontsize=12, fontweight="bold")
    axes[2].yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    # Тоо нэмэх
    for ax, metric in zip(axes, ["avg_views", "avg_engagement", "avg_likes"]):
        for i, d in enumerate(data):
            val = d[metric]
            if metric == "avg_engagement":
                label = f"{val*100:.2f}%"
            else:
                label = f"{val:,}"
            ax.text(i, ax.patches[i].get_height() * 0.5, label,
                    ha="center", va="center", fontsize=10, fontweight="bold", color="white")

    fig.suptitle("Shorts vs Урт видео харьцуулалт", fontsize=14, fontweight="bold")
    plt.tight_layout()
    path = CHARTS_DIR / "shorts_vs_longform.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_top_tags(report):
    """Шилдэг tag-уудын horizontal bar chart."""
    tags = report.get("top_tags", [])
    if not tags:
        return None

    tags = tags[:20]  # Top 20

    fig, ax = plt.subplots(figsize=(10, 8))

    tag_names = [t["tag"] for t in reversed(tags)]
    counts = [t["count"] for t in reversed(tags)]

    bars = ax.barh(tag_names, counts, color=COLORS[3], alpha=0.85, edgecolor="white")

    for bar, count in zip(bars, counts):
        ax.text(bar.get_width() + max(counts)*0.02, bar.get_y() + bar.get_height()/2,
                str(count), va="center", fontsize=9)

    ax.set_title("Хамгийн их давтагдсан Tag-ууд (Top 20)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Давтагдсан тоо", fontsize=12)

    plt.tight_layout()
    path = CHARTS_DIR / "top_tags.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_view_velocity(report):
    """Хамгийн хурдан өсөлттэй видеонууд."""
    data = report.get("top_videos_by_velocity", [])
    if not data:
        return None

    data = data[:15]  # Top 15

    fig, ax = plt.subplots(figsize=(12, 8))

    titles = [d["title"][:40] + "..." if len(d["title"]) > 40 else d["title"] for d in reversed(data)]
    velocities = [d["view_velocity"] for d in reversed(data)]

    bars = ax.barh(titles, velocities, color=COLORS[5], alpha=0.85, edgecolor="white")

    for bar, vel in zip(bars, velocities):
        ax.text(bar.get_width() + max(velocities)*0.02, bar.get_y() + bar.get_height()/2,
                f"{vel:,.0f}/цаг", va="center", fontsize=8)

    ax.set_title("Хамгийн хурдан өсөлттэй видеонууд (views/цаг)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Views per hour", fontsize=12)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    plt.tight_layout()
    path = CHARTS_DIR / "view_velocity_top20.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def chart_top_youtubers(report):
    """Шилдэг YouTuber-ууд (сувгаар бүлэглэсэн)."""
    data = report.get("top_videos_by_views", [])
    if not data:
        return None

    # Сувгаар бүлэглэж, дундаж views тооцох
    from collections import defaultdict
    channel_stats = defaultdict(lambda: {"views": [], "count": 0, "engagement": []})

    for v in data:
        ch = v["channelTitle"]
        channel_stats[ch]["views"].append(v["viewCount"])
        channel_stats[ch]["count"] += 1
        channel_stats[ch]["engagement"].append(v.get("engagement_rate", 0))

    # Нийт views-ээр эрэмбэлэх
    channels = []
    for ch, stats in channel_stats.items():
        channels.append({
            "channel": ch,
            "total_views": sum(stats["views"]),
            "video_count": stats["count"],
            "avg_engagement": sum(stats["engagement"]) / len(stats["engagement"]) if stats["engagement"] else 0,
        })
    channels.sort(key=lambda x: x["total_views"], reverse=True)
    channels = channels[:15]

    fig, ax = plt.subplots(figsize=(12, 8))

    names = [c["channel"][:30] + "..." if len(c["channel"]) > 30 else c["channel"] for c in reversed(channels)]
    views = [c["total_views"] for c in reversed(channels)]

    bars = ax.barh(names, views, color=COLORS[0], alpha=0.85, edgecolor="white")

    for bar, v, ch in zip(bars, views, reversed(channels)):
        label = f"{v:,.0f} ({ch['video_count']} видео)"
        ax.text(bar.get_width() + max(views) * 0.02, bar.get_y() + bar.get_height() / 2,
                label, va="center", fontsize=8)

    ax.set_title("Шилдэг YouTuber-ууд (нийт үзэлтээр)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Нийт үзэлт", fontsize=12)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    plt.tight_layout()
    path = CHARTS_DIR / "top_youtubers.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ {path.name}")
    return str(path)


def generate_all_charts(report_file, output_dir=None):
    """Бүх графикуудыг үүсгэх."""
    global CHARTS_DIR
    if output_dir:
        CHARTS_DIR = Path(output_dir)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    report = load_report(report_file)

    print("Графикууд үүсгэж байна...")

    chart_functions = [
        chart_engagement_by_category,
        chart_duration_vs_views,
        chart_publish_time_heatmap,
        chart_title_length,
        chart_shorts_vs_longform,
        chart_top_tags,
        chart_view_velocity,
        chart_top_youtubers,
    ]

    generated = []
    for func in chart_functions:
        try:
            result = func(report)
            if result:
                generated.append(result)
        except Exception as e:
            print(f"  ✗ {func.__name__}: {e}")

    print(f"\nНийт {len(generated)}/{len(chart_functions)} график амжилттай үүслээ.")
    return generated


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Trend Charts Generator")
    parser.add_argument("--report_file", default=str(TMP_DIR / "analysis_report.json"), help="Analysis report файл")
    parser.add_argument("--output_dir", default=None, help="График хадгалах хавтас")
    args = parser.parse_args()

    generate_all_charts(args.report_file, output_dir=args.output_dir)
