# Hybrid App — اسکلت اولیه پروژه

## معماری نهایی (پشت nginx روی mianrood.alerx.ir)

```
کاربر  --https-->  nginx (443)
                      |-- /            --> Next.js   127.0.0.1:3000
                      |-- /api/*       --> FastAPI    127.0.0.1:8000  (پیشوند /api حذف می‌شود)
                      |-- /ws          --> FastAPI    127.0.0.1:8000  (WebSocket)
```

فایل `nginx.conf` (کنار همین README) نسخه‌ی به‌روزشده و آماده‌ی این مسیریابی است —
جایگزین فایل نصب‌شده روی سرور کنید (`C:\nginx\conf\nginx.conf` یا مسیر مشابه)
و nginx را reload کنید:
```powershell
nginx -s reload
```

## ساختار پوشه‌ها
```
backend/          FastAPI — API مرکزی ماژولار (auth, users, settings, realtime, notifications)
frontend/          Next.js PWA — تمام UI
mobile_flutter/    Flutter Native Shell — فقط WebView + Bridge + FCM
nginx.conf          کانفیگ نهایی nginx (مرجع؛ باید روی سرور جایگزین شود)
```

## اجرای محلی برای توسعه (بدون عبور از nginx)

### Backend
```powershell
cd backend
.\run.bat
```
بک‌اند روی `127.0.0.1:8000` بالا می‌آید (تست: `http://127.0.0.1:8000/health`).

### Frontend
```powershell
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```
فرانت روی `http://localhost:3000` بالا می‌آید و مستقیماً (بدون nginx) به `127.0.0.1:8000` وصل می‌شود.

## اجرا برای production واقعی (پشت nginx، روی mianrood.alerx.ir)

### Backend
همان `run.bat` — چون همیشه روی `127.0.0.1:8000` گوش می‌دهد و nginx مسیرهای
`/api/` و `/ws` را به همینجا می‌فرستد.
برای اجرای پایدار (نه فقط در یک پنجره‌ی cmd)، توصیه می‌شود با
NSSM یا Task Scheduler به‌عنوان Windows Service اجرا شود.

### Frontend
```powershell
cd frontend
npm install
npm run build
npm run start -- -p 3000
```
`.env.production` از قبل روی `https://mianrood.alerx.ir/api` تنظیم شده —
یعنی فرانت از طریق دامنه‌ی واقعی (پشت nginx) به بک‌اند وصل می‌شود، نه مستقیم.
مشابه بک‌اند، برای اجرای دائمی بهتر است با NSSM/pm2 سرویس شود.

### nginx
فایل `nginx.conf` را جایگزین کانفیگ فعلی سرور کنید و reload بزنید.

## نکته‌ی مهم — دو محیط، دو فایل env جدا
- `frontend/.env.local` → فقط برای dev محلی (مستقیم به بک‌اند، بدون nginx)
- `frontend/.env.production` → برای build نهایی که پشت nginx و دامنه‌ی واقعی اجرا می‌شود

هیچ‌کدام از این فایل‌ها را با هم قاطی نکنید؛ Next.js خودش بسته به
`npm run dev` یا `npm run build` کدام را بخواند تشخیص می‌دهد.

## قدم‌های بعدی پیشنهادی
- افزودن Alembic برای migration دیتابیس (فعلاً جدول‌ها در startup خودکار ساخته می‌شوند)
- اتصال واقعی Firebase (فایل credential + google-services.json برای اندروید)
- افزودن آیکون‌های PWA در frontend/public/icons
- افزودن رفرش خودکار access token در apiClient هنگام دریافت 401
- تنظیم NSSM برای هر دو سرویس (backend, frontend) به‌عنوان Windows Service

## بازی زنده (WebSocket) — دوز ۱۲ مهره‌ای

موتور بازی از پروژه‌ی قبلی مستقیماً کپی شده به `backend/app/game_engine/`
(بدون هیچ تغییری در قوانین). لایه‌ی جدید:

- `backend/app/game/manager.py` — matchmaking + مدیریت اتاق‌های زنده
- `backend/app/game/router.py` — روت WebSocket در `/ws/game`
- `frontend/lib/gameSocket.ts` — اتصال به WebSocket از سمت وب
- `frontend/app/login/page.tsx` — لاگین/ثبت‌نام ساده (برای گرفتن JWT)
- `frontend/app/play/page.tsx` — صفحه‌ی بازی: matchmaking، تخته، چت

### اجرا و تست
۱. بک‌اند و فرانت را طبق قبل بالا بیاورید.
۲. `frontend/.env.local` را با این خط تکمیل کنید (کنار خط API که قبلاً داشتید):
   ```
   NEXT_PUBLIC_WS_BASE_URL=ws://127.0.0.1:8000
   ```
۳. برای production، `.env.production` از قبل `wss://mianrood.alerx.ir` دارد.
۴. با **دو مرورگر/دو تب Incognito جدا** (دو کاربر متفاوت ثبت‌نام کنید) به
   `/login` بروید، بعد به `/play` بروید و روی «پیدا کردن حریف» بزنید —
   باید هر دو به هم جفت شوند و صفحه‌ی بازی مشترک را ببینند.

### نکته‌ی معماری مهم
هیچ اقدام غیرمجازی (طبق `rules.py` اصلی) روی سرور اجرا نمی‌شود — چون
هر پیام `move` مستقیماً به متدهای `game.place/move/remove` همان
`Game` واقعی می‌رود که خودش `Rules` را validate می‌کند. یعنی تقلب از
سمت کلاینت (مثلاً حرکت غیرمجاز) همیشه رد می‌شود، چون قانون فقط در
یک‌جا (rules.py) و روی سرور بررسی می‌شود.
