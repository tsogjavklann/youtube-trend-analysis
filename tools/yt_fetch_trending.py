"""
YouTube Trending Videos Fetcher
================================
Тодорхой бүс нутгийн trending видеонуудыг татах.

Usage:
    python tools/yt_fetch_trending.py --region_code US
    python tools/yt_fetch_trending.py --region_code MN --max_results 50
    python tools/yt_fetch_trending.py --region_code US --category_id 28
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("YOUTUBE_API_KEY")
TMP_DIR = ROOT_DIR / ".tmp"


def fetch_trending(region_code="US", category_id=None, max_results=50):
    """Trending видеонуудыг татах."""
    if not API_KEY:
        print("АЛДАА: YOUTUBE_API_KEY .env файлд тохируулаагүй байна!")
        sys.exit(1)

    youtube = build("youtube", "v3", developerKey=API_KEY)

    all_videos = []
    next_page_token = None
    remaining = max_results

    while remaining > 0:
        per_page = min(remaining, 50)

        params = {
            "part": "snippet,statistics,contentDetails",
            "chart": "mostPopular",
            "regionCode": region_code,
            "maxResults": per_page,
        }
        if category_id:
            params["videoCategoryId"] = str(category_id)
        if next_page_token:
            params["pageToken"] = next_page_token

        response = youtube.videos().list(**params).execute()

        for item in response.get("items", []):
            snippet = item["snippet"]
            stats = item.get("statistics", {})
            content = item.get("contentDetails", {})

            video = {
                "videoId": item["id"],
                "title": snippet.get("title", ""),
                "channelId": snippet.get("channelId", ""),
                "channelTitle": snippet.get("channelTitle", ""),
                "publishedAt": snippet.get("publishedAt", ""),
                "description": snippet.get("description", "")[:500],
                "tags": snippet.get("tags", []),
                "categoryId": snippet.get("categoryId", ""),
                "thumbnails": snippet.get("thumbnails", {}),
                "duration": content.get("duration", ""),
                "viewCount": int(stats.get("viewCount", 0)),
                "likeCount": int(stats.get("likeCount", 0)),
                "commentCount": int(stats.get("commentCount", 0)),
                "source": "trending",
                "regionCode": region_code,
            }
            all_videos.append(video)

        remaining -= per_page
        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break

    return all_videos


def save_results(videos, region_code):
    """Үр дүнг JSON файлд хадгалах."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    filename = TMP_DIR / f"trending_{region_code}_{date_str}.json"

    data = {
        "fetched_at": datetime.now().isoformat(),
        "region_code": region_code,
        "total_videos": len(videos),
        "videos": videos,
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Хадгалагдлаа: {filename} ({len(videos)} видео)")
    return str(filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Trending Videos Fetcher")
    parser.add_argument("--region_code", default="US", help="Бүс нутгийн код (US, MN, ...)")
    parser.add_argument("--category_id", type=int, default=None, help="Видео ангилалын ID")
    parser.add_argument("--max_results", type=int, default=50, help="Хамгийн ихдээ хэдэн видео")
    args = parser.parse_args()

    print(f"Trending видеонууд татаж байна... (region: {args.region_code})")
    videos = fetch_trending(args.region_code, args.category_id, args.max_results)
    save_results(videos, args.region_code)
