# YouTube Downloader

بەرنامەیەکی Python بۆ دابەزاندنی ڤیدیۆی یوتیوب بە شێوازی **تاک** و **پلەیلیست** و چەندین بژاردەی تر، کە لەسەر **yt-dlp** بنیات نراوە.

## شێوازی گرافیکی (GUI)

بۆ کردنەوەی پەنجەرەکە (هەمیشە لەسەر شاشە):

- **ئاسانترین ڕێگە**: دووجار کلیک لە فایلی `Start_GUI.bat` بکە.
- یان لە تێرمیناڵ:
  ```
  python youtube_gui.py
  ```

تایبەتمەندییەکانی پەنجەرەکە:
- **Always on top** — هەمیشە لەسەر شاشە دەمێنێتەوە (دەتوانرێت کوژێنرێتەوە).
- URL ی ڤیدیۆ یان پلەیلیست لەوێ دابنێ.
- هەڵبژاردنی شێواز (تاک / پلەیلیست / خۆکار).
- هەڵبژاردنی کوالیتی و فۆرمات.
- شریتی پێشکەوتن و خێرایی و کاتی ماوە.
- **Login (private videos)** — بۆ ڤیدیۆی تایبەت: لە بڕاوزەرەکەت چووبیتە ژوورەوە بۆ یوتیوب، لە لیستەکەدا بڕاوزەرەکە هەڵبژێرە (chrome/edge/firefox...) بۆ ئەوەی ڤیدیۆ تایبەتەکانیش داببەزێت.

## پێویستییە دامەزراوەکان

| داواکاری | مەبەست |
| --- | --- |
| yt-dlp | ناوەکی دابەزاندن |
| FFmpeg | دەرهێنانی دەنگ + یەکخستنی ڤیدیۆ/دەنگ |
| Deno | دەرهێنانی فۆرماتەکان (EJS) — ئەگەر نەبێت هەندێک فۆرمات نابینرێت |

## داواکارییەکان (Requirements)

1. **Python** (3.9+)
2. **yt-dlp** — بەم فەرمانە دادەنرێت:
   ```
   pip install -r requirements.txt
   ```
3. **FFmpeg** — تەنها پێویستە ئەگەر:
   - دەنگی تەنها (`--audio-only`) دەبەیت، یان
   - ڤیدیۆی کوالیتی بەرز (1080p+) دەبەیت کە دەنگ و ڤیدیۆی جیا هەیە و پێویستە یەک بخرێن.
   
   لە Windows دا بەم فەرمانە دادەنرێت:
   ```
   winget install --id Gyan.FFmpeg
   ```

## بەکارهێنان

### ڤیدیۆی تاک
```
python youtube_downloader.py "https://www.youtube.com/watch?v=XXXX"
```

### پلەیلیستی تەواو (بە شێوەی خۆکارانە دەناسرێتەوە)
```
python youtube_downloader.py "https://www.youtube.com/playlist?list=XXXX"
```

### بە کوالیتی دیاریکراو
```
python youtube_downloader.py "URL" -q 1080p
python youtube_downloader.py "URL" -q 720p
```

### تەنها دەنگ (MP3)
```
python youtube_downloader.py "URL" --audio-only --audio-format mp3
```

### بە ژێرنووس
```
python youtube_downloader.py "URL" --subtitles
python youtube_downloader.py "URL" --subtitles --subtitle-langs en,ckb,ar
```

### چەند بەشێکی پلەیلیست
```
python youtube_downloader.py "PLAYLIST_URL" --playlist-items 1,3-5
```

### گۆڕینی بوخچەی دەرچوون
```
python youtube_downloader.py "URL" -o "C:\Users\You\Videos"
```

## هەموو بژاردەکان

| بژاردە | وەسف |
| --- | --- |
| `-o, --output-dir` | بوخچەی هەڵگرتن (بنەڕەت: `downloads`) |
| `-q, --quality` | کوالیتی (best / 2160p / ... / 360p) |
| `--audio-only` | تەنها دەنگ |
| `--audio-format` | mp3 / m4a / flac / wav / opus |
| `--audio-quality` | کوالیتی دەنگ (وەک 192 یان 320) |
| `--subtitles` | دابەزاندنی ژێرنووس |
| `--subtitle-langs` | زمانەکان (وەک `en,ckb,ar`) |
| `--merge-format` | mp4 / mkv / webm |
| `--playlist` | زۆرکردنی شێوازی پلەیلیست |
| `--single` | زۆرکردنی شێوازی تاک |
| `--playlist-items` | بەشە دیاریکراوەکان (وەک `1,3-5`) |
| `--keep-going` | بەردەوامی لەگەڵ هەڵەکان |
| `--cookies` | فایلی cookies.txt بۆ ڤیدیۆی تەمەن-سنووردار |
| `--proxy` | بەکارهێنانی پرۆکسی |

## تێبینی

- دابەزاندنی شکاو **خۆکارانە بەردەوام دەبێتەوە** (resume).
- فایلەکان لە بوخچەی `downloads` هەڵدەگیرێن، و پلەیلیستەکان لە ژێر-بوخچەیەک بە ناوی پلەیلیستەکەوە ڕێک دەخرێن.
