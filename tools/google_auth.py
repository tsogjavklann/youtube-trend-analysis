"""
Google OAuth 2.0 Authentication Tool
=====================================
OAuth token үүсгэх/шинэчлэх tool.
Google Slides, Gmail, Drive API-д зориулсан.

Usage:
    python tools/google_auth.py              # Token үүсгэх/шинэчлэх
    python tools/google_auth.py --check      # Token байгаа эсэхийг шалгах
"""

import os
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Project root
ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")

SCOPES = [
    "https://www.googleapis.com/auth/presentations",   # Google Slides
    "https://www.googleapis.com/auth/gmail.send",       # Gmail
    "https://www.googleapis.com/auth/drive.file",       # Drive (upload charts)
]

CREDENTIALS_FILE = ROOT_DIR / os.getenv("GOOGLE_OAUTH_CREDENTIALS_FILE", "credentials.json")
TOKEN_FILE = ROOT_DIR / os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "token.json")


def get_credentials():
    """OAuth credentials авах. Token байхгүй бол browser-ээр consent авна."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Token хугацаа дууссан, шинэчилж байна...")
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                print(f"АЛДАА: {CREDENTIALS_FILE} файл олдсонгүй!")
                print("Google Cloud Console-оос OAuth 2.0 Client ID татаж,")
                print(f"'{CREDENTIALS_FILE}' нэрээр project root-д хадгална уу.")
                sys.exit(1)

            print("Browser нээгдэж байна... Google account-аар нэвтэрнэ үү.")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Token хадгалах
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print(f"Token хадгалагдлаа: {TOKEN_FILE}")

    return creds


def build_service(api_name, api_version):
    """Google API service object үүсгэх."""
    from googleapiclient.discovery import build

    creds = get_credentials()
    return build(api_name, api_version, credentials=creds)


def check_token():
    """Token байгаа эсэх, хүчинтэй эсэхийг шалгах."""
    from google.oauth2.credentials import Credentials

    if not TOKEN_FILE.exists():
        print("TOKEN: Байхгүй байна. 'python tools/google_auth.py' ажиллуулна уу.")
        return False

    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        if creds.valid:
            print("TOKEN: Хүчинтэй байна ✓")
            return True
        elif creds.expired and creds.refresh_token:
            print("TOKEN: Хугацаа дууссан, шинэчлэх боломжтой.")
            return True
        else:
            print("TOKEN: Хүчингүй байна. Дахин auth хийх шаардлагатай.")
            return False
    except Exception as e:
        print(f"TOKEN: Алдаа - {e}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google OAuth Authentication")
    parser.add_argument("--check", action="store_true", help="Token шалгах")
    args = parser.parse_args()

    if args.check:
        check_token()
    else:
        creds = get_credentials()
        print("Authentication амжилттай!")
