"""
Google Slides Presentation Creator
====================================
Шинжилгээний тайлан + графикуудаар Google Slides presentation үүсгэнэ.

Usage:
    python tools/create_slides.py
    python tools/create_slides.py --title "YouTube Тренд 2026"
"""

import sys
import json
import argparse
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
TMP_DIR = ROOT_DIR / ".tmp"
CHARTS_DIR = TMP_DIR / "charts"

# Slide dimensions (EMU - English Metric Units)
EMU_PER_PT = 12700
SLIDE_WIDTH = 9144000   # 10 inches
SLIDE_HEIGHT = 5143500  # 5.625 inches


def emu(pt):
    return int(pt * EMU_PER_PT)


def create_presentation(title=None, report_file=None, charts_dir=None):
    """Google Slides presentation үүсгэх."""
    # Import here to avoid auth issues when just checking the script
    from tools.google_auth import build_service

    if report_file is None:
        report_file = TMP_DIR / "analysis_report.json"
    if charts_dir is None:
        charts_dir = CHARTS_DIR
    if title is None:
        title = f"YouTube Тренд Шинжилгээ - {datetime.now().strftime('%Y.%m.%d')}"

    # Report уншиж авах
    with open(report_file, "r", encoding="utf-8") as f:
        report = json.load(f)

    # Google Slides service
    slides_service = build_service("slides", "v1")
    drive_service = build_service("drive", "v3")

    # 1. Presentation үүсгэх
    presentation = slides_service.presentations().create(body={"title": title}).execute()
    pres_id = presentation["presentationId"]
    print(f"Presentation үүслээ: {pres_id}")

    # Default slide устгах
    default_slide_id = presentation["slides"][0]["objectId"]

    requests = []
    slide_ids = []

    # Helper: Slide нэмэх
    def add_slide(layout="BLANK"):
        sid = f"slide_{len(slide_ids)}"
        slide_ids.append(sid)
        requests.append({
            "createSlide": {
                "objectId": sid,
                "slideLayoutReference": {"predefinedLayout": layout},
            }
        })
        return sid

    # Helper: Текст нэмэх
    def add_textbox(slide_id, text, left, top, width, height, font_size=14, bold=False, color=None):
        box_id = f"text_{slide_id}_{len(requests)}"
        requests.append({
            "createShape": {
                "objectId": box_id,
                "shapeType": "TEXT_BOX",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {"width": {"magnitude": emu(width), "unit": "EMU"},
                             "height": {"magnitude": emu(height), "unit": "EMU"}},
                    "transform": {
                        "scaleX": 1, "scaleY": 1,
                        "translateX": emu(left), "translateY": emu(top),
                        "unit": "EMU"
                    }
                }
            }
        })
        requests.append({
            "insertText": {"objectId": box_id, "text": text}
        })

        style = {"fontSize": {"magnitude": font_size, "unit": "PT"}}
        if bold:
            style["bold"] = True
        if color:
            style["foregroundColor"] = {
                "opaqueColor": {"rgbColor": color}
            }

        requests.append({
            "updateTextStyle": {
                "objectId": box_id,
                "style": style,
                "textRange": {"type": "ALL"},
                "fields": ",".join(style.keys()),
            }
        })
        return box_id

    # ===== SLIDES =====

    # --- Slide 1: Нүүр хуудас ---
    s1 = add_slide("BLANK")
    add_textbox(s1, title, 50, 150, 620, 60, font_size=28, bold=True)
    add_textbox(s1, f"Үүсгэсэн: {datetime.now().strftime('%Y-%m-%d')}\nAutomated YouTube Trend Analysis",
                50, 250, 620, 40, font_size=14, color={"red": 0.5, "green": 0.5, "blue": 0.5})

    # --- Slide 2: Товч дүгнэлт ---
    s2 = add_slide("BLANK")
    add_textbox(s2, "Товч дүгнэлт", 50, 20, 620, 40, font_size=24, bold=True)

    ov = report.get("overview", {})
    summary_lines = [
        f"• Нийт шинжилсэн видео: {ov.get('total_videos', 0):,}",
        f"• Нийт суваг: {ov.get('total_channels', 0):,}",
        f"• Дундаж үзэлт: {ov.get('avg_views', 0):,}",
        f"• Дундаж engagement rate: {ov.get('avg_engagement_rate', 0):.2%}",
        f"• Дундаж видео урт: {ov.get('avg_duration_seconds', 0) // 60} мин",
    ]

    # Shorts vs longform мэдээлэл
    svl = report.get("shorts_vs_longform", [])
    for item in svl:
        summary_lines.append(f"• {item['type']}: дундаж {item['avg_views']:,} үзэлт, {item['avg_engagement']:.2%} engagement")

    add_textbox(s2, "\n".join(summary_lines), 50, 70, 620, 300, font_size=13)

    # --- Slide 3-8: Графикуудтай slide-ууд ---
    chart_slides = [
        ("Ангилал тус бүрийн гүйцэтгэл", "engagement_by_category.png",
         "Ангилал бүрийн дундаж үзэлт болон engagement rate-г харуулж байна."),
        ("Видео уртын шинжилгээ", "duration_vs_views.png",
         "Shorts, богино, дунд, урт видеонуудын дундаж гүйцэтгэлийг харьцуулсан."),
        ("Shorts vs Урт видео", "shorts_vs_longform.png",
         "Shorts (<60 сек) ба урт видеонуудын гүйцэтгэлийн харьцуулалт."),
        ("Нийтлэх цагийн шинжилгээ", "publish_time_heatmap.png",
         "Хэдэн цагт, ямар өдөр нийтэлсэн видео илүү сайн гүйцэтгэлтэй байна."),
        ("Гарчигийн шинжилгээ", "title_length_performance.png",
         "Гарчигийн урт, асуултын тэмдэг, тоо, emoji-гийн нөлөө."),
        ("Түгээмэл Tag-ууд", "top_tags.png",
         "Хамгийн их давтагдсан tag-ууд болон түлхүүр үгс."),
    ]

    for chart_title, chart_file, description in chart_slides:
        sid = add_slide("BLANK")
        add_textbox(sid, chart_title, 50, 10, 620, 30, font_size=20, bold=True)
        add_textbox(sid, description, 50, 350, 620, 30, font_size=10,
                    color={"red": 0.4, "green": 0.4, "blue": 0.4})

    # --- Slide 9: Шилдэг видеонууд ---
    s_top = add_slide("BLANK")
    add_textbox(s_top, "Шилдэг видеонууд (Үзэлтээр)", 50, 10, 620, 30, font_size=20, bold=True)

    top_videos = report.get("top_videos_by_views", [])[:10]
    top_text_lines = []
    for i, v in enumerate(top_videos, 1):
        top_text_lines.append(f"{i}. {v['title'][:50]}")
        top_text_lines.append(f"   {v['channelTitle']} | {v['viewCount']:,} үзэлт | {v['engagement_rate']:.2%} engagement")
    add_textbox(s_top, "\n".join(top_text_lines), 50, 50, 620, 320, font_size=10)

    # --- Slide 10: Зөвлөмж ---
    s_rec = add_slide("BLANK")
    add_textbox(s_rec, "Зөвлөмж", 50, 10, 620, 30, font_size=24, bold=True)

    recommendations = generate_recommendations(report)
    add_textbox(s_rec, "\n".join(recommendations), 50, 55, 620, 320, font_size=12)

    # --- Slide 11: Арга зүй ---
    s_method = add_slide("BLANK")
    add_textbox(s_method, "Арга зүй & Дата эх сурвалж", 50, 10, 620, 30, font_size=20, bold=True)
    method_text = (
        "• Дата эх сурвалж: YouTube Data API v3\n"
        f"• Шинжилсэн огноо: {datetime.now().strftime('%Y-%m-%d')}\n"
        f"• Нийт видео: {ov.get('total_videos', 0):,}\n"
        "• Хэмжигдэхүүн: views, likes, comments, duration, tags, publish time\n"
        "• Engagement rate = (likes + comments) / views\n"
        "• View velocity = views / цагийн зөрүү\n\n"
        "Энэ тайлан нь автоматжуулсан WAT framework дээр суурилсан."
    )
    add_textbox(s_method, method_text, 50, 55, 620, 300, font_size=12)

    # Default slide устгах
    requests.insert(0, {"deleteObject": {"objectId": default_slide_id}})

    # Бүх requests илгээх
    slides_service.presentations().batchUpdate(
        presentationId=pres_id,
        body={"requests": requests}
    ).execute()
    print("Текстүүд нэмэгдлээ.")

    # Графикуудыг upload хийж нэмэх
    upload_charts_to_slides(pres_id, slides_service, drive_service, slide_ids, charts_dir)

    url = f"https://docs.google.com/presentation/d/{pres_id}/edit"
    print(f"\nPresentation URL: {url}")

    # URL хадгалах
    url_file = TMP_DIR / "slides_url.txt"
    with open(url_file, "w") as f:
        f.write(url)

    return pres_id, url


def upload_charts_to_slides(pres_id, slides_service, drive_service, slide_ids, charts_dir):
    """Графикуудыг Drive-д upload хийж, Slides-д нэмэх."""
    from googleapiclient.http import MediaFileUpload

    charts_dir = Path(charts_dir)

    # Chart файлуудыг slide-тай mapping хийх (slide 3-8 = index 2-7)
    chart_files = [
        "engagement_by_category.png",
        "duration_vs_views.png",
        "shorts_vs_longform.png",
        "publish_time_heatmap.png",
        "title_length_performance.png",
        "top_tags.png",
    ]

    requests = []
    for i, chart_file in enumerate(chart_files):
        chart_path = charts_dir / chart_file
        if not chart_path.exists():
            print(f"  ⚠ {chart_file} олдсонгүй, алгаслаа.")
            continue

        slide_index = i + 2  # Slide 3-оос эхэлнэ (index 2)
        if slide_index >= len(slide_ids):
            break

        # Drive-д upload
        file_metadata = {"name": chart_file, "mimeType": "image/png"}
        media = MediaFileUpload(str(chart_path), mimetype="image/png")
        uploaded = drive_service.files().create(
            body=file_metadata, media_body=media, fields="id,webContentLink"
        ).execute()

        # Public хандалт нэмэх
        drive_service.permissions().create(
            fileId=uploaded["id"],
            body={"role": "reader", "type": "anyone"}
        ).execute()

        # Зургийн URL авах
        image_url = f"https://drive.google.com/uc?id={uploaded['id']}"

        img_id = f"chart_img_{i}"
        requests.append({
            "createImage": {
                "objectId": img_id,
                "url": image_url,
                "elementProperties": {
                    "pageObjectId": slide_ids[slide_index],
                    "size": {
                        "width": {"magnitude": emu(580), "unit": "EMU"},
                        "height": {"magnitude": emu(260), "unit": "EMU"},
                    },
                    "transform": {
                        "scaleX": 1, "scaleY": 1,
                        "translateX": emu(30), "translateY": emu(50),
                        "unit": "EMU"
                    }
                }
            }
        })
        print(f"  ✓ {chart_file} uploaded")

    if requests:
        slides_service.presentations().batchUpdate(
            presentationId=pres_id,
            body={"requests": requests}
        ).execute()
        print(f"  {len(requests)} график Slides-д нэмэгдлээ.")


def generate_recommendations(report):
    """Шинжилгээнд суурилсан зөвлөмж үүсгэх."""
    recs = []
    ov = report.get("overview", {})
    cats = report.get("category_performance", [])
    dur = report.get("duration_analysis", [])
    title_info = report.get("title_analysis", {})
    svl = report.get("shorts_vs_longform", [])
    timing = report.get("publish_timing", {})

    # Category зөвлөмж
    if cats:
        top_cat = cats[0]
        recs.append(f"• Хамгийн өндөр үзэлттэй ангилал: {top_cat['category']} (дунд. {top_cat['avg_views']:,} views)")

    # Duration зөвлөмж
    if dur:
        best_dur = max(dur, key=lambda x: x["avg_views"])
        recs.append(f"• Хамгийн сайн гүйцэтгэлтэй формат: {best_dur['category']} (дунд. {best_dur['avg_views']:,} views)")

    # Shorts vs long
    if svl:
        shorts = next((s for s in svl if "Shorts" in s.get("type", "")), None)
        long = next((s for s in svl if "Shorts" not in s.get("type", "")), None)
        if shorts and long:
            if shorts["avg_engagement"] > long["avg_engagement"]:
                recs.append("• Shorts видео илүү өндөр engagement rate-тэй байна - богино контент бүтээхэд анхаар")
            else:
                recs.append("• Урт видео илүү өндөр engagement-тэй - гүнзгий контент бүтээ")

    # Title зөвлөмж
    avg_len = title_info.get("avg_title_length", 0)
    if avg_len > 0:
        recs.append(f"• Гарчигийн оновчтой урт: ~{int(avg_len)} тэмдэгт")
    if title_info.get("has_number_pct", 0) > 30:
        recs.append("• Гарчигт тоо оруулах нь үр дүнтэй (жнь: '5 шилдэг арга')")
    if title_info.get("question_mark_pct", 0) > 20:
        recs.append("• Асуулт хэлбэрийн гарчиг сайн ажиллаж байна")

    # Нийтлэх цаг
    by_hour = timing.get("by_hour", [])
    if by_hour:
        best_hour = max(by_hour, key=lambda x: x["avg_views"])
        recs.append(f"• Нийтлэхэд хамгийн тохиромжтой цаг: {best_hour['hour']}:00 (UTC)")

    by_day = timing.get("by_day", [])
    if by_day:
        best_day = max(by_day, key=lambda x: x["avg_views"])
        recs.append(f"• Хамгийн сайн гүйцэтгэлтэй өдөр: {best_day['day']}")

    if not recs:
        recs.append("• Илүү их дата цуглуулсны дараа зөвлөмж үүсгэх боломжтой.")

    return recs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google Slides Creator")
    parser.add_argument("--title", default=None, help="Presentation гарчиг")
    parser.add_argument("--report_file", default=None, help="Analysis report файл")
    parser.add_argument("--charts_dir", default=None, help="Charts хавтас")
    args = parser.parse_args()

    pres_id, url = create_presentation(
        title=args.title,
        report_file=args.report_file,
        charts_dir=args.charts_dir,
    )
    print(f"\nАмжилттай! Slides URL: {url}")
