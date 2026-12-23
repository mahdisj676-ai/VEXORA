# سایت مستقل نمایش IP در VEXORA

این قابلیت یک وب‌سایت مستقل است و به منوی تلگرام یا پیام‌رسانی بات وابسته نیست. ربات و مسیر قبلی `/my-ip/{token}` بدون تغییر باقی می‌مانند.

## دامنه

`https://myip.dabe27.ir`

## Cloudflare Tunnel

در پنل Cloudflare به Tunnel موجود VEXORA برو و یک Published application route جدید بساز:

- **Hostname:** `myip.dabe27.ir`
- **Service type:** HTTP
- **Service URL:** `http://myip-site:8080`

این مسیر را به سرویس `myip-site` وصل کن، نه به `vexora:8080`. مسیر قدیمی ربات را حذف یا جایگزین نکن.

با تعریف Published application route روی تونل، Cloudflare معمولاً رکورد DNS همان hostname را برای تونل مدیریت می‌کند. اگر DNS را دستی می‌سازی، از مقصد تونل خودت استفاده کن؛ IP سرور را به‌عنوان رکورد A قرار نده.

## تنظیم سرور

در فایل خصوصی `.env` پروژه مقدار زیر باید فعال باشد:

```dotenv
IP_CAPTURE_TRUST_PROXY=true
```

این گزینه فقط زمانی درست است که hostname از Cloudflare Tunnel عبور کند؛ سرویس سایت هیچ پورتی را روی میزبان منتشر نمی‌کند و فقط از شبکهٔ داخلی Docker در دسترس `cloudflared` است.

## اجرا

در پوشهٔ پروژه:

```bash
docker compose --profile cloudflare-tunnel up -d --build
docker compose ps
docker compose logs --tail=60 myip-site cloudflared
```

بررسی داخلی سرویس:

```bash
docker compose exec -T myip-site python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8080/healthz').read().decode())"
```

سپس دامنه را در مرورگر باز کن:

`https://myip.dabe27.ir`

## ارسال اختیاری IP به مالک

در پایین صفحه یک گزینهٔ رضایت و دکمهٔ «ارسال آی‌پی برای مالک» وجود دارد. تنها پس از انتخاب checkbox و فشردن دکمه، سرویس IP همان درخواست را از طریق بات VEXORA به شناسهٔ تلگرام `9085965839` (‏`@Mahdisrd27`) می‌فرستد.

در `.env` مقدار `BOT_TOKEN` باید همان توکن بات VEXORA باشد. Compose این متغیر را فقط به کانتینر سایت هم می‌دهد تا بتواند پیام را ارسال کند. شناسهٔ گیرنده قابل تغییر است:

```dotenv
IP_REPORT_OWNER_ID=9085965839
```

مالک باید حداقل یک‌بار بات VEXORA را Start کرده باشد تا تلگرام اجازهٔ ارسال پیام خصوصی به او را بدهد.

ارسال خودکار وجود ندارد. بدون رضایت صریح، IP فقط برای نمایش در مرورگر همان بازدیدکننده استفاده می‌شود. برای جلوگیری از ارسال تکراری، برای هر IP عمومی محدودیت زمانی ۶۰ ثانیه‌ای اعمال می‌شود.

## حریم خصوصی

- صفحه فقط IP عمومی همان درخواست مرورگر را نمایش می‌دهد.
- IP در دیتابیس، فایل یا لاگ برنامه ذخیره نمی‌شود.
- IP فقط با رضایت صریح بازدیدکننده به مالک تلگرام ارسال می‌شود.
- endpoint فقط `CF-Connecting-IP` را وقتی تنظیم اعتماد به Cloudflare فعال است می‌پذیرد.
- ارائه‌دهندگان زیرساخت و Cloudflare ممکن است درخواست را طبق سیاست‌های خود پردازش کنند.
