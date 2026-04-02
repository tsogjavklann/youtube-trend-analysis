"""
Mongolian Content Filter
=========================
Видео дата-аас зөвхөн Монгол контентыг ялгаж, тусад нь хадгалах.
Кирилл үсэг агуулсан гарчиг/сувгийн нэрээр шүүнэ.

Usage:
    python tools/filter_mongolian.py
"""

import re
import json
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
TMP_DIR = ROOT_DIR / ".tmp"


def has_cyrillic(text):
    """Кирилл үсэг агуулж байгаа эсэх."""
    return bool(re.search(r'[\u0400-\u04FF]', str(text)))


def is_mongolian_content(video):
    """Монгол контент мөн эсэхийг тодорхойлох."""
    title = video.get("title", "")
    channel = video.get("channelTitle", "")
    description = video.get("description", "")
    tags = video.get("tags", [])

    # Гарчиг эсвэл сувгийн нэр Кирилл үсэгтэй бол Монгол контент
    if has_cyrillic(title) or has_cyrillic(channel):
        return True

    # Tag-ууд дотор монгол холбоотой үгс
    mn_keywords = ["mongol", "mongolia", "монгол", "улаанбаатар", "ulaanbaatar", "монгол"]
    tags_lower = [t.lower() for t in tags if isinstance(t, str)]
    for kw in mn_keywords:
        if any(kw in tag for tag in tags_lower):
            return True

    return False


def filter_and_save(days=7):
    """Бүх дата-аас Монгол контент ялгаж хадгалах. days хоногоор шүүнэ."""
    all_videos = []

    for json_file in TMP_DIR.glob("*.json"):
        if json_file.name.startswith("analysis_") or json_file.name.startswith("channels_"):
            continue
        if json_file.name.startswith(("mongolian_", "international_")):
            continue
        if not json_file.name.startswith(("trending_", "search_")):
            continue

        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        videos = data.get("videos", [])
        all_videos.extend(videos)

    # Давхцал арилгах
    seen = set()
    unique = []
    for v in all_videos:
        vid = v.get("videoId")
        if vid and vid not in seen:
            seen.add(vid)
            unique.append(v)

    # Сүүлийн N хоногоор шүүх
    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        before_count = len(unique)
        filtered = []
        for v in unique:
            pub = v.get("publishedAt", "")
            if pub:
                try:
                    pub_dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
                    if pub_dt >= cutoff:
                        filtered.append(v)
                except (ValueError, TypeError):
                    filtered.append(v)
            else:
                filtered.append(v)
        unique = filtered
        print(f"  Сүүлийн {days} хоног: {before_count} → {len(unique)} видео")

    # Монгол контент ялгах
    mongolian = [v for v in unique if is_mongolian_content(v)]
    non_mongolian = [v for v in unique if not is_mongolian_content(v)]

    print(f"Нийт видео: {len(unique)}")
    print(f"Монгол контент: {len(mongolian)}")
    print(f"Гадаад контент: {len(non_mongolian)}")

    # Монгол дата хадгалах
    date_str = datetime.now().strftime("%Y%m%d")

    mn_file = TMP_DIR / f"mongolian_videos_{date_str}.json"
    with open(mn_file, "w", encoding="utf-8") as f:
        json.dump({
            "fetched_at": datetime.now().isoformat(),
            "total_videos": len(mongolian),
            "filter": "mongolian_content",
            "videos": mongolian,
        }, f, ensure_ascii=False, indent=2)
    print(f"Монгол: {mn_file}")

    # Гадаад дата хадгалах
    intl_file = TMP_DIR / f"international_videos_{date_str}.json"
    with open(intl_file, "w", encoding="utf-8") as f:
        json.dump({
            "fetched_at": datetime.now().isoformat(),
            "total_videos": len(non_mongolian),
            "filter": "international_content",
            "videos": non_mongolian,
        }, f, ensure_ascii=False, indent=2)
    print(f"Гадаад: {intl_file}")

    # Монгол топ видеонууд хэвлэх
    mongolian_sorted = sorted(mongolian, key=lambda x: x.get("viewCount", 0), reverse=True)
    print(f"\n--- Монгол Топ 10 ---")
    for i, v in enumerate(mongolian_sorted[:10], 1):
        eng = (v.get("likeCount", 0) + v.get("commentCount", 0)) / max(v.get("viewCount", 1), 1) * 100
        print(f"{i}. {v['title'][:60]}")
        print(f"   {v['channelTitle']} | {v['viewCount']:,} үзэлт | {eng:.2f}% engagement")

    # Гадаад топ видеонууд
    non_mn_sorted = sorted(non_mongolian, key=lambda x: x.get("viewCount", 0), reverse=True)
    print(f"\n--- Гадаад Топ 10 ---")
    for i, v in enumerate(non_mn_sorted[:10], 1):
        eng = (v.get("likeCount", 0) + v.get("commentCount", 0)) / max(v.get("viewCount", 1), 1) * 100
        print(f"{i}. {v['title'][:60]}")
        print(f"   {v['channelTitle']} | {v['viewCount']:,} үзэлт | {eng:.2f}% engagement")

    return mn_file, intl_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mongolian Content Filter")
    parser.add_argument("--days", type=int, default=7, help="Сүүлийн хэдэн хоногийн дата (default: 7)")
    args = parser.parse_args()
    filter_and_save(days=args.days)
