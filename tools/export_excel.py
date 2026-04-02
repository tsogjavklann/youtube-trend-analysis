"""
Excel Export Tool
==================
Цуглуулсан дата болон шинжилгээний үр дүнг Excel файлд хадгалах.

Usage:
    python tools/export_excel.py
    python tools/export_excel.py --output .tmp/youtube_data.xlsx
"""

import json
import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).parent.parent
TMP_DIR = ROOT_DIR / ".tmp"


def _load_json_videos(filepath):
    """Нэг JSON файлаас видео унших."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("videos", [])


def load_videos(data_dir, region=None):
    """Видео дата унших."""
    data_path = Path(data_dir)
    all_videos = []

    for json_file in data_path.glob("*.json"):
        if not json_file.name.startswith(("trending_", "search_")):
            continue
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        all_videos.extend(data.get("videos", []))

    # Давхцал арилгах
    seen = set()
    unique = []
    for v in all_videos:
        vid = v.get("videoId")
        if vid and vid not in seen:
            seen.add(vid)
            if region and v.get("regionCode", "").upper() != region.upper():
                continue
            unique.append(v)

    return unique


def load_channels(data_dir):
    """Channel дата унших."""
    data_path = Path(data_dir)
    all_channels = []

    for json_file in data_path.glob("channels_*.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        all_channels.extend(data.get("channels", []))

    return all_channels


def load_report(report_file):
    """Analysis report унших."""
    if Path(report_file).exists():
        with open(report_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def export_to_excel(output_file=None, data_dir=None):
    """Бүх дата-г Excel файлд хадгалах."""
    if data_dir is None:
        data_dir = TMP_DIR
    if output_file is None:
        output_file = TMP_DIR / f"youtube_data_{datetime.now().strftime('%Y%m%d')}.xlsx"

    data_path = Path(data_dir)

    with pd.ExcelWriter(str(output_file), engine="openpyxl") as writer:

        # === Sheet 1: Монгол контент (шүүсэн) ===
        mn_filtered = data_path / "mongolian_videos_20260403.json"
        if mn_filtered.exists():
            mn_vids = _load_json_videos(mn_filtered)
            if mn_vids:
                df_mn = _prepare_video_df(mn_vids)
                df_mn.to_excel(writer, sheet_name="Mongol Content", index=False)
                print(f"  Mongol Content: {len(df_mn)} видео")

        # === Sheet 2: Гадаад контент (шүүсэн) ===
        intl_filtered = data_path / "international_videos_20260403.json"
        if intl_filtered.exists():
            intl_vids = _load_json_videos(intl_filtered)
            if intl_vids:
                df_intl = _prepare_video_df(intl_vids)
                df_intl.to_excel(writer, sheet_name="International Content", index=False)
                print(f"  International Content: {len(df_intl)} видео")

        # === Sheet 3: All Videos ===
        all_videos = load_videos(data_dir)
        if all_videos:
            df_all = _prepare_video_df(all_videos)
            df_all.to_excel(writer, sheet_name="All Videos", index=False)
            print(f"  All Videos: {len(df_all)} видео")

        # === Sheet 4: Channels ===
        channels = load_channels(data_dir)
        if channels:
            df_ch = pd.DataFrame(channels)
            cols = ["title", "customUrl", "subscriberCount", "videoCount", "viewCount",
                    "country", "publishedAt", "channelId"]
            cols = [c for c in cols if c in df_ch.columns]
            df_ch = df_ch[cols]
            df_ch.columns = ["Суваг", "URL", "Бүртгэлтэй", "Видео тоо", "Нийт үзэлт",
                             "Улс", "Үүсгэсэн огноо", "Channel ID"][:len(cols)]
            df_ch = df_ch.sort_values("Бүртгэлтэй", ascending=False)
            df_ch.to_excel(writer, sheet_name="Channels", index=False)
            print(f"  Channels: {len(df_ch)} суваг")

        # === Sheet 5: US Analysis Summary ===
        us_report = load_report(data_path / "analysis_report_US.json")
        if us_report:
            _write_analysis_sheet(writer, us_report, "US Analysis")

        # === Sheet 6: MN Analysis Summary ===
        mn_report = load_report(data_path / "analysis_report_MN.json")
        if mn_report:
            _write_analysis_sheet(writer, mn_report, "MN Analysis")

        # === Sheet 7: Category Comparison ===
        if us_report and mn_report:
            _write_comparison_sheet(writer, us_report, mn_report)

    print(f"\nExcel хадгалагдлаа: {output_file}")
    return str(output_file)


def _prepare_video_df(videos):
    """Видео дата-г цэвэрлэж DataFrame болгох."""
    import re

    df = pd.DataFrame(videos)

    # Duration секунд руу
    def parse_dur(iso):
        if not iso:
            return 0
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(iso))
        if not m:
            return 0
        return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)

    df["duration_sec"] = df["duration"].apply(parse_dur)
    df["duration_min"] = (df["duration_sec"] / 60).round(1)

    # Engagement rate
    df["engagement_rate"] = ((df["likeCount"] + df["commentCount"]) / df["viewCount"].replace(0, 1) * 100).round(2)

    # Tags тоо
    df["tag_count"] = df["tags"].apply(lambda t: len(t) if isinstance(t, list) else 0)

    # YouTube link
    df["link"] = "https://youtube.com/watch?v=" + df["videoId"]

    # Шаардлагатай баганууд сонгох
    result = df[["title", "channelTitle", "viewCount", "likeCount", "commentCount",
                  "engagement_rate", "duration_min", "publishedAt", "categoryId",
                  "tag_count", "regionCode", "link"]].copy()

    result.columns = ["Гарчиг", "Суваг", "Үзэлт", "Like", "Comment",
                       "Engagement %", "Урт (мин)", "Нийтэлсэн", "Ангилал ID",
                       "Tag тоо", "Region", "Линк"]

    result = result.sort_values("Үзэлт", ascending=False)
    return result


def _write_analysis_sheet(writer, report, sheet_name):
    """Analysis report-г Excel sheet болгож бичих."""
    rows = []

    # Overview
    ov = report.get("overview", {})
    rows.append({"Үзүүлэлт": "Нийт видео", "Утга": ov.get("total_videos", 0)})
    rows.append({"Үзүүлэлт": "Нийт суваг", "Утга": ov.get("total_channels", 0)})
    rows.append({"Үзүүлэлт": "Дундаж үзэлт", "Утга": ov.get("avg_views", 0)})
    rows.append({"Үзүүлэлт": "Медиан үзэлт", "Утга": ov.get("median_views", 0)})
    rows.append({"Үзүүлэлт": "Дундаж engagement rate", "Утга": f"{ov.get('avg_engagement_rate', 0):.2%}"})
    rows.append({"Үзүүлэлт": "Дундаж видео урт (сек)", "Утга": ov.get("avg_duration_seconds", 0)})
    rows.append({"Үзүүлэлт": "", "Утга": ""})

    # Category performance
    rows.append({"Үзүүлэлт": "--- Ангилалын гүйцэтгэл ---", "Утга": ""})
    for cat in report.get("category_performance", []):
        rows.append({
            "Үзүүлэлт": f"  {cat['category']}",
            "Утга": f"views: {cat['avg_views']:,} | engagement: {cat['avg_engagement']:.2%} | тоо: {cat['count']}"
        })

    rows.append({"Үзүүлэлт": "", "Утга": ""})

    # Duration analysis
    rows.append({"Үзүүлэлт": "--- Видео уртын шинжилгээ ---", "Утга": ""})
    for d in report.get("duration_analysis", []):
        rows.append({
            "Үзүүлэлт": f"  {d['category']}",
            "Утга": f"views: {d['avg_views']:,} | engagement: {d['avg_engagement']:.2%} | тоо: {d['count']}"
        })

    rows.append({"Үзүүлэлт": "", "Утга": ""})

    # Shorts vs longform
    rows.append({"Үзүүлэлт": "--- Shorts vs Урт видео ---", "Утга": ""})
    for s in report.get("shorts_vs_longform", []):
        rows.append({
            "Үзүүлэлт": f"  {s['type']}",
            "Утга": f"views: {s['avg_views']:,} | engagement: {s['avg_engagement']:.2%} | тоо: {s['count']}"
        })

    df = pd.DataFrame(rows)
    df.to_excel(writer, sheet_name=sheet_name, index=False)
    print(f"  {sheet_name}: summary бичигдлээ")


def _write_comparison_sheet(writer, us_report, mn_report):
    """US vs MN харьцуулсан sheet."""
    rows = []

    us_ov = us_report.get("overview", {})
    mn_ov = mn_report.get("overview", {})

    comparisons = [
        ("Нийт видео", "total_videos", False),
        ("Дундаж үзэлт", "avg_views", False),
        ("Медиан үзэлт", "median_views", False),
        ("Дундаж engagement rate", "avg_engagement_rate", True),
        ("Дундаж видео урт (сек)", "avg_duration_seconds", False),
    ]

    for label, key, is_pct in comparisons:
        us_val = us_ov.get(key, 0)
        mn_val = mn_ov.get(key, 0)
        if is_pct:
            rows.append({
                "Үзүүлэлт": label,
                "US": f"{us_val:.2%}",
                "MN": f"{mn_val:.2%}",
            })
        else:
            rows.append({
                "Үзүүлэлт": label,
                "US": us_val,
                "MN": mn_val,
            })

    # Category харьцуулалт
    rows.append({"Үзүүлэлт": "", "US": "", "MN": ""})
    rows.append({"Үзүүлэлт": "--- Шилдэг ангилалууд ---", "US": "", "MN": ""})

    us_cats = {c["category"]: c for c in us_report.get("category_performance", [])}
    mn_cats = {c["category"]: c for c in mn_report.get("category_performance", [])}
    all_cats = set(list(us_cats.keys()) + list(mn_cats.keys()))

    for cat in sorted(all_cats):
        us_c = us_cats.get(cat, {})
        mn_c = mn_cats.get(cat, {})
        rows.append({
            "Үзүүлэлт": cat,
            "US": f"{us_c.get('avg_views', 0):,} views ({us_c.get('count', 0)} видео)" if us_c else "-",
            "MN": f"{mn_c.get('avg_views', 0):,} views ({mn_c.get('count', 0)} видео)" if mn_c else "-",
        })

    df = pd.DataFrame(rows)
    df.to_excel(writer, sheet_name="US vs MN", index=False)
    print(f"  US vs MN: харьцуулалт бичигдлээ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Excel Export Tool")
    parser.add_argument("--output", default=None, help="Excel файлын нэр")
    parser.add_argument("--data_dir", default=str(TMP_DIR), help="Дата байгаа хавтас")
    args = parser.parse_args()

    print("Excel export эхэлж байна...")
    export_to_excel(output_file=args.output, data_dir=args.data_dir)
