from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup


# Button labels are kept in one place so handlers and keyboards cannot drift apart.
MAIN_LABELS = {
    "lookup": "🌐 LOOKUP",
    "connectivity": "📡 CONNECTIVITY",
    "security": "🛡 WEB SECURITY",
    "utilities": "🧰 UTILITIES",
    "language": "🌍 LANGUAGE",
    "help": "📘 HELP",
    "owner": "👑 OWNER CONSOLE",
    "home": "🏠 MAIN MENU",
    "my_ip": "🌍 MY IP",
}

LOOKUP_LABELS = {
    "ip": "🌐 IP INTELLIGENCE",
    "domain": "🧬 DOMAIN DNS",
    "url": "🔗 URL INSPECTOR",
    "rdap": "📇 WHOIS / RDAP",
}

CONNECTIVITY_LABELS = {
    "ping": "📡 PING TEST",
    "reverse": "↩️ REVERSE DNS",
    "status": "🟢 WEBSITE STATUS",
}

SECURITY_LABELS = {
    "headers": "🛡 SECURITY HEADERS",
    "tls": "🔐 TLS CERTIFICATE",
    "mail": "📧 MAIL DNS AUDIT",
}

LANGUAGE_LABELS = {
    "fa": "🇮🇷 فارسی",
    "en": "🇬🇧 English",
    "mix": "🌐 FA + EN",
}

OWNER_LABELS = {
    "stats": "📊 OVERVIEW",
    "users": "👥 RECENT USERS",
    "staff": "🛡 STAFF DIRECTORY",
    "logs": "🧾 AUDIT LOG",
    "ban": "🚫 BAN USER",
    "mute": "🔇 MUTE USER",
    "kick": "👢 KICK FROM BOT",
    "unban": "♻️ UNBAN",
    "unmute": "🔊 UNMUTE",
    "add_admin": "🛡 GRANT ADMIN",
    "remove_admin": "🧹 REVOKE ADMIN",
}


TEXT = {
    "fa": {
        "welcome": "به <b>VEXORA</b> خوش آمدی.\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nماژول موردنظرت را از منوی پایین انتخاب کن. هر بخش ابزارهای خودش را دارد.",
        "main": "🛰 <b>VEXORA CONTROL DECK</b>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nیک دسته‌بندی را انتخاب کن. ابزارها مرتب و جداگانه داخل هر بخش قرار دارند.",
        "lookup_menu": "🌐 <b>LOOKUP CENTER</b>\nبررسی اطلاعات عمومی IP، دامنه و لینک.",
        "connectivity_menu": "📡 <b>CONNECTIVITY LAB</b>\nتست اتصال و بررسی DNS عمومی.",
        "security_menu": "🛡 <b>WEB SECURITY</b>\nبررسی پیکربندی‌های امنیتی قابل مشاهده از اینترنت.",
        "utilities_menu": "🧰 <b>UTILITIES</b>\nزبان، راهنما و اطلاعات ربات.",
        "choose_language": "زبان پنل را انتخاب کن.",
        "ask_ip": "آدرس IP عمومی را بفرست.",
        "ask_domain": "نام دامنه را بفرست؛ مثلاً example.com",
        "ask_url": "آدرس وب‌سایت یا لینک HTTP/HTTPS را بفرست.",
        "ask_ping": "یک IP عمومی یا دامنه برای Ping بفرست.",
        "ask_rdap": "دامنه را برای دریافت اطلاعات ثبت عمومی (RDAP) بفرست.",
        "ask_reverse": "یک IP عمومی برای Reverse DNS بفرست.",
        "ask_status": "آدرس وب‌سایت را برای بررسی وضعیت و زمان پاسخ بفرست.",
        "ask_headers": "دامنه یا لینک HTTPS را برای بررسی هدرهای امنیتی بفرست.",
        "ask_tls": "نام دامنه را برای بررسی گواهی TLS بفرست.",
        "ask_mail": "دامنه را برای بررسی رکوردهای ایمیل SPF، DMARC و MX بفرست.",
        "invalid": "ورودی معتبر نیست. لطفاً IP عمومی، دامنه یا URL صحیح بفرست.",
        "error": "⚠️ انجام بررسی ممکن نشد: {error}",
        "owner_only": "⛔ این بخش فقط برای مالک یا مدیر مجاز است.",
        "owner_title": "👑 <b>VEXORA OWNER CONSOLE</b>\n<code>ADMINISTRATION • AUDIT LOGGING</code>\n\nبخش مدیریتی موردنظرت را از منوی پایین انتخاب کن.",
        "admin_prompt": "شناسه عددی تلگرام کاربر را بفرست.\nبرای Mute: <code>USER_ID 2h reason</code> یا <code>USER_ID 1d reason</code>\nبرای بقیه عملیات: <code>USER_ID reason</code>",
        "bad_user_id": "شناسه کاربر معتبر نیست؛ فقط عدد تلگرام را بفرست.",
        "staff_protected": "این کاربر مالک یا مدیر است؛ تغییر دسترسی او مجاز نیست.",
        "done": "✅ عملیات <b>{action}</b> برای <code>{user_id}</code> ثبت شد.",
        "not_restricted": "برای این کاربر محدودیتی ثبت نشده است.",
        "admin_granted": "✅ دسترسی مدیر داده شد: <code>{user_id}</code>",
        "admin_removed": "✅ دسترسی مدیر برداشته شد: <code>{user_id}</code>",
        "help": "📘 <b>راهنمای VEXORA</b>\n\n🌍 My IP: نمایش IP عمومی اتصال خودت با درخواست مستقیم.\n🌐 Lookup: اطلاعات عمومی IP، رکوردهای DNS، اطلاعات ثبت دامنه و بررسی URL.\n📡 Connectivity: Ping و Reverse DNS و وضعیت وب‌سایت.\n🛡 Security: هدرهای امنیتی، گواهی TLS و رکوردهای ایمیل.\n\nفقط داده‌های عمومی و بررسی‌های غیرفعال ارائه می‌شوند؛ اسکن پورت، اکسپلویت یا دسترسی به شبکه خصوصی وجود ندارد.",
        "about": "🛰 <b>VEXORA</b>\nNetwork Intelligence & Safe Diagnostics\n\nساخته‌شده برای بررسی اطلاعات عمومی شبکه و سلامت سرویس‌ها.\nنسخه: 0.2",
        "rdap_privacy": "اطلاعات تماس اشخاص از پاسخ RDAP نمایش داده نمی‌شود.",
    },
    "en": {
        "welcome": "Welcome to <b>VEXORA</b>.\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nChoose a category from the menu below. Each section has its own focused tools.",
        "main": "🛰 <b>VEXORA CONTROL DECK</b>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nChoose a category. Tools are grouped into clear sections.",
        "lookup_menu": "🌐 <b>LOOKUP CENTER</b>\nPublic IP, domain and URL intelligence.",
        "connectivity_menu": "📡 <b>CONNECTIVITY LAB</b>\nConnectivity tests and public DNS checks.",
        "security_menu": "🛡 <b>WEB SECURITY</b>\nReview security settings visible from the public internet.",
        "utilities_menu": "🧰 <b>UTILITIES</b>\nLanguage, help and bot information.",
        "choose_language": "Choose your interface language.",
        "ask_ip": "Send a public IP address.",
        "ask_domain": "Send a domain name, for example example.com",
        "ask_url": "Send a website address or HTTP/HTTPS URL.",
        "ask_ping": "Send a public IP or domain for Ping.",
        "ask_rdap": "Send a domain for public registration data (RDAP).",
        "ask_reverse": "Send a public IP address for Reverse DNS.",
        "ask_status": "Send a website address to check status and response time.",
        "ask_headers": "Send a domain or HTTPS URL for a security header review.",
        "ask_tls": "Send a domain name to inspect its TLS certificate.",
        "ask_mail": "Send a domain to review SPF, DMARC and MX records.",
        "invalid": "Invalid input. Send a public IP, domain or valid URL.",
        "error": "⚠️ The check could not be completed: {error}",
        "owner_only": "⛔ This area is for authorized owners and staff only.",
        "owner_title": "👑 <b>VEXORA OWNER CONSOLE</b>\n<code>ADMINISTRATION • AUDIT LOGGING</code>\n\nChoose an administration section from the menu below.",
        "admin_prompt": "Send the user's numeric Telegram ID.\nFor Mute: <code>USER_ID 2h reason</code> or <code>USER_ID 1d reason</code>\nOther actions: <code>USER_ID reason</code>",
        "bad_user_id": "Invalid user ID. Send a numeric Telegram ID.",
        "staff_protected": "This user is an owner or staff member. Access changes are blocked.",
        "done": "✅ <b>{action}</b> applied to <code>{user_id}</code>.",
        "not_restricted": "No active restriction was found for this user.",
        "admin_granted": "✅ Admin access granted to <code>{user_id}</code>",
        "admin_removed": "✅ Admin access removed from <code>{user_id}</code>",
        "help": "📘 <b>VEXORA guide</b>\n\n🌍 My IP: explicitly check the public IP of your current network.\n🌐 Lookup: public IP intelligence, DNS records, domain registration data and URL inspection.\n📡 Connectivity: Ping, Reverse DNS and website status.\n🛡 Security: security headers, TLS certificate and mail DNS records.\n\nOnly public data and passive checks are provided. No port scanning, exploit checks or private-network access.",
        "about": "🛰 <b>VEXORA</b>\nNetwork Intelligence & Safe Diagnostics\n\nBuilt for public network information and service health checks.\nVersion: 0.2",
        "rdap_privacy": "Personal contact details are excluded from RDAP output.",
    },
    "mix": {
        "welcome": "به <b>VEXORA</b> خوش آمدی 👋\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nیک Category از منوی پایین انتخاب کن؛ ابزارها مرتب و جدا هستند.",
        "main": "🛰 <b>VEXORA CONTROL DECK</b>\n<code>NETWORK INTELLIGENCE • SECURE DIAGNOSTICS</code>\n\nیک Category انتخاب کن و ابزار موردنظرت را باز کن.",
        "lookup_menu": "🌐 <b>LOOKUP CENTER</b>\nIP، Domain و URL intelligence.",
        "connectivity_menu": "📡 <b>CONNECTIVITY LAB</b>\nتست اتصال و DNS عمومی.",
        "security_menu": "🛡 <b>WEB SECURITY</b>\nبررسی تنظیمات امنیتی سرویس‌های عمومی.",
        "utilities_menu": "🧰 <b>UTILITIES</b>\nLanguage، راهنما و اطلاعات ربات.",
        "choose_language": "Choose language / زبان پنل را انتخاب کن.",
        "ask_ip": "Send public IP / آدرس IP عمومی را بفرست.",
        "ask_domain": "Send domain مثل example.com",
        "ask_url": "Send website URL / آدرس وب‌سایت را بفرست.",
        "ask_ping": "Send public IP یا Domain برای Ping Test.",
        "ask_rdap": "Send domain برای اطلاعات عمومی RDAP.",
        "ask_reverse": "Send public IP برای Reverse DNS.",
        "ask_status": "Send website برای بررسی Status و Response Time.",
        "ask_headers": "Send domain یا HTTPS URL برای Security Headers.",
        "ask_tls": "Send domain برای TLS Certificate Check.",
        "ask_mail": "Send domain برای SPF / DMARC / MX Audit.",
        "invalid": "Input نامعتبر است؛ IP عمومی، Domain یا URL صحیح بفرست.",
        "error": "⚠️ Check failed / خطا: {error}",
        "owner_only": "⛔ Owner / Admin access required.",
        "owner_title": "👑 <b>VEXORA OWNER CONSOLE</b>\n<code>ADMINISTRATION • AUDIT LOGGING</code>\n\nیک Admin Section از منوی پایین انتخاب کن.",
        "admin_prompt": "Numeric Telegram user ID را بفرست.\nبرای Mute: <code>USER_ID 2h reason</code>\nبرای بقیه: <code>USER_ID reason</code>",
        "bad_user_id": "Invalid Telegram ID؛ فقط عدد بفرست.",
        "staff_protected": "این حساب Owner / Staff است و تغییر دسترسی آن مجاز نیست.",
        "done": "✅ <b>{action}</b> applied to <code>{user_id}</code>.",
        "not_restricted": "No active restriction / محدودیتی پیدا نشد.",
        "admin_granted": "✅ Admin access granted: <code>{user_id}</code>",
        "admin_removed": "✅ Admin access removed: <code>{user_id}</code>",
        "help": "📘 <b>VEXORA Guide</b>\n\n🌍 My IP: نمایش IP عمومی اتصال فعلی با درخواست مستقیم.\n🌐 Lookup: IP، DNS، RDAP و URL.\n📡 Connectivity: Ping، Reverse DNS و Website Status.\n🛡 Security: Security Headers، TLS و Mail DNS Audit.\n\nPassive public checks only؛ بدون Port Scan یا Exploit.",
        "about": "🛰 <b>VEXORA</b>\nNetwork Intelligence & Safe Diagnostics\nVersion: 0.2",
        "rdap_privacy": "اطلاعات تماس شخصی از RDAP نمایش داده نمی‌شود.",
    },
}


def tr(language: str, key: str, **kwargs) -> str:
    language = language if language in TEXT else "mix"
    return TEXT[language][key].format(**kwargs)


def _button(text: str, style: str = "primary") -> KeyboardButton:
    return KeyboardButton(text=text, style=style)


def _reply_keyboard(rows: list[list[KeyboardButton]], placeholder: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        is_persistent=True,
        one_time_keyboard=False,
        input_field_placeholder=placeholder,
    )


def main_keyboard(is_staff: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [_button(MAIN_LABELS["lookup"], "success"), _button(MAIN_LABELS["connectivity"], "primary")],
        [_button(MAIN_LABELS["security"], "success"), _button(MAIN_LABELS["utilities"], "primary")],
        [_button(MAIN_LABELS["my_ip"], "success"), _button(MAIN_LABELS["language"], "primary")],
        [_button(MAIN_LABELS["help"], "primary")],
    ]
    if is_staff:
        rows.append([_button(MAIN_LABELS["owner"], "success")])
    return _reply_keyboard(rows, "Choose a VEXORA category…")


def category_keyboard(category: str) -> ReplyKeyboardMarkup:
    catalog = {
        "lookup": list(LOOKUP_LABELS.values()),
        "connectivity": list(CONNECTIVITY_LABELS.values()),
        "security": list(SECURITY_LABELS.values()),
        "utilities": [MAIN_LABELS["language"], MAIN_LABELS["help"], "ℹ️ ABOUT"],
    }
    if category not in catalog:
        category = "utilities"
    items = catalog[category]
    rows = []
    for index in range(0, len(items), 2):
        row = [_button(items[index], "success" if index == 0 else "primary")]
        if index + 1 < len(items):
            row.append(_button(items[index + 1], "primary"))
        rows.append(row)
    rows.append([_button(MAIN_LABELS["home"], "primary")])
    return _reply_keyboard(rows, f"{category.title()} tools")


def language_keyboard() -> ReplyKeyboardMarkup:
    return _reply_keyboard(
        [[
            _button(LANGUAGE_LABELS["fa"], "success"),
            _button(LANGUAGE_LABELS["en"], "primary"),
            _button(LANGUAGE_LABELS["mix"], "primary"),
        ], [_button(MAIN_LABELS["home"], "primary")]],
        "Choose language",
    )


def owner_keyboard(is_owner: bool) -> ReplyKeyboardMarkup:
    labels = [
        [OWNER_LABELS["stats"], OWNER_LABELS["users"]],
        [OWNER_LABELS["staff"], OWNER_LABELS["logs"]],
        [OWNER_LABELS["ban"], OWNER_LABELS["mute"]],
        [OWNER_LABELS["kick"], OWNER_LABELS["unban"]],
        [OWNER_LABELS["unmute"]],
    ]
    if is_owner:
        labels.append([OWNER_LABELS["add_admin"], OWNER_LABELS["remove_admin"]])
    rows = [
        [_button(label, "danger" if label in {OWNER_LABELS["ban"], OWNER_LABELS["mute"], OWNER_LABELS["kick"], OWNER_LABELS["remove_admin"]} else "success" if label in {OWNER_LABELS["stats"], OWNER_LABELS["unban"], OWNER_LABELS["unmute"], OWNER_LABELS["add_admin"]} else "primary") for label in row]
        for row in labels
    ]
    rows.append([_button(MAIN_LABELS["home"], "primary")])
    return _reply_keyboard(rows, "VEXORA owner controls")


# Group menus are inline and appear only after a command or explicit bot mention.
GROUP_CATEGORIES = {
    "lookup": ("🌐 LOOKUP CENTER", "lookup_menu", [
        ("🌐 IP INTELLIGENCE", "ip"),
        ("🧬 DOMAIN DNS", "domain"),
        ("🔗 URL INSPECTOR", "url"),
        ("📇 WHOIS / RDAP", "rdap"),
    ]),
    "connectivity": ("📡 CONNECTIVITY LAB", "connectivity_menu", [
        ("📡 PING TEST", "ping"),
        ("↩️ REVERSE DNS", "reverse"),
        ("🟢 WEBSITE STATUS", "status"),
    ]),
    "security": ("🛡 WEB SECURITY", "security_menu", [
        ("🛡 SECURITY HEADERS", "headers"),
        ("🔐 TLS CERTIFICATE", "tls"),
        ("📧 MAIL DNS AUDIT", "mail"),
    ]),
    "utilities": ("🧰 UTILITIES", "utilities_menu", [
        ("🌍 LANGUAGE", "language"),
        ("📘 HELP", "help"),
        ("ℹ️ ABOUT", "about"),
    ]),
}


def group_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🌐 LOOKUP", callback_data="gcat:lookup"),
            InlineKeyboardButton(text="📡 CONNECTIVITY", callback_data="gcat:connectivity"),
        ],
        [
            InlineKeyboardButton(text="🛡 WEB SECURITY", callback_data="gcat:security"),
            InlineKeyboardButton(text="🧰 UTILITIES", callback_data="gcat:utilities"),
        ],
    ])


def group_language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🇮🇷 فارسی", callback_data="glang:fa"),
            InlineKeyboardButton(text="🇬🇧 English", callback_data="glang:en"),
            InlineKeyboardButton(text="🌐 FA + EN", callback_data="glang:mix"),
        ],
        [InlineKeyboardButton(text="🏠 MAIN MENU", callback_data="gmenu:home")],
    ])


def group_category_keyboard(category: str) -> InlineKeyboardMarkup:
    if category not in GROUP_CATEGORIES:
        category = "utilities"
    _title, _text_key, items = GROUP_CATEGORIES[category]
    rows = []
    for index in range(0, len(items), 2):
        row = [
            InlineKeyboardButton(
                text=items[index][0],
                callback_data=f"gtool:{items[index][1]}",
            )
        ]
        if index + 1 < len(items):
            row.append(InlineKeyboardButton(
                text=items[index + 1][0],
                callback_data=f"gtool:{items[index + 1][1]}",
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🏠 MAIN MENU", callback_data="gmenu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
