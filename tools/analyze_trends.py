"""
YouTube Trend Analysis Engine
==============================
Цуглуулсан дата-г шинжилж, analysis report үүсгэнэ.

Usage:
    python tools/analyze_trends.py
    python tools/analyze_trends.py --data_dir .tmp
"""

import os
import re
import json
import argparse
from datetime import datetime
from pathlib import Path
from collections import Counter

import pandas as pd

ROOT_DIR = Path(__file__).parent.parent
TMP_DIR = ROOT_DIR / ".tmp"


def parse_duration(iso_duration):
    """ISO 8601 duration-г секунд рүү хөрвүүлэх. PT1H2M3S -> 3723"""
    if not iso_duration:
        return 0
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def duration_category(seconds):
    """Видео уртыг ангилах."""
    if seconds < 60:
        return "Shorts (<1 мин)"
    elif seconds < 300:
        return "Богино (1-5 мин)"
    elif seconds < 1200:
        return "Дунд (5-20 мин)"
    else:
        return "Урт (20+ мин)"


def load_all_videos(data_dir, source_file=None):
    """Бүх JSON файлуудаас видео дата уншиж нэгтгэх.
    source_file өгвөл зөвхөн тэр файлаас уншина.
    """
    all_videos = []
    data_path = Path(data_dir)

    if source_file:
        # Тодорхой нэг файлаас уншиж авах
        sf = Path(source_file)
        if sf.exists():
            with open(sf, "r", encoding="utf-8") as f:
                data = json.load(f)
            all_videos = data.get("videos", [])
            print(f"  {sf.name}: {len(all_videos)} видео")

            seen = set()
            unique = []
            for v in all_videos:
                vid = v.get("videoId")
                if vid and vid not in seen:
                    seen.add(vid)
                    unique.append(v)
            print(f"  Нийт: {len(unique)} давтагдаагүй видео")
            return unique

    for json_file in data_path.glob("*.json"):
        if json_file.name.startswith("analysis_") or json_file.name.startswith("channels_") \
           or json_file.name.startswith("mongolian_") or json_file.name.startswith("international_"):
            continue
        if not json_file.name.startswith(("trending_", "search_")):
            continue

        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        videos = data.get("videos", [])
        all_videos.extend(videos)
        print(f"  {json_file.name}: {len(videos)} видео")

    # Давхцал арилгах (videoId-ээр)
    seen = set()
    unique = []
    for v in all_videos:
        vid = v.get("videoId")
        if vid and vid not in seen:
            seen.add(vid)
            unique.append(v)

    print(f"  Нийт: {len(unique)} давтагдаагүй видео")
    return unique


def load_channels(data_dir):
    """Channel дата уншиж dict болгох."""
    channels = {}
    data_path = Path(data_dir)

    for json_file in data_path.glob("channels_*.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        for ch in data.get("channels", []):
            channels[ch["channelId"]] = ch

    return channels


def analyze(data_dir, region=None, source_file=None):
    """Гол шинжилгээ хийх. source_file өгвөл тэр файлаас уншина."""
    print("Дата уншиж байна...")
    videos = load_all_videos(data_dir, source_file=source_file)
    channels = load_channels(data_dir)

    if region and not source_file:
        videos = [v for v in videos if v.get("regionCode", "").upper() == region.upper()]
        print(f"  Region filter: {region} → {len(videos)} видео")

    if not videos:
        print("АЛДАА: Видео дата олдсонгүй!")
        return None

    df = pd.DataFrame(videos)

    # Duration тооцоолох
    df["duration_seconds"] = df["duration"].apply(parse_duration)
    df["duration_category"] = df["duration_seconds"].apply(duration_category)

    # Engagement rate
    df["engagement_rate"] = (df["likeCount"] + df["commentCount"]) / df["viewCount"].replace(0, 1)

    # Нийтлэсэн огноо
    df["published_dt"] = pd.to_datetime(df["publishedAt"], errors="coerce", utc=True)
    now = pd.Timestamp.now(tz="UTC")
    df["hours_since_publish"] = (now - df["published_dt"]).dt.total_seconds() / 3600

    # View velocity
    df["view_velocity"] = df["viewCount"] / df["hours_since_publish"].replace(0, 1)

    # Title шинжилгээ
    df["title_length"] = df["title"].str.len()
    df["title_has_question"] = df["title"].str.contains(r"\?", regex=True).astype(int)
    df["title_has_number"] = df["title"].str.contains(r"\d", regex=True).astype(int)
    df["title_caps_ratio"] = df["title"].apply(
        lambda t: sum(1 for c in str(t) if c.isupper()) / max(len(str(t)), 1)
    )
    df["title_has_emoji"] = df["title"].apply(
        lambda t: 1 if re.search(r"[\U0001F600-\U0001F9FF\U0001FA00-\U0001FAFF\U00002600-\U000027BF]", str(t)) else 0
    )

    report = {}

    # --- 1. Ерөнхий статистик ---
    report["overview"] = {
        "total_videos": len(df),
        "total_channels": df["channelId"].nunique(),
        "avg_views": int(df["viewCount"].mean()),
        "median_views": int(df["viewCount"].median()),
        "avg_engagement_rate": round(df["engagement_rate"].mean(), 4),
        "avg_duration_seconds": int(df["duration_seconds"].mean()),
    }

    # --- 2. Category шинжилгээ ---
    # YouTube category ID -> нэр mapping
    category_names = {
        "1": "Film & Animation", "2": "Autos & Vehicles", "10": "Music",
        "15": "Pets & Animals", "17": "Sports", "18": "Short Movies",
        "19": "Travel & Events", "20": "Gaming", "21": "Videoblogging",
        "22": "People & Blogs", "23": "Comedy", "24": "Entertainment",
        "25": "News & Politics", "26": "Howto & Style", "27": "Education",
        "28": "Science & Technology", "29": "Nonprofits & Activism",
    }
    df["category_name"] = df["categoryId"].map(category_names).fillna("Other")

    cat_stats = df.groupby("category_name").agg(
        count=("videoId", "count"),
        avg_views=("viewCount", "mean"),
        avg_engagement=("engagement_rate", "mean"),
        avg_duration=("duration_seconds", "mean"),
    ).reset_index()
    cat_stats = cat_stats.sort_values("avg_views", ascending=False)

    report["category_performance"] = [
        {
            "category": row["category_name"],
            "count": int(row["count"]),
            "avg_views": int(row["avg_views"]),
            "avg_engagement": round(row["avg_engagement"], 4),
            "avg_duration_min": round(row["avg_duration"] / 60, 1),
        }
        for _, row in cat_stats.iterrows()
    ]

    # --- 3. Duration шинжилгээ ---
    dur_stats = df.groupby("duration_category").agg(
        count=("videoId", "count"),
        avg_views=("viewCount", "mean"),
        avg_engagement=("engagement_rate", "mean"),
        avg_view_velocity=("view_velocity", "mean"),
    ).reset_index()

    report["duration_analysis"] = [
        {
            "category": row["duration_category"],
            "count": int(row["count"]),
            "avg_views": int(row["avg_views"]),
            "avg_engagement": round(row["avg_engagement"], 4),
            "avg_view_velocity": int(row["avg_view_velocity"]),
        }
        for _, row in dur_stats.iterrows()
    ]

    # --- 4. Title шинжилгээ ---
    report["title_analysis"] = {
        "avg_title_length": round(df["title_length"].mean(), 1),
        "question_mark_pct": round(df["title_has_question"].mean() * 100, 1),
        "has_number_pct": round(df["title_has_number"].mean() * 100, 1),
        "avg_caps_ratio": round(df["title_caps_ratio"].mean(), 3),
        "has_emoji_pct": round(df["title_has_emoji"].mean() * 100, 1),
        "title_length_vs_views": _bin_analysis(df, "title_length", "viewCount", bins=[0, 30, 50, 70, 100, 200]),
    }

    # --- 5. Нийтлэх цагийн шинжилгээ ---
    if df["published_dt"].notna().any():
        df["publish_hour"] = df["published_dt"].dt.hour
        df["publish_day"] = df["published_dt"].dt.day_name()

        hour_stats = df.groupby("publish_hour").agg(
            count=("videoId", "count"),
            avg_views=("viewCount", "mean"),
        ).reset_index()

        day_stats = df.groupby("publish_day").agg(
            count=("videoId", "count"),
            avg_views=("viewCount", "mean"),
        ).reset_index()

        # Heatmap дата (day x hour)
        heatmap = df.groupby(["publish_day", "publish_hour"])["viewCount"].mean()
        heatmap_data = {}
        for (day, hour), avg in heatmap.items():
            if day not in heatmap_data:
                heatmap_data[day] = {}
            heatmap_data[day][int(hour)] = int(avg)

        report["publish_timing"] = {
            "by_hour": [{"hour": int(r["publish_hour"]), "count": int(r["count"]), "avg_views": int(r["avg_views"])} for _, r in hour_stats.iterrows()],
            "by_day": [{"day": r["publish_day"], "count": int(r["count"]), "avg_views": int(r["avg_views"])} for _, r in day_stats.iterrows()],
            "heatmap": heatmap_data,
        }

    # --- 6. Tag шинжилгээ ---
    all_tags = []
    for tags_list in df["tags"]:
        if isinstance(tags_list, list):
            all_tags.extend([t.lower() for t in tags_list])

    tag_counter = Counter(all_tags).most_common(30)
    report["top_tags"] = [{"tag": tag, "count": count} for tag, count in tag_counter]

    # --- 7. Шилдэг видеонууд ---
    top_by_views = df.nlargest(20, "viewCount")
    report["top_videos_by_views"] = [
        {
            "title": row["title"],
            "channelTitle": row["channelTitle"],
            "viewCount": int(row["viewCount"]),
            "engagement_rate": round(row["engagement_rate"], 4),
            "duration_category": row["duration_category"],
            "videoId": row["videoId"],
        }
        for _, row in top_by_views.iterrows()
    ]

    top_by_velocity = df.nlargest(20, "view_velocity")
    report["top_videos_by_velocity"] = [
        {
            "title": row["title"],
            "channelTitle": row["channelTitle"],
            "viewCount": int(row["viewCount"]),
            "view_velocity": int(row["view_velocity"]),
            "hours_since_publish": round(row["hours_since_publish"], 1),
            "videoId": row["videoId"],
        }
        for _, row in top_by_velocity.iterrows()
    ]

    # --- 8. Shorts vs Long-form ---
    df["is_shorts"] = df["duration_seconds"] < 60
    shorts_vs = df.groupby("is_shorts").agg(
        count=("videoId", "count"),
        avg_views=("viewCount", "mean"),
        avg_engagement=("engagement_rate", "mean"),
        avg_likes=("likeCount", "mean"),
    ).reset_index()

    report["shorts_vs_longform"] = [
        {
            "type": "Shorts" if row["is_shorts"] else "Урт видео",
            "count": int(row["count"]),
            "avg_views": int(row["avg_views"]),
            "avg_engagement": round(row["avg_engagement"], 4),
            "avg_likes": int(row["avg_likes"]),
        }
        for _, row in shorts_vs.iterrows()
    ]

    # --- 9. Channel шинжилгээ (хэрвээ дата байвал) ---
    if channels:
        channel_data = []
        for ch_id, ch in channels.items():
            ch_videos = df[df["channelId"] == ch_id]
            if len(ch_videos) > 0:
                channel_data.append({
                    "title": ch["title"],
                    "subscriberCount": ch["subscriberCount"],
                    "videoCount": ch["videoCount"],
                    "totalViewCount": ch["viewCount"],
                    "sampled_videos": len(ch_videos),
                    "avg_views_sampled": int(ch_videos["viewCount"].mean()),
                    "avg_engagement_sampled": round(ch_videos["engagement_rate"].mean(), 4),
                })

        channel_data.sort(key=lambda x: x["subscriberCount"], reverse=True)
        report["channel_analysis"] = channel_data[:30]

    report["generated_at"] = datetime.now().isoformat()

    return report


def _bin_analysis(df, col, metric, bins):
    """Тоон баганыг bin-д хуваагаад metric-ийн дундажийг тооцоолох."""
    df_copy = df.copy()
    labels = [f"{bins[i]}-{bins[i+1]}" for i in range(len(bins) - 1)]
    df_copy["_bin"] = pd.cut(df_copy[col], bins=bins, labels=labels, include_lowest=True)
    result = df_copy.groupby("_bin", observed=True).agg(
        count=(col, "count"),
        avg_metric=(metric, "mean"),
    ).reset_index()
    return [
        {"range": str(row["_bin"]), "count": int(row["count"]), "avg_views": int(row["avg_metric"])}
        for _, row in result.iterrows()
    ]


def save_report(report, suffix=""):
    """Report-г JSON файлд хадгалах."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    name = f"analysis_report_{suffix}.json" if suffix else "analysis_report.json"
    filename = TMP_DIR / name

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\nШинжилгээний тайлан хадгалагдлаа: {filename}")
    return str(filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Trend Analysis")
    parser.add_argument("--data_dir", default=str(TMP_DIR), help="Дата байгаа хавтас")
    parser.add_argument("--region", default=None, help="Region filter (US, MN гэх мэт)")
    parser.add_argument("--suffix", default="", help="Output файлын нэмэлт нэр")
    parser.add_argument("--source_file", default=None, help="Тодорхой нэг JSON файлаас уншиж шинжлэх")
    args = parser.parse_args()

    label = f" ({args.suffix or args.region or ''})" if (args.suffix or args.region) else ""
    print("=" * 50)
    print(f"YouTube Тренд Шинжилгээ{label}")
    print("=" * 50)

    report = analyze(args.data_dir, region=args.region, source_file=args.source_file)
    if report:
        suffix = args.suffix or (args.region or "")
        save_report(report, suffix=suffix)

        ov = report["overview"]
        print(f"\n--- Товч дүгнэлт ---")
        print(f"Нийт видео: {ov['total_videos']}")
        print(f"Нийт суваг: {ov['total_channels']}")
        print(f"Дундаж үзэлт: {ov['avg_views']:,}")
        print(f"Дундаж engagement rate: {ov['avg_engagement_rate']:.2%}")
