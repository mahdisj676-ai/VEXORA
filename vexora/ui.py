from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


TEXT = {
    "fa": {
        "welcome": "🛰 <b>VEXORA</b>\n<code>NETWORK INTELLIGENCE PLATFORM</code>\n\nبه پنل هوشمند بررسی شبکه خوش آمدی.\nبرای شروع، یکی از ماژول‌ها را انتخاب کن.",
        "choose_language": "زبان پنل را انتخاب کن / Choose your interface language",
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nپنل آماده است.\nماژول موردنظرت را از دکمه‌های پایین انتخاب کن.",
        "ask_ip": "آدرس IP عمومی را بفرست.",
        "ask_domain": "نام دامنه را بفرست؛ مثلاً example.com",
        "ask_url": "لینک HTTP یا HTTPS را بفرست.",
        "ask_ping": "یک IP عمومی یا دامنه برای تست Ping بفرست.",
        "working": "⏳ در حال بررسی امن مقصد...",
        "invalid": "ورودی شناخته نشد. یک IP عمومی، دامنه یا لینک HTTP/HTTPS بفرست.",
        "error": "⚠️ بررسی انجام نشد: {error}",
        "not_allowed": "⛔ دسترسی به این ربات برای حساب شما محدود شده است.",
        "owner_only": "⛔ این بخش فقط برای مالک یا مدیر مجاز است.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nپنل مدیریت آماده است.\nعملیات موردنظرت را از دکمه‌های پایین انتخاب کن.",
        "admin_prompt": "شناسه عددی تلگرام کاربر را بفرست.\nبرای Mute: <code>USER_ID 2h reason</code> یا <code>USER_ID 1d reason</code>\nبرای اقدامات دیگر: <code>USER_ID reason</code>",
        "bad_user_id": "شناسه کاربر معتبر نیست. فقط عدد تلگرام را بفرست.",
        "staff_protected": "این کاربر مالک یا مدیر است؛ فقط مالک اصلی می‌تواند سطح دسترسی مدیر را تغییر دهد.",
        "done": "✅ عملیات <b>{action}</b> برای <code>{user_id}</code> ثبت شد.",
        "not_restricted": "برای این کاربر محدودیتی ثبت نشده است.",
        "admin_granted": "✅ دسترسی مدیر داده شد: <code>{user_id}</code>",
        "admin_removed": "✅ دسترسی مدیر برداشته شد: <code>{user_id}</code>",
        "language_saved": "✅ زبان پنل ذخیره شد.",
        "help": "📘 <b>راهنمای VEXORA</b>\n\n• IP: اطلاعات عمومی شبکه و ASN\n• Domain: رکوردهای عمومی DNS\n• URL: زنجیره ریدایرکت و وضعیت HTTP\n• Ping: تست کوتاه از همین سرور\n\nاسکن پورت یا دسترسی به شبکه خصوصی انجام نمی‌شود.",
    },
    "en": {
        "welcome": "🛰 <b>VEXORA</b>\n<code>NETWORK INTELLIGENCE PLATFORM</code>\n\nWelcome to your network intelligence workspace.\nChoose a module to get started.",
        "choose_language": "Choose your interface language / زبان پنل را انتخاب کن",
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nAll systems ready.\nChoose a module using the buttons below.",
        "ask_ip": "Send a public IP address.",
        "ask_domain": "Send a domain name, for example example.com",
        "ask_url": "Send an HTTP or HTTPS URL.",
        "ask_ping": "Send a public IP or domain for a short Ping test.",
        "working": "⏳ Secure analysis in progress...",
        "invalid": "Input not recognized. Send a public IP, domain or HTTP/HTTPS URL.",
        "error": "⚠️ Lookup failed: {error}",
        "not_allowed": "⛔ Your access to this bot is restricted.",
        "owner_only": "⛔ This area is for authorized owners and staff only.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nControl center ready.\nChoose an action using the buttons below.",
        "admin_prompt": "Send the user's numeric Telegram ID.\nFor Mute: <code>USER_ID 2h reason</code> or <code>USER_ID 1d reason</code>\nOther actions: <code>USER_ID reason</code>",
        "bad_user_id": "Invalid user ID. Send a numeric Telegram ID.",
        "staff_protected": "This user is an owner or staff member. Only the primary owner can change staff access.",
        "done": "✅ <b>{action}</b> applied to <code>{user_id}</code>.",
        "not_restricted": "No active restriction was found for this user.",
        "admin_granted": "✅ Admin access granted to <code>{user_id}</code>",
        "admin_removed": "✅ Admin access removed from <code>{user_id}</code>",
        "language_saved": "✅ Interface language saved.",
        "help": "📘 <b>VEXORA guide</b>\n\n• IP: public network and ASN information\n• Domain: public DNS records\n• URL: redirect chain and HTTP status\n• Ping: short test from this host\n\nNo port scanning or private-network access is performed.",
    },
    "mix": {
        "welcome": "🛰 <b>VEXORA</b> 👋\n<code>NETWORK INTELLIGENCE PLATFORM</code>\n\nبه فضای هوشمند شبکه خوش آمدی.\nیک ماژول را برای شروع انتخاب کن.",
        "choose_language": "Choose language / زبان پنل را انتخاب کن",
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nپنل آماده است؛ یک Tool از دکمه‌های پایین انتخاب کن.",
        "ask_ip": "Send a public IP / آدرس IP عمومی را بفرست.",
        "ask_domain": "Send a domain مثل example.com",
        "ask_url": "Send an HTTP/HTTPS link.",
        "ask_ping": "Send public IP / Domain برای Ping Test.",
        "working": "⏳ Analyzing safely... در حال بررسی",
        "invalid": "Input نامعتبر است؛ IP عمومی، Domain یا URL بفرست.",
        "error": "⚠️ Error / خطا: {error}",
        "not_allowed": "⛔ دسترسی حساب شما به ربات محدود شده است.",
        "owner_only": "⛔ Owner / Admin access required.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nپنل مدیریت آماده است؛ یک Admin Action از دکمه‌های پایین انتخاب کن.",
        "admin_prompt": "Numeric Telegram user ID را بفرست.\nبرای Mute: <code>USER_ID 2h reason</code>\nبرای بقیه: <code>USER_ID reason</code>",
        "bad_user_id": "Invalid Telegram ID؛ فقط عدد بفرست.",
        "staff_protected": "این حساب Staff است؛ فقط Primary Owner می‌تواند دسترسی مدیر را تغییر دهد.",
        "done": "✅ <b>{action}</b> applied to <code>{user_id}</code>.",
        "not_restricted": "No active restriction / محدودیتی پیدا نشد.",
        "admin_granted": "✅ Admin access granted: <code>{user_id}</code>",
        "admin_removed": "✅ Admin access removed: <code>{user_id}</code>",
        "language_saved": "✅ Language saved / زبان ذخیره شد.",
        "help": "📘 <b>VEXORA Guide</b>\n\n• IP: Public network + ASN\n• Domain: DNS records\n• URL: Redirect trace + HTTP status\n• Ping: تست از همین سرور\n\nNo port scanning / بدون اسکن پورت.",
    },
}


def tr(language: str, key: str, **kwargs) -> str:
    language = language if language in TEXT else "mix"
    return TEXT[language][key].format(**kwargs)


def _button(text: str, style: str = "primary") -> KeyboardButton:
    return KeyboardButton(text=text, style=style)


def language_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[
            _button("🇮🇷 فارسی", "success"),
            _button("🇬🇧 English", "primary"),
            _button("🌐 FA + EN", "primary"),
        ]],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Choose language",
    )


def main_keyboard(is_staff: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [_button("🌐 IP INTELLIGENCE", "success")],
        [
            _button("🧬 DOMAIN INTEL", "primary"),
            _button("🔗 URL TRACE", "primary"),
        ],
        [
            _button("📡 PING TEST", "success"),
            _button("🌍 LANGUAGE", "primary"),
        ],
    ]
    if is_staff:
        rows.append([_button("👑 OWNER CONSOLE", "success")])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Select a VEXORA module…",
    )


def owner_keyboard(is_owner: bool) -> ReplyKeyboardMarkup:
    rows = [
        [
            _button("📊 OVERVIEW", "success"),
            _button("👥 RECENT USERS", "primary"),
        ],
        [
            _button("🛡 STAFF LIST", "primary"),
            _button("🧾 AUDIT LOG", "primary"),
        ],
        [
            _button("🚫 BAN USER", "danger"),
            _button("🔇 MUTE USER", "danger"),
        ],
        [
            _button("👢 KICK FROM BOT", "danger"),
            _button("♻️ UNBAN", "success"),
        ],
        [_button("🔊 UNMUTE", "success")],
    ]
    if is_owner:
        rows.extend([
            [
                _button("🛡 GRANT ADMIN", "success"),
                _button("🧹 REVOKE ADMIN", "danger"),
            ],
        ])
    rows.append([_button("⬅️ MAIN MENU", "primary")])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="VEXORA owner controls",
    )
