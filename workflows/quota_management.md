# YouTube API Quota Удирдлага

## Зорилго
YouTube Data API v3-ийн өдрийн 10,000 unit quota-г зөв удирдах.

## Quota зардал (endpoint тус бүр)

| Endpoint | Quota зардал | Тайлбар |
|----------|-------------|---------|
| `videos.list` (chart=mostPopular) | ~3 units | Trending видео - ХЯМД |
| `videos.list` (id=...) | 1 unit / 50 видео | Видео дэлгэрэнгүй - ХЯМД |
| `channels.list` | 1 unit / 50 суваг | Channel мэдээлэл - ХЯМД |
| `search.list` | **100 units** | Хайлт - ҮНЭТЭЙ |

## Өдрийн лимит
- **10,000 units / өдөр** (Pacific Time шөнө 12:00-д reset)
- Нэмэлт quota хүсэх боломжтой (Google Cloud Console-оор)

## Стратеги

### Хэмнэлттэй ашиглах дараалал:
1. **Trending эхэлж татах** (~3 units × 2 region = 6 units)
   - US trending: 50 видео = ~3 units
   - MN trending: 50 видео = ~3 units

2. **Channel stats татах** (~2 units)
   - Trending видеонуудын channel-ууд = ~1-2 units

3. **Keyword хайлт сүүлд хийх** (~101 units тус бүр)
   - Нэг хайлт = 100 (search) + 1 (videos.list) = ~101 units
   - 10 хайлт = ~1,010 units
   - Хамгийн их 50 хайлт = ~5,050 units

### Ердийн ажиллагааны зардал:
```
Trending (US + MN):           ~6 units
Channel stats:                ~2 units
5 keyword хайлт:              ~505 units
---
Нийт:                         ~513 units (5.1% of daily quota)
```

## Quota хэтэрсэн үед
1. Алдааны мессежийг шалгах: `quotaExceeded` эсвэл HTTP 403
2. Аль хэдийн татсан дата-г ашиглан шинжилгээ хийх
3. Тайланд "Дата бүрэн бус" гэж тэмдэглэх
4. Дараа өдөр (Pacific Time 00:00) quota reset болсны дараа үргэлжлүүлэх

## Quota шалгах
Google Cloud Console → APIs & Services → YouTube Data API v3 → Quotas

## Tools
- `tools/yt_fetch_trending.py` - ~3 units/call (ХЯМД)
- `tools/yt_search_videos.py` - ~101 units/call (ҮНЭТЭЙ)
- `tools/yt_channel_stats.py` - ~1 unit/call (ХЯМД)
