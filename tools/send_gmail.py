"""
Gmail Sender Tool
==================
Google Slides линк болон товч тайланг Gmail-ээр илгээнэ.

Usage:
    python tools/send_gmail.py --to example@gmail.com --subject "YouTube Тренд Тайлан"
    python tools/send_gmail.py --to example@gmail.com --slides_url "https://docs.google.com/..."
"""

import sys
import base64
import argparse
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
TMP_DIR = ROOT_DIR / ".tmp"


def send_email(to, subject=None, body=None, slides_url=None, attachments=None):
    """Gmail API-ээр email илгээх. attachments = файлын замуудын list."""
    from tools.google_auth import build_service

    service = build_service("gmail", "v1")

    if subject is None:
        subject = f"YouTube Тренд Шинжилгээ - {datetime.now().strftime('%Y.%m.%d')}"

    if body is None:
        body = build_default_body(slides_url)

    # Mixed message (text + attachments)
    message = MIMEMultipart("mixed")
    message["to"] = to
    message["subject"] = subject

    # Text part
    text_part = MIMEMultipart("alternative")

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <h2 style="color: #1a73e8;">YouTube Тренд Шинжилгээ</h2>
        <p>{body.replace(chr(10), '<br>')}</p>
        {"<p><a href='" + slides_url + "' style='display: inline-block; padding: 10px 20px; background: #1a73e8; color: white; text-decoration: none; border-radius: 5px;'>Slide Deck үзэх</a></p>" if slides_url else ""}
        <hr style="border: none; border-top: 1px solid #ddd;">
        <p style="font-size: 12px; color: #999;">
            Энэ тайлан WAT Framework automation system-ээр автоматаар үүсгэгдсэн.<br>
            {datetime.now().strftime('%Y-%m-%d %H:%M')}
        </p>
    </body>
    </html>
    """

    text_part.attach(MIMEText(body, "plain"))
    text_part.attach(MIMEText(html_body, "html"))
    message.attach(text_part)

    # Attachments
    if attachments:
        for filepath in attachments:
            fp = Path(filepath)
            if not fp.exists():
                print(f"  Файл олдсонгүй: {fp}")
                continue

            part = MIMEBase("application", "octet-stream")
            with open(fp, "rb") as f:
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f"attachment; filename={fp.name}")
            message.attach(part)
            print(f"  Attachment: {fp.name}")

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    result = service.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    print(f"Email илгээгдлээ! Message ID: {result['id']}")
    print(f"Хүлээн авагч: {to}")
    return result["id"]


def build_default_body(slides_url=None):
    """Анхны email body бэлдэх."""
    body_lines = [
        "Сайн байна уу,",
        "",
        "YouTube тренд шинжилгээний тайлан бэлэн боллоо.",
        "",
        "Энэ тайланд:",
        "- Trending видеонуудын шинжилгээ",
        "- Ангилал тус бүрийн гүйцэтгэл",
        "- Shorts vs урт видеоны харьцуулалт",
        "- Нийтлэх цагийн оновчтой шинжилгээ",
        "- Гарчиг/title-ийн pattern шинжилгээ",
        "- Зөвлөмж",
        "",
        "зэрэг мэдээлэл агуулагдсан болно.",
    ]

    if slides_url:
        body_lines.extend([
            "",
            f"Slide Deck: {slides_url}",
        ])

    body_lines.extend([
        "",
        "Баярлалаа!",
    ])

    return "\n".join(body_lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gmail Sender")
    parser.add_argument("--to", required=True, help="Хүлээн авагчийн email")
    parser.add_argument("--subject", default=None, help="Email гарчиг")
    parser.add_argument("--body", default=None, help="Email агуулга")
    parser.add_argument("--slides_url", default=None, help="Google Slides URL")
    parser.add_argument("--attach", nargs="*", default=None, help="Хавсаргах файлууд")
    args = parser.parse_args()

    # slides_url автоматаар авах
    slides_url = args.slides_url
    if not slides_url:
        url_file = TMP_DIR / "slides_url.txt"
        if url_file.exists():
            slides_url = url_file.read_text().strip()
            print(f"Slides URL файлаас авлаа: {slides_url}")

    send_email(
        to=args.to,
        subject=args.subject,
        body=args.body,
        slides_url=slides_url,
        attachments=args.attach,
    )
