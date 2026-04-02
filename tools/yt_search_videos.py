"""
YouTube Video Search Tool
==========================
Keyword-ээр видео хайж, дэлгэрэнгүй статистик татах.

Usage:
    python tools/yt_search_videos.py --query "python tutorial"
    python tools/yt_search_videos.py --query "монгол влог" --region_code MN --max_results 30
    python tools/yt_search_videos.py --query "shorts" --video_duration short --order viewCount
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("YOUTUBE_API_KEY")
TMP_DIR = ROOT_DIR / ".tmp"


def search_videos(query, max_results=50, published_after=None, order="relevance",
                  region_code="US", video_duration=None):
    """
    YouTube дээр хайлт хийж, видеонуудын дэлгэрэнгүй мэдээлэл авах.
    2 алхамт: search.list (ID авах) → videos.list (статистик авах)
    Quota: ~101 units per call
    """
    if not API_KEY:
        print("АЛДАА: YOUTUBE_API_KEY .env файлд тохируулаагүй байна!")
        sys.exit(1)

    youtube = build("youtube", "v3", developerKey=API_KEY)

    # Step 1: Search хийж video ID-нуудыг авах
    search_params = {
        "part": "id",
        "q": query,
        "type": "video",
        "maxResults": min(max_results, 50),
        "order": order,
        "regionCode": region_code,
    }
    if published_after:
        search_params["publishedAfter"] = published_after
    if video_duration:
        search_params["videoDuration"] = video_duration  # short, medium, long

    all_video_ids = []
    next_page_token = None
    remaining = max_results

    while remaining > 0:
        search_params["maxResults"] = min(remaining, 50)
        if next_page_token:
            search_params["pageToken"] = next_page_token

        search_response = youtube.search().list(**search_params).execute()
        video_ids = [item["id"]["videoId"] for item in search_response.get("items", [])]
        all_video_ids.extend(video_ids)

        remaining -= len(video_ids)
        next_page_token = search_response.get("nextPageToken")
        if not next_page_token or not video_ids:
            break

    if not all_video_ids:
        print(f"'{query}' хайлтаар видео олдсонгүй.")
        return []

    # Step 2: Video ID-нуудаар дэлгэрэнгүй мэдээлэл авах
    all_videos = []
    for i in range(0, len(all_video_ids), 50):
        batch_ids = all_video_ids[i:i + 50]
        video_response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(batch_ids)
        ).execute()

        for item in video_response.get("items", []):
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
                "source": "search",
                "searchQuery": query,
                "regionCode": region_code,
            }
            all_videos.append(video)

    return all_videos


def save_results(videos, query):
    """Үр дүнг JSON файлд хадгалах."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    safe_query = "".join(c if c.isalnum() or c in "-_" else "_" for c in query)[:50]
    filename = TMP_DIR / f"search_{safe_query}_{date_str}.json"

    data = {
        "fetched_at": datetime.now().isoformat(),
        "query": query,
        "total_videos": len(videos),
        "videos": videos,
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Хадгалагдлаа: {filename} ({len(videos)} видео)")
    return str(filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Video Search")
    parser.add_argument("--query", required=True, help="Хайлтын түлхүүр үг")
    parser.add_argument("--max_results", type=int, default=50, help="Хамгийн ихдээ хэдэн видео")
    parser.add_argument("--published_after", default=None, help="Огнооноос хойш (ISO format: 2024-01-01T00:00:00Z)")
    parser.add_argument("--days", type=int, default=7, help="Сүүлийн хэдэн хоногийн дата (default: 7)")
    parser.add_argument("--order", default="relevance", choices=["relevance", "date", "viewCount", "rating"], help="Эрэмбэлэх")
    parser.add_argument("--region_code", default="US", help="Бүс нутгийн код")
    parser.add_argument("--video_duration", default=None, choices=["short", "medium", "long"], help="Видео урт (short=<4min, medium=4-20min, long=>20min)")
    args = parser.parse_args()

    # published_after тодорхойлох: --published_after өгөөгүй бол --days ашиглана
    published_after = args.published_after
    if not published_after:
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
        published_after = cutoff.strftime("%Y-%m-%dT00:00:00Z")

    print(f"Хайж байна: '{args.query}' (region: {args.region_code}, сүүлийн {args.days} хоног)...")
    videos = search_videos(
        query=args.query,
        max_results=args.max_results,
        published_after=published_after,
        order=args.order,
        region_code=args.region_code,
        video_duration=args.video_duration,
    )
    save_results(videos, args.query)
