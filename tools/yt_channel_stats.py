"""
YouTube Channel Statistics Tool
================================
Сувгуудын статистик мэдээлэл татах.

Usage:
    python tools/yt_channel_stats.py --channel_ids UC_x5XG1OV2P6uZZ5FSM9Ttw
    python tools/yt_channel_stats.py --channel_ids UC1,UC2,UC3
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


def fetch_channel_stats(channel_ids):
    """Сувгуудын статистик авах."""
    if not API_KEY:
        print("АЛДАА: YOUTUBE_API_KEY .env файлд тохируулаагүй байна!")
        sys.exit(1)

    youtube = build("youtube", "v3", developerKey=API_KEY)

    all_channels = []

    # 50-аар batch хийж авах
    for i in range(0, len(channel_ids), 50):
        batch = channel_ids[i:i + 50]
        response = youtube.channels().list(
            part="snippet,statistics,contentDetails,brandingSettings",
            id=",".join(batch)
        ).execute()

        for item in response.get("items", []):
            snippet = item["snippet"]
            stats = item.get("statistics", {})
            branding = item.get("brandingSettings", {}).get("channel", {})

            channel = {
                "channelId": item["id"],
                "title": snippet.get("title", ""),
                "description": snippet.get("description", "")[:500],
                "customUrl": snippet.get("customUrl", ""),
                "publishedAt": snippet.get("publishedAt", ""),
                "country": snippet.get("country", ""),
                "thumbnails": snippet.get("thumbnails", {}),
                "subscriberCount": int(stats.get("subscriberCount", 0)),
                "videoCount": int(stats.get("videoCount", 0)),
                "viewCount": int(stats.get("viewCount", 0)),
                "keywords": branding.get("keywords", ""),
            }
            all_channels.append(channel)

    return all_channels


def extract_channel_ids_from_videos(data_dir=None):
    """Өмнө татсан видео дата-аас channel ID-нуудыг цуглуулах."""
    if data_dir is None:
        data_dir = TMP_DIR

    channel_ids = set()
    data_path = Path(data_dir)

    for json_file in data_path.glob("*.json"):
        if json_file.name.startswith(("trending_", "search_")):
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            for video in data.get("videos", []):
                if video.get("channelId"):
                    channel_ids.add(video["channelId"])

    return list(channel_ids)


def save_results(channels):
    """Үр дүнг JSON файлд хадгалах."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    filename = TMP_DIR / f"channels_{date_str}.json"

    data = {
        "fetched_at": datetime.now().isoformat(),
        "total_channels": len(channels),
        "channels": channels,
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Хадгалагдлаа: {filename} ({len(channels)} суваг)")
    return str(filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Channel Statistics")
    parser.add_argument("--channel_ids", default=None, help="Channel ID-нууд (таслалаар тусгаарласан)")
    parser.add_argument("--from_videos", action="store_true", help=".tmp/ дотор байгаа видео дата-аас channel-уудыг автоматаар олох")
    args = parser.parse_args()

    if args.from_videos:
        print("Видео дата-аас channel ID-нууд цуглуулж байна...")
        channel_ids = extract_channel_ids_from_videos()
        print(f"{len(channel_ids)} суваг олдлоо.")
    elif args.channel_ids:
        channel_ids = [cid.strip() for cid in args.channel_ids.split(",")]
    else:
        print("АЛДАА: --channel_ids эсвэл --from_videos заавал өгнө үү.")
        sys.exit(1)

    if not channel_ids:
        print("Channel ID олдсонгүй.")
        sys.exit(0)

    print(f"{len(channel_ids)} сувгийн мэдээлэл татаж байна...")
    channels = fetch_channel_stats(channel_ids)
    save_results(channels)
