# YouTube Тренд Шинжилгээ - Үндсэн Workflow

## Зорилго
YouTube-ийн trending дата цуглуулж, шинжилж, визуал тайлан бэлдэж, Gmail-ээр илгээх.

## Inputs
- `region_code`: Бүс нутгийн код (default: US, MN)
- `search_queries`: Хайлтын түлхүүр үгс (заавал биш)
- `channel_ids`: Тодорхой сувгийн ID-нууд (заавал биш)
- `recipient_email`: Тайлан илгээх email хаяг
- `presentation_title`: Slide deck-ийн гарчиг (заавал биш)
- `days`: Сүүлийн хэдэн хоногийн дата (default: 7)

## ЧУХАЛ: Хугацааны шүүлтүүр
Бүх дата СҮҮЛИЙН 7 ХОНОГИЙН хугацаанд байх ёстой. All-time биш!

## Tools
- `tools/google_auth.py` - OAuth authentication
- `tools/yt_fetch_trending.py` - Trending видео татах
- `tools/yt_search_videos.py` - Keyword хайлт (default: сүүлийн 7 хоног)
- `tools/yt_channel_stats.py` - Суваг шинжлэх
- `tools/filter_mongolian.py` - Монгол vs Гадаад контент ялгах (Кирилл шүүлтүүр + хугацаа)
- `tools/analyze_trends.py` - Дата шинжилгээ
- `tools/generate_charts.py` - График үүсгэх (Top YouTubers chart-тай)
- `tools/create_slides.py` - Google Slides үүсгэх
- `tools/export_excel.py` - Excel export (Монгол/Гадаад тусдаа sheet)
- `tools/send_gmail.py` - Gmail илгээх (attachment дэмжсэн)

## Алхамууд

### Алхам 1: Authentication шалгах
```bash
python tools/google_auth.py --check
```
- Хэрвээ token байхгүй бол: `workflows/setup_google_auth.md` заавраар тохируулах
- Хэрвээ token хугацаа дууссан бол: `python tools/google_auth.py` ажиллуулах

### Алхам 2: .env шалгах
- `YOUTUBE_API_KEY` тохируулагдсан эсэхийг баталгаажуулах

### Алхам 3: Trending видео татах
```bash
python tools/yt_fetch_trending.py --region_code US --max_results 50
python tools/yt_fetch_trending.py --region_code MN --max_results 50
```
- Output: `.tmp/trending_US_YYYYMMDD.json`, `.tmp/trending_MN_YYYYMMDD.json`
- Quota: ~6 units

### Алхам 4: Монгол контент хайлт (сүүлийн 7 хоног)
```bash
python tools/yt_search_videos.py --query "монгол влог" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "монгол подкаст" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "монгол youtube" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "Mongolia trending" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "монгол дуу" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "монгол шоу" --region_code MN --max_results 50 --order viewCount --days 7
python tools/yt_search_videos.py --query "Монголд" --region_code MN --max_results 50 --order viewCount --days 7
```
- `--days 7` заавал! All-time биш, сүүлийн 7 хоног.

### Алхам 5: Монгол vs Гадаад контент ялгах
```bash
python tools/filter_mongolian.py --days 7
```
- Кирилл үсэгтэй гарчиг/сувгаар Монгол контентыг ялгана
- Сүүлийн 7 хоногоор шүүнэ
- Output: `.tmp/mongolian_videos_YYYYMMDD.json`, `.tmp/international_videos_YYYYMMDD.json`

### Алхам 6: Тусад нь шинжилгээ хийх
```bash
python tools/analyze_trends.py --source_file .tmp/mongolian_videos_YYYYMMDD.json --suffix MN
python tools/analyze_trends.py --source_file .tmp/international_videos_YYYYMMDD.json --suffix US
```
- Output: `.tmp/analysis_report_MN.json`, `.tmp/analysis_report_US.json`

### Алхам 7: Тусад нь график үүсгэх
```bash
python tools/generate_charts.py --report_file .tmp/analysis_report_MN.json --output_dir .tmp/charts_MN
python tools/generate_charts.py --report_file .tmp/analysis_report_US.json --output_dir .tmp/charts_US
```
- Output: `.tmp/charts_MN/`, `.tmp/charts_US/` (тус бүр 8 PNG)

### Алхам 8: Тусад нь Google Slides үүсгэх
```bash
python tools/create_slides.py --title "YouTube Тренд - Монгол (Сүүлийн 7 хоног)" --report_file .tmp/analysis_report_MN.json --charts_dir .tmp/charts_MN
python tools/create_slides.py --title "YouTube Тренд - Гадаад (Сүүлийн 7 хоног)" --report_file .tmp/analysis_report_US.json --charts_dir .tmp/charts_US
```

### Алхам 9: Excel export
```bash
python tools/export_excel.py --output .tmp/youtube_7days_YYYYMMDD.xlsx
```
- Mongol Content, International Content, All Videos, Analysis summary, US vs MN харьцуулалт

### Алхам 10: Gmail илгээх
```bash
python tools/send_gmail.py --to <recipient_email> --attach .tmp/youtube_7days_YYYYMMDD.xlsx
```
- 2 Slides линк + Excel хавсралт

## Edge Cases

### YouTube API quota хэтэрсэн
- `quotaExceeded` алдаа гарвал цуглуулсан дата-гаар шинжилгээ хийх
- Тайланд "Дата бүрэн биш" гэж тэмдэглэх
- `workflows/quota_management.md` заавраар quota шалгах

### MN region-д trending дата бага
- Mongolia (MN) region-д trending видео цөөн байж болно
- US trending-ийг гол болгож, MN-г нэмэлт мэдээлэл болгох

### OAuth token хугацаа дуусах
- `python tools/google_auth.py` ажиллуулж token шинэчлэх
- Автоматаар refresh хийгдэх ёстой

### График үүсгэхэд алдаа гарах
- Тухайн графикийг алгасаад үргэлжлүүлнэ
- Slide-д зөвхөн амжилттай графикуудыг нэмнэ

### Slides API алдаа
- Charts-ийг `.tmp/charts/`-д local хадгалсан → хэрэглэгчид мэдэгдэх
- Report-г `.tmp/analysis_report.json`-д хадгалсан → текст хэлбэрээр илгээх боломжтой

## Outputs
- **Google Slides presentation** (cloud) - графикууд, шинжилгээ, зөвлөмжтэй
- **Email** - Slides линк + товч тайлан
- **Завсрын файлууд** (.tmp/) - JSON дата, графикууд, analysis report
