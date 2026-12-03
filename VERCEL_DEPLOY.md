# دیپلۆی وێبسایتەکە لە Vercel

وێبسایتەکە ئێستا ئامادەی Vercel ـە (serverless). ئەم ڕێنماییە هەنگاو بە هەنگاو ڕوونی دەکاتەوە.

---

## چۆن کاردەکات لە Vercel

- کۆدی Flask لە `app.py` (ڕیشەی پڕۆژەکە) ـەوە کاردەکات — Vercel بە شێوەی خۆکار (zero-config) دەیناسێتەوە، بەبێ پێویستی بە `vercel.json`.
- ڕێکخستنەکان لە **Environment Variables** ـەوە دەخوێنرێنەوە (نەک config.json).
- داواکارییەکان لە **Vercel KV / Upstash Redis** هەڵدەگیرێن (چونکە فایل لە serverless دا نامێنێتەوە).

---

## هەنگاوی ١: Vercel KV دروست بکە (پێویستە بۆ پارەدان)

1. لە هەژماری Vercel ـەکەتدا بڕۆ بۆ **Storage**.
2. **KV (Durable Redis)** هەڵبژێرە → **Create**.
3. لە پرۆژەکەتدا link بیکە (یان دواتر لە پرۆژەکەدا بە **Connect Project**).
4. دوو env var خۆکارانە زیاد دەبن: `KV_REST_API_URL` و `KV_REST_API_TOKEN`.

---

## هەنگاوی ٢: Environment Variables دابنێ

لە پرۆژەکەدا: **Settings → Environment Variables**، ئەمانە زیاد بکە:

| ناو | بەها | تێبینی |
| --- | --- | --- |
| `SECRET` | (لە config.json ـەکەتەوە وەربگرە) | **زۆر گرنگە**: دەبێت هەمان secret بێت کە لە بەرنامەکەدایە، بۆ ئەوەی کلیلەکان کاربکەن |
| `ADMIN_PASSWORD` | وشەی نهێنی خۆت | بۆ پانێڵی `/admin` |
| `PAYMENT` | `{"fastpay":"07XX...","fib":"07XX...","superqi":"07XX..."}` | ژمارەکانی خۆت |
| `PRICES` | `{"monthly":3.99,"yearly":29.99}` | (دەکرێت بەجێبهێڵدرێت) |
| `FREE_LIMIT` | `10` | (دەکرێت بەجێبهێڵدرێت) |
| `FREE_QUALITY` | `360p` | (دەکرێت بەجێبهێڵدرێت) |

> ⚠️ **SECRET**: ئەم بەهایە لە `config.json` ـەکەتەوە بەکاربهێنە (هەمان بەها). ئەگەر گۆڕیت، کلیلەکانی ناو بەرنامەکە کارناکەن.

---

## هەنگاوی ٣: دیپلۆی بکە

### ڕێگای A — لە ڕێگەی GitHub (پێشنیارکراو)
1. فایلەکانی پڕۆژەکە لە GitHub دا بنێرە (`git init` → `git add` → `git commit` → `git push`).
   - `.gitignore` هەیە و `config.json` و `data/` نانێردرێن (بۆ پاراستنی نهێنییەکان).
2. لە Vercel: **Add New → Project → Import** پرۆژەکە هەڵبژێرە.
3. Environment Variables (هەنگاوی ٢) دابنێ.
4. **Deploy** بکە.

### ڕێگای B — لە ڕێگەی Vercel CLI
```
npm i -g vercel
vercel login
vercel
```
(لە بوخچەی پڕۆژەکەدا جێبەجێ بکە. `.vercelignore` هەیە بۆ ئەوەی config.json نەنێردرێت.)

---

## هەنگاوی ٤: دوای دیپلۆی

- **وێبسایتەکە**: لە URL ـی Vercel دەردەکەوێت.
- **پانێڵی admin**: `/admin` (بە `ADMIN_PASSWORD`).
- **دابەزاندنی بەرنامەکە**: `/get` فایلی zip دروست دەکات.
- **داواکارییەکان**: لە KV هەڵدەگیرێن و لە `/admin` دەردەکەون.

---

## تێبینی گرنگ

1. **دابەزاندنی ڤیدیۆ لە سێرڤەر نییە** — وێبسایتەکە تەنها بۆ بازاڕکردن و پارەدان و کلیلە؛ دابەزاندن لە **بەرنامەی کۆمپیوتەر**دا دەکرێت (لای بەکارهێنەر).
2. **SECRET لە بەرنامەکەدایە** (offline validation) — بۆ پاراستنی بەهێزتر server-side validation پێویستە.
3. `config.json` نەنێردرێت بۆ Vercel (لە `.gitignore` و `.vercelignore` ـدایە) — ئەمە مەبەستدارە.
