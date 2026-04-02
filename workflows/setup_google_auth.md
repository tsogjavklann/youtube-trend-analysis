# Google Cloud & OAuth Тохиргоо

## Зорилго
YouTube Data API, Google Slides API, Gmail API, Google Drive API ашиглахад шаардлагатай credentials бэлдэх.

## Шаардлагатай зүйлс
- Google account (Gmail)
- Internet холболт

## Алхамууд

### 1. Google Cloud Console-д project үүсгэх
1. https://console.cloud.google.com руу орох
2. Дээд хэсгийн project сонголт дээр дарж **"New Project"** сонгох
3. Project нэр: `YT-Trend-Analysis` (эсвэл хүссэн нэр)
4. **"Create"** дарах
5. Шинэ project-оо сонгох

### 2. API-ууд идэвхжүүлэх
1. Зүүн цэснээс **"APIs & Services" → "Library"** сонгох
2. Дараах API-уудыг нэг нэгээр хайж **"Enable"** дарах:
   - **YouTube Data API v3**
   - **Google Slides API**
   - **Gmail API**
   - **Google Drive API**

### 3. API Key үүсгэх (YouTube-д)
1. **"APIs & Services" → "Credentials"** руу орох
2. **"+ CREATE CREDENTIALS" → "API Key"** дарах
3. API Key үүсэх → хуулж авах
4. (Заавал биш) "Restrict key" дарж YouTube Data API v3-д л зөвшөөрөх

### 4. OAuth 2.0 Client ID үүсгэх (Slides/Gmail/Drive-д)
1. **"APIs & Services" → "Credentials"** руу орох
2. **"+ CREATE CREDENTIALS" → "OAuth client ID"** дарах
3. Хэрвээ OAuth consent screen тохируулаагүй бол:
   - **"CONFIGURE CONSENT SCREEN"** дарах
   - User Type: **External** сонгох
   - App name: `YT Trend Analysis`
   - User support email: өөрийн email
   - Developer contact email: өөрийн email
   - **"Save and Continue"** дарах
   - Scopes хэсэгт юу ч нэмэхгүй → **"Save and Continue"**
   - Test users хэсэгт **"Add Users"** дараад өөрийн Gmail хаягаа нэмэх
   - **"Save and Continue"**
4. Буцаж ирээд **"OAuth client ID"** үүсгэх:
   - Application type: **Desktop app**
   - Name: `YT Trend Desktop`
   - **"Create"** дарах
5. **"Download JSON"** дараад файлыг `credentials.json` нэрээр project root-д хадгалах

### 5. `.env` файл тохируулах
`.env` файлыг нээж дараах утгуудыг оруулах:
```
YOUTUBE_API_KEY=<3-р алхамд авсан API Key>
GOOGLE_OAUTH_CREDENTIALS_FILE=credentials.json
GOOGLE_OAUTH_TOKEN_FILE=token.json
```

### 6. OAuth Token үүсгэх
```bash
python tools/google_auth.py
```
- Browser нээгдэх → Google account-аар нэвтрэх → Зөвшөөрөх
- `token.json` файл автоматаар үүснэ

### 7. Шалгах
```bash
python tools/google_auth.py --check
```
- "TOKEN: Хүчинтэй байна ✓" гэж гарах ёстой

## Edge Cases
- **"Access Denied"** алдаа: OAuth consent screen-д test user нэмсэн эсэхээ шалгах
- **Token хугацаа дуусах**: `python tools/google_auth.py` дахин ажиллуулах → автоматаар refresh хийнэ
- **Quota хэтрэх**: Google Cloud Console → APIs & Services → YouTube Data API v3 → Quotas хэсгээс шалгах

## Output
- `.env` файлд API key тохируулагдсан
- `credentials.json` project root-д хадгалагдсан
- `token.json` үүссэн (OAuth flow дууссан)
