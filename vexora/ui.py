from aiogram.utils.keyboard import InlineKeyboardBuilder


TEXT = {
    "fa": {
        "welcome": "🛰 <b>VEXORA</b>\n<code>NETWORK INTELLIGENCE PLATFORM</code>\n\nبه پنل هوشمند بررسی شبکه خوش آمدی.\nبرای شروع، یکی از ماژول‌ها را انتخاب کن.",
        "choose_language": "زبان پنل را انتخاب کن / Choose your interface language",
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nپنل آماده است.\nیک ماژول را انتخاب کن یا IP عمومی، دامنه یا لینک بفرست.",
        "ask_ip": "آدرس IP عمومی را بفرست.",
        "ask_domain": "نام دامنه را بفرست؛ مثلاً example.com",
        "ask_url": "لینک HTTP یا HTTPS را بفرست.",
        "ask_ping": "یک IP عمومی یا دامنه برای تست Ping بفرست.",
        "working": "⏳ در حال بررسی امن مقصد...",
        "invalid": "ورودی شناخته نشد. یک IP عمومی، دامنه یا لینک HTTP/HTTPS بفرست.",
        "error": "⚠️ بررسی انجام نشد: {error}",
        "not_allowed": "⛔ دسترسی به این ربات برای حساب شما محدود شده است.",
        "owner_only": "⛔ این بخش فقط برای مالک یا مدیر مجاز است.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nپنل مدیریت آماده است.\nیک عملیات را انتخاب کن.",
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
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nAll systems ready.\nChoose a module or send a public IP, domain or URL.",
        "ask_ip": "Send a public IP address.",
        "ask_domain": "Send a domain name, for example example.com",
        "ask_url": "Send an HTTP or HTTPS URL.",
        "ask_ping": "Send a public IP or domain for a short Ping test.",
        "working": "⏳ Secure analysis in progress...",
        "invalid": "Input not recognized. Send a public IP, domain or HTTP/HTTPS URL.",
        "error": "⚠️ Lookup failed: {error}",
        "not_allowed": "⛔ Your access to this bot is restricted.",
        "owner_only": "⛔ This area is for authorized owners and staff only.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nControl center ready.\nSelect an administrative action.",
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
        "main": "🛰 <b>VEXORA</b>  <code>CONTROL DECK</code>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nپنل آماده است؛ یک Tool انتخاب کن یا IP / Domain / URL بفرست.",
        "ask_ip": "Send a public IP / آدرس IP عمومی را بفرست.",
        "ask_domain": "Send a domain مثل example.com",
        "ask_url": "Send an HTTP/HTTPS link.",
        "ask_ping": "Send public IP / Domain برای Ping Test.",
        "working": "⏳ Analyzing safely... در حال بررسی",
        "invalid": "Input نامعتبر است؛ IP عمومی، Domain یا URL بفرست.",
        "error": "⚠️ Error / خطا: {error}",
        "not_allowed": "⛔ دسترسی حساب شما به ربات محدود شده است.",
        "owner_only": "⛔ Owner / Admin access required.",
        "owner_title": "👑 <b>VEXORA</b>  <code>OWNER CONSOLE</code>\n<code>PRIVILEGED ACCESS • AUDIT ACTIVE</code>\n\nپنل مدیریت آماده است؛ یک Admin Action انتخاب کن.",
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


def language_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🇮🇷 فارسی", callback_data="lang:fa", style="primary")
    builder.button(text="🇬🇧 English", callback_data="lang:en", style="success")
    builder.button(text="🌐 FA + EN", callback_data="lang:mix", style="primary")
    builder.adjust(3)
    return builder.as_markup()


def main_keyboard(is_staff: bool = False):
    builder = InlineKeyboardBuilder()
    builder.button(text="🌐 IP INTELLIGENCE", callback_data="tool:ip", style="primary")
    builder.button(text="🧬 DOMAIN INTEL", callback_data="tool:domain", style="success")
    builder.button(text="🔗 URL TRACE", callback_data="tool:url", style="primary")
    builder.button(text="📡 PING TEST", callback_data="tool:ping", style="success")
    builder.button(text="🌍 LANGUAGE", callback_data="tool:language", style="primary")
    if is_staff:
        builder.button(text="👑 OWNER CONSOLE", callback_data="owner:panel", style="primary")
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def owner_keyboard(is_owner: bool):
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 OVERVIEW", callback_data="owner:stats", style="primary")
    builder.button(text="👥 RECENT USERS", callback_data="owner:users", style="primary")
    builder.button(text="🛡 STAFF LIST", callback_data="owner:staff", style="primary")
    builder.button(text="🚫 BAN USER", callback_data="mod:ban", style="danger")
    builder.button(text="🔇 MUTE USER", callback_data="mod:mute", style="danger")
    builder.button(text="👢 KICK FROM BOT", callback_data="mod:kick", style="danger")
    builder.button(text="♻️ UNBAN", callback_data="mod:unban", style="success")
    builder.button(text="🔊 UNMUTE", callback_data="mod:unmute", style="success")
    builder.button(text="🧾 AUDIT LOG", callback_data="owner:logs", style="primary")
    if is_owner:
        builder.button(text="🛡 GRANT ADMIN", callback_data="mod:add_admin", style="success")
        builder.button(text="🧹 REVOKE ADMIN", callback_data="mod:remove_admin", style="danger")
    builder.button(text="⬅️ MAIN MENU", callback_data="tool:home", style="primary")
    builder.adjust(2, 2, 2, 2, 2, 2, 1)
    return builder.as_markup()
