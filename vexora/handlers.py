from __future__ import annotations

import asyncio
import html
import logging
import re
import time
from datetime import datetime, timezone

from aiogram import BaseMiddleware, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from vexora.db import Database
from vexora.security import classify_target, parse_duration
from vexora.services import (
    domain_lookup,
    ip_lookup,
    mail_dns_audit,
    ping_test,
    reverse_dns_lookup,
    security_headers_check,
    tls_certificate_check,
    url_trace,
    website_status_check,
    whois_lookup,
)
from vexora.ui import (
    CONNECTIVITY_LABELS,
    LANGUAGE_LABELS,
    LOOKUP_LABELS,
    MAIN_LABELS,
    OWNER_LABELS,
    SECURITY_LABELS,
    category_keyboard,
    group_category_keyboard,
    group_language_keyboard,
    group_main_keyboard,
    language_keyboard,
    main_keyboard,
    owner_keyboard,
    tr,
)
from vexora.ip_capture import IPCapture

log = logging.getLogger("vexora.handlers")
_LAST_LOOKUP_AT: dict[int, float] = {}
_LOOKUP_COOLDOWN_SECONDS = 2.0
_LOOKUP_SEMAPHORE = asyncio.Semaphore(8)


class TargetFlow(StatesGroup):
    wait_target = State()


class AdminFlow(StatesGroup):
    wait_target = State()


def _safe(value) -> str:
    return html.escape(str(value if value not in (None, "") else "Unknown"))


def _yes_no(value) -> str:
    if value is None:
        return "Not reported"
    return "Yes" if value else "No"


def _format_timestamp(value: float | None) -> str:
    if value is None:
        return "Permanent"
    return datetime.fromtimestamp(value, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _owner_start_notification(user, registered_users: int) -> str:
    full_name = " ".join(
        part for part in (user.first_name, getattr(user, "last_name", None)) if part
    ).strip() or "Unknown"
    username = f"@{user.username}" if user.username else "Not set"
    joined_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return (
        "🆕 <b>NEW USER STARTED VEXORA</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>Name:</b> <a href=\"tg://user?id={user.id}\">{_safe(full_name)}</a>\n"
        f"🔗 <b>Username:</b> <code>{_safe(username)}</code>\n"
        f"🆔 <b>Telegram ID:</b> <code>{user.id}</code>\n"
        f"🕒 <b>First start:</b> <code>{joined_at}</code>\n"
        f"👥 <b>Total registered users:</b> <code>{registered_users}</code>"
    )


async def _is_staff(db: Database, user_id: int) -> bool:
    return await db.get_role(user_id) in {"owner", "admin"}


def _is_group(message: Message) -> bool:
    return message.chat.type in {ChatType.GROUP, ChatType.SUPERGROUP}


def _is_bot_mentioned(text: str, username: str | None) -> bool:
    if not username:
        return False
    pattern = rf"(?<![A-Za-z0-9_])@{re.escape(username)}(?![A-Za-z0-9_])"
    return re.search(pattern, text or "", re.IGNORECASE) is not None


def _main_menu_markup(message: Message, is_staff: bool = False):
    return group_main_keyboard() if _is_group(message) else main_keyboard(is_staff)


def _category_menu_markup(message: Message, category: str):
    return group_category_keyboard(category) if _is_group(message) else category_keyboard(category)


async def _lookup_cooldown(message: Message) -> bool:
    now = time.monotonic()
    previous = _LAST_LOOKUP_AT.get(message.from_user.id, 0.0)
    if now - previous < _LOOKUP_COOLDOWN_SECONDS:
        await message.answer("⏳ Please wait a moment before starting another network check.")
        return True
    _LAST_LOOKUP_AT[message.from_user.id] = now
    if len(_LAST_LOOKUP_AT) > 10_000:
        cutoff = now - 300
        for user_id, timestamp in list(_LAST_LOOKUP_AT.items()):
            if timestamp < cutoff:
                _LAST_LOOKUP_AT.pop(user_id, None)
    return False


class RestrictionMiddleware(BaseMiddleware):
    def __init__(self, db: Database):
        self.db = db

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        chat = data.get("event_chat")
        if user and chat and chat.type == ChatType.PRIVATE and isinstance(event, Message):
            restriction = await self.db.get_restriction(user.id)
            if restriction:
                if restriction["action"] in {"ban", "kick"}:
                    await event.answer(
                        "⛔ Access to VEXORA has been revoked. Contact the bot owner if you believe this is an error."
                    )
                    return None
                if restriction["action"] == "mute":
                    return None
        return await handler(event, data)


CATEGORY_INFO = {
    MAIN_LABELS["lookup"]: ("lookup_menu", "lookup"),
    MAIN_LABELS["connectivity"]: ("connectivity_menu", "connectivity"),
    MAIN_LABELS["security"]: ("security_menu", "security"),
    MAIN_LABELS["utilities"]: ("utilities_menu", "utilities"),
}

TOOL_ACTIONS = {
    LOOKUP_LABELS["ip"]: ("ip", "ask_ip", "lookup"),
    LOOKUP_LABELS["domain"]: ("domain", "ask_domain", "lookup"),
    LOOKUP_LABELS["url"]: ("url", "ask_url", "lookup"),
    LOOKUP_LABELS["rdap"]: ("rdap", "ask_rdap", "lookup"),
    CONNECTIVITY_LABELS["ping"]: ("ping", "ask_ping", "connectivity"),
    CONNECTIVITY_LABELS["reverse"]: ("reverse", "ask_reverse", "connectivity"),
    CONNECTIVITY_LABELS["status"]: ("status", "ask_status", "connectivity"),
    SECURITY_LABELS["headers"]: ("headers", "ask_headers", "security"),
    SECURITY_LABELS["tls"]: ("tls", "ask_tls", "security"),
    SECURITY_LABELS["mail"]: ("mail", "ask_mail", "security"),
}

OWNER_ACTIONS = {
    OWNER_LABELS["stats"]: "stats",
    OWNER_LABELS["users"]: "users",
    OWNER_LABELS["staff"]: "staff",
    OWNER_LABELS["logs"]: "logs",
    OWNER_LABELS["ban"]: "ban",
    OWNER_LABELS["mute"]: "mute",
    OWNER_LABELS["kick"]: "kick",
    OWNER_LABELS["unban"]: "unban",
    OWNER_LABELS["unmute"]: "unmute",
    OWNER_LABELS["add_admin"]: "add_admin",
    OWNER_LABELS["remove_admin"]: "remove_admin",
}

ALL_MENU_BUTTONS = (
    set(MAIN_LABELS.values())
    | set(LOOKUP_LABELS.values())
    | set(CONNECTIVITY_LABELS.values())
    | set(SECURITY_LABELS.values())
    | set(LANGUAGE_LABELS.values())
    | set(OWNER_LABELS.values())
    | {"ℹ️ ABOUT"}
)


GROUP_TOOL_ACTIONS = {
    "ip": ("ip", "ask_ip", "lookup"),
    "domain": ("domain", "ask_domain", "lookup"),
    "url": ("url", "ask_url", "lookup"),
    "rdap": ("rdap", "ask_rdap", "lookup"),
    "ping": ("ping", "ask_ping", "connectivity"),
    "reverse": ("reverse", "ask_reverse", "connectivity"),
    "status": ("status", "ask_status", "connectivity"),
    "headers": ("headers", "ask_headers", "security"),
    "tls": ("tls", "ask_tls", "security"),
    "mail": ("mail", "ask_mail", "security"),
}


def _loading_text(frame: int, elapsed: int) -> str:
    spinner = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")[frame % 10]
    return (
        "🛰 <b>VEXORA ENGINE</b>\n"
        "<code>NETWORK INTELLIGENCE</code>\n\n"
        f"<b>{spinner} ANALYZING TARGET</b>\n"
        f"<code>ELAPSED {elapsed:02d}s • LIVE</code>\n\n"
        "<i>Fetching public data and preparing your report…</i>"
    )


async def _animate_loading(status: Message) -> None:
    started = time.monotonic()
    frame = 0
    while True:
        await asyncio.sleep(1.1)
        frame += 1
        elapsed = int(time.monotonic() - started)
        try:
            await status.edit_text(_loading_text(frame, elapsed), disable_web_page_preview=True)
        except Exception as exc:
            log.debug("Loading animation stopped: %s", type(exc).__name__)
            return


async def _perform_lookup(
    message: Message,
    target: str,
    db: Database,
    kind: str | None = None,
    reply_markup=None,
) -> None:
    if await _lookup_cooldown(message):
        return

    detected = kind or classify_target(target)
    language = await db.get_language(message.from_user.id)
    staff = await _is_staff(db, message.from_user.id)
    markup = reply_markup or _main_menu_markup(message, staff)

    # Never leave a user with an endless loading message while waiting for capacity.
    try:
        await asyncio.wait_for(_LOOKUP_SEMAPHORE.acquire(), timeout=1.25)
    except asyncio.TimeoutError:
        await message.answer(
            "⚠️ <b>VEXORA is busy</b>\nAnother batch of checks is running. Please retry in a few seconds.",
            reply_markup=markup,
        )
        return

    loader: asyncio.Task | None = None
    status: Message | None = None
    output = ""
    try:
        status = await message.answer(
            _loading_text(0, 0),
            reply_markup=markup,
            disable_web_page_preview=True,
        )
        loader = asyncio.create_task(_animate_loading(status))

        try:
            async with asyncio.timeout(18):
                if detected == "ip":
                    result = await ip_lookup(target)
                    lines = [
                        "🌐 <b>VEXORA • IP INTELLIGENCE</b>",
                        f"📍 <b>IP:</b> <code>{_safe(result['ip'])}</code> ({_safe(result['version'])})",
                        f"🌍 <b>Location:</b> {_safe(result['city'])}, {_safe(result['region'])}, {_safe(result['country'])}",
                        f"🧭 <b>Continent:</b> {_safe(result['continent'])}",
                        f"🕒 <b>Timezone:</b> {_safe(result['timezone'])}",
                        f"🏢 <b>ISP:</b> {_safe(result['isp'])}",
                        f"🏷 <b>Organization:</b> {_safe(result['org'])}",
                        f"🔢 <b>ASN:</b> {_safe(result['asn'])}",
                        "",
                        "<b>Provider-reported indicators:</b>",
                        f"VPN: {_yes_no(result['vpn'])}  •  Proxy: {_yes_no(result['proxy'])}",
                        f"Tor: {_yes_no(result['tor'])}  •  Hosting: {_yes_no(result['hosting'])}",
                        "",
                        "<i>Geolocation is approximate and provider-dependent.</i>",
                    ]
                    if result.get("latitude") is not None and result.get("longitude") is not None:
                        lines.insert(4, f"🗺 <b>Coordinates:</b> <code>{_safe(result['latitude'])}, {_safe(result['longitude'])}</code>")
                    output = "\n".join(lines)
        
                elif detected == "domain":
                    domain = target.strip()
                    result = await domain_lookup(domain)
                    lines = [f"🧬 <b>VEXORA • DOMAIN DNS</b>", f"🎯 <code>{_safe(domain)}</code>"]
                    for record_type, values in result.items():
                        lines.append(f"\n<b>{_safe(record_type)}</b>")
                        if values:
                            lines.extend(f"• <code>{_safe(value[:130])}</code>" for value in values[:3])
                        else:
                            lines.append("• Not found")
                    output = "\n".join(lines)
        
                elif detected == "url":
                    result = await url_trace(target)
                    lines = [
                        "🔗 <b>VEXORA • URL INSPECTOR</b>",
                        f"✅ <b>HTTP:</b> <code>{_safe(result['status'])}</code>",
                        f"🏁 <b>Final URL:</b> <code>{_safe(result['final_url'])}</code>",
                        f"📄 <b>Page title:</b> {_safe(result['title'])}",
                        f"📦 <b>Content-Type:</b> {_safe(result['content_type'])}",
                        f"🖥 <b>Server:</b> {_safe(result['server'])}",
                        f"↪️ <b>Redirects:</b> {max(0, len(result['chain']) - 1)}",
                        f"⚡ <b>Response time:</b> {_safe(result['elapsed_ms'])} ms",
                        "",
                        "<b>Redirect chain:</b>",
                    ]
                    for index, hop in enumerate(result["chain"], start=1):
                        lines.append(f"{index}. <code>{_safe(hop['status'])}</code> {_safe(hop['url'])}")
                    lines.append("\n<i>Only public HTTP/HTTPS destinations are requested; private and reserved destinations are blocked.</i>")
                    output = "\n".join(lines)
        
                elif detected == "ping":
                    result = await ping_test(target)
                    output = (
                        "📡 <b>VEXORA • PING TEST</b>\n"
                        f"🎯 <b>Target:</b> <code>{_safe(result['target'])}</code>\n"
                        f"🌐 <b>Resolved IP:</b> <code>{_safe(result['resolved_ip'])}</code>\n"
                        f"📉 <b>Packet loss:</b> {_safe(result['packet_loss'])}\n"
                        f"⚡ <b>Min / Avg / Max:</b> <code>{_safe(result['min_ms'])} / {_safe(result['avg_ms'])} / {_safe(result['max_ms'])}</code> ms\n"
                        "📍 <b>Probe:</b> VEXORA server region\n"
                        "<i>One probe location; not a global measurement network.</i>"
                    )
        
                elif detected == "rdap":
                    result = await whois_lookup(target)
                    events = result["events"]
                    lines = [
                        "📇 <b>VEXORA • DOMAIN RDAP</b>",
                        f"🌐 <b>Domain:</b> <code>{_safe(result['domain'])}</code>",
                        f"🆔 <b>Registry handle:</b> <code>{_safe(result['handle'])}</code>",
                        f"🔐 <b>DNSSEC delegation:</b> {_yes_no(result['dnssec'])}",
                        "",
                        "<b>Registration dates:</b>",
                        f"• Registered: {_safe(events.get('registration'))}",
                        f"• Expires: {_safe(events.get('expiration'))}",
                        f"• Last changed: {_safe(events.get('last changed'))}",
                        "",
                        "<b>Domain status:</b>",
                    ]
                    lines.extend(f"• {_safe(item)}" for item in result["status"][:8] or ["Not reported"])
                    lines.append("\n<b>Name servers:</b>")
                    lines.extend(f"• <code>{_safe(item)}</code>" for item in result["nameservers"] or ["Not reported"])
                    lines.append("\n<i>Registrant contact details are not collected or displayed.</i>")
                    output = "\n".join(lines)
        
                elif detected == "reverse":
                    result = await reverse_dns_lookup(target)
                    lines = [
                        "↩️ <b>VEXORA • REVERSE DNS</b>",
                        f"🎯 <b>IP:</b> <code>{_safe(result['ip'])}</code>",
                        "",
                        "<b>PTR records:</b>",
                    ]
                    lines.extend(f"• <code>{_safe(name)}</code>" for name in result["ptr"] or ["No PTR record found"])
                    output = "\n".join(lines)
        
                elif detected == "status":
                    result = await website_status_check(target)
                    output = (
                        "🟢 <b>VEXORA • WEBSITE STATUS</b>\n"
                        f"🌐 <b>Final URL:</b> <code>{_safe(result['final_url'])}</code>\n"
                        f"📶 <b>HTTP status:</b> <code>{_safe(result['status'])}</code>\n"
                        f"⚡ <b>Response:</b> {_safe(result['elapsed_ms'])} ms\n"
                        f"↪️ <b>Redirects:</b> {_safe(result['redirects'])}\n"
                        f"📦 <b>Content-Type:</b> {_safe(result['content_type'])}\n"
                        f"🖥 <b>Server:</b> {_safe(result['server'])}\n"
                        f"📄 <b>Title:</b> {_safe(result['title'])}"
                    )
        
                elif detected == "headers":
                    result = await security_headers_check(target)
                    labels = {
                        "Strict-Transport-Security": "HSTS",
                        "Content-Security-Policy": "CSP",
                        "X-Content-Type-Options": "X-Content-Type-Options",
                        "X-Frame-Options": "X-Frame-Options",
                        "Referrer-Policy": "Referrer-Policy",
                        "Permissions-Policy": "Permissions-Policy",
                    }
                    lines = [
                        "🛡 <b>VEXORA • SECURITY HEADERS</b>",
                        f"🌐 <b>URL:</b> <code>{_safe(result['url'])}</code>",
                        f"📶 <b>HTTP:</b> <code>{_safe(result['status'])}</code>",
                        "",
                        "<b>Detected headers:</b>",
                    ]
                    for key, label in labels.items():
                        value = result["headers"].get(key)
                        if key == "Strict-Transport-Security" and not result["is_https"]:
                            detail = "N/A on HTTP"
                            icon = "ℹ️"
                        else:
                            detail = _safe(value[:160]) if value else "Not reported"
                            icon = "✅" if value else "⚪"
                        lines.append(f"{icon} <b>{label}:</b> {detail}")
                    lines.append(
                        "\n<i>This is a configuration snapshot, not a penetration test. Missing headers do not by themselves prove a vulnerability.</i>"
                    )
                    output = "\n".join(lines)
        
                elif detected == "tls":
                    result = await tls_certificate_check(target)
                    state_text = "✅ Valid now" if result["is_valid_now"] else "⚠️ Not currently valid"
                    output = (
                        "🔐 <b>VEXORA • TLS CERTIFICATE</b>\n"
                        f"🌐 <b>Domain:</b> <code>{_safe(result['domain'])}</code>\n"
                        f"📜 <b>Certificate:</b> {state_text}\n"
                        f"🏢 <b>Issuer:</b> {_safe(result['issuer'])}\n"
                        f"🧾 <b>Subject:</b> {_safe(result['subject'])}\n"
                        f"🗓 <b>Valid from:</b> {_safe(result['valid_from'])}\n"
                        f"⏳ <b>Valid until:</b> {_safe(result['valid_until'])}\n"
                        f"📆 <b>Days remaining:</b> {_safe(result['days_remaining'])}\n"
                        f"🔒 <b>Protocol:</b> {_safe(result['tls_version'])}\n"
                        f"⚙️ <b>Cipher:</b> {_safe(result['cipher'])}\n"
                        f"🧩 <b>SAN:</b> {_safe(', '.join(result['san'][:5]) or 'Not reported')}"
                    )
        
                elif detected == "mail":
                    result = await mail_dns_audit(target)
                    checks = result["checks"]
                    lines = [
                        "📧 <b>VEXORA • MAIL DNS AUDIT</b>",
                        f"🌐 <b>Domain:</b> <code>{_safe(result['domain'])}</code>",
                        "",
                        f"{'✅' if checks['MX'] else '⚪'} <b>MX:</b> {'Present' if checks['MX'] else 'Not found'}",
                        f"{'✅' if checks['SPF'] else '⚪'} <b>SPF:</b> {'Present' if checks['SPF'] else 'Not found'}",
                        f"{'✅' if checks['DMARC'] else '⚪'} <b>DMARC:</b> {'Present' if checks['DMARC'] else 'Not found'}",
                        "",
                        "<b>MX records:</b>",
                    ]
                    lines.extend(f"• <code>{_safe(item[:190])}</code>" for item in result["mx"][:5] or ["Not reported"])
                    lines.append("\n<b>SPF:</b>")
                    lines.extend(f"• <code>{_safe(item[:190])}</code>" for item in result["spf"][:3] or ["Not reported"])
                    lines.append("\n<b>DMARC:</b>")
                    lines.extend(f"• <code>{_safe(item[:190])}</code>" for item in result["dmarc"][:3] or ["Not reported"])
                    lines.append("\n<i>Record presence is not a full email security or deliverability assessment.</i>")
                    output = "\n".join(lines)
        
                else:
                    output = tr(language, "invalid")
        except asyncio.TimeoutError:
            output = (
                "⏱ <b>TIME LIMIT REACHED</b>\n"
                "The external service did not respond quickly enough. "
                "Please retry shortly."
            )
        except (ValueError, RuntimeError) as exc:
            output = tr(language, "error", error=_safe(str(exc)[:180]))
        except Exception as exc:
            log.warning("Lookup failed for tool %s (%s)", detected, type(exc).__name__)
            output = tr(
                language,
                "error",
                error="Temporary service error. Please try again later.",
            )
    finally:
        if loader is not None:
            loader.cancel()
            try:
                await loader
            except asyncio.CancelledError:
                pass
        _LOOKUP_SEMAPHORE.release()

    if not output:
        output = "⚠️ <b>Lookup could not be completed.</b>"
    if status is not None:
        try:
            await status.edit_text(output, disable_web_page_preview=True)
        except Exception as exc:
            log.warning("Could not update lookup message (%s)", type(exc).__name__)
            await message.answer(output, reply_markup=markup, disable_web_page_preview=True)


async def _show_owner_report(message: Message, db: Database, action: str, is_owner: bool) -> None:
    if action == "stats":
        stats = await db.counts()
        text = (
            "📊 <b>VEXORA SYSTEM OVERVIEW</b>\n\n"
            f"👥 Users: <code>{stats['users']}</code>\n"
            f"👑 Owners: <code>{stats['owners']}</code>\n"
            f"🛡 Admins: <code>{stats['admins']}</code>\n"
            f"🚫 Banned / kicked: <code>{stats['bans']}</code>\n"
            f"🔇 Muted: <code>{stats['mutes']}</code>"
        )
    elif action == "users":
        users = await db.recent_users(15)
        lines = ["👥 <b>RECENT USERS</b>"]
        if not users:
            lines.append("No users recorded yet.")
        for item in users:
            username = "@" + item["username"] if item["username"] else "no username"
            lines.append(
                f"• <code>{item['user_id']}</code> — {_safe(item['first_name'])} "
                f"({_safe(username)}) · {_safe(item['language'])}"
            )
        text = "\n".join(lines)
    elif action == "staff":
        staff = await db.staff_list()
        lines = ["🛡 <b>VEXORA STAFF DIRECTORY</b>"]
        if not staff:
            lines.append("No additional admins have been granted access.")
        for item in staff:
            username = "@" + item["username"] if item["username"] else "not linked yet"
            lines.append(f"• <code>{item['user_id']}</code> — {_safe(username)} · {_safe(item['first_name'] or 'Unknown')}")
        text = "\n".join(lines)
    else:
        entries = await db.audit_log(8)
        lines = ["🧾 <b>SECURITY AUDIT LOG</b>"]
        for item in entries:
            stamp = _format_timestamp(item["created_at"])
            lines.append(
                f"• <code>{item['actor_id']}</code> {_safe(item['action'])} "
                f"→ <code>{_safe(item['target_id'])}</code> · {_safe(stamp)}"
            )
            if item["details"]:
                lines.append(f"  <i>{_safe(item['details'][:120])}</i>")
        if len(lines) == 1:
            lines.append("No admin actions yet.")
        text = "\n".join(lines)
    await message.answer(text, reply_markup=owner_keyboard(is_owner), disable_web_page_preview=True)


def build_router(
    db: Database,
    owner_ids: frozenset[int],
    bot_username: str | None = None,
    ip_capture: IPCapture | None = None,
) -> Router:
    router = Router(name="vexora")

    async def send_my_ip_prompt(message: Message) -> None:
        if _is_group(message):
            await message.answer("🔒 For privacy, My IP is available only in the bot's private chat.")
            return
        if ip_capture is None or not ip_capture.enabled:
            await message.answer(
                "⚙️ <b>MY IP IS NOT CONFIGURED YET</b>\n"
                "The owner must add an HTTPS IP_CAPTURE_BASE_URL and reverse-proxy the VEXORA IP endpoint."
            )
            return
        url = ip_capture.create_url(message.from_user.id)
        if not url:
            await message.answer("⚠️ The My IP service is temporarily unavailable. Please try again.")
            return
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🌍 DETECT MY PUBLIC IP", url=url)
        ]])
        await message.answer(
            "🌍 <b>MY IP</b>\n"
            "Tap the button below. A blank redirect will open briefly, VEXORA will send the public IP "
            "of your current network to this private chat, and the link will return you to the bot.\n\n"
            "<i>The IP is not saved or sent to the owner. A VPN or proxy may change the result.</i>",
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    router.message.middleware(RestrictionMiddleware(db))
    router.callback_query.middleware(RestrictionMiddleware(db))

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext):
        await state.clear()
        user = message.from_user
        await db.save_user(user.id, user.username, user.first_name)
        is_first_start = await db.register_start(user.id)
        language = await db.get_language(user.id)
        staff = await _is_staff(db, user.id)
        welcome_text = tr(language, "main") if staff else tr(language, "welcome")
        if _is_group(message):
            welcome_text += (
                "\n\n👋 Call me with @VEXORAll_bot or /menu. "
                "The tools will open here without adding a keyboard to the chat."
            )
        await message.answer(
            welcome_text,
            reply_markup=_main_menu_markup(message, staff),
            disable_web_page_preview=True,
        )

        # Notify every configured owner once per unique Telegram account.
        if is_first_start:
            try:
                counts = await db.counts()
                notice = _owner_start_notification(user, counts["users"])
                for owner_id in owner_ids:
                    try:
                        await message.bot.send_message(
                            owner_id,
                            notice,
                            disable_web_page_preview=True,
                        )
                    except Exception as exc:
                        log.warning(
                            "Could not deliver new-user notification to owner %s (%s)",
                            owner_id,
                            type(exc).__name__,
                        )
            except Exception:
                log.exception("Failed to prepare owner notification for new user %s", user.id)

    @router.message(Command("id"))
    async def id_command(message: Message):
        await message.answer(
            f"🪪 Your Telegram ID: <code>{message.from_user.id}</code>",
            reply_markup=_main_menu_markup(message, await _is_staff(db, message.from_user.id)),
        )

    @router.message(Command("myip"))
    async def my_ip_command(message: Message):
        await send_my_ip_prompt(message)

    @router.message(Command("menu"))
    async def menu_command(message: Message, state: FSMContext):
        await state.clear()
        language = await db.get_language(message.from_user.id)
        if _is_group(message):
            await message.answer(
                tr(language, "main") + "\n\nChoose a VEXORA category below.",
                reply_markup=group_main_keyboard(),
            )
        else:
            await message.answer(
                tr(language, "main"),
                reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)),
            )

    @router.message(Command("help"))
    async def help_command(message: Message):
        language = await db.get_language(message.from_user.id)
        await message.answer(
            tr(language, "help"),
            reply_markup=_main_menu_markup(message, await _is_staff(db, message.from_user.id)),
            disable_web_page_preview=True,
        )

    @router.message(Command("cancel"))
    async def cancel_command(message: Message, state: FSMContext):
        await state.clear()
        language = await db.get_language(message.from_user.id)
        await message.answer(
            tr(language, "main"),
            reply_markup=_main_menu_markup(message, await _is_staff(db, message.from_user.id)),
        )

    @router.message(Command("owner"))
    async def owner_command(message: Message, state: FSMContext):
        await state.clear()
        role = await db.get_role(message.from_user.id)
        language = await db.get_language(message.from_user.id)
        if role not in {"owner", "admin"}:
            await message.answer(tr(language, "owner_only"))
            return
        if _is_group(message):
            await message.answer("🔒 For privacy, open the VEXORA owner console in the bot's private chat.")
            return
        await message.answer(
            tr(language, "owner_title"),
            reply_markup=owner_keyboard(role == "owner"),
        )

    @router.message(F.text.in_(ALL_MENU_BUTTONS))
    async def menu_action(message: Message, state: FSMContext):
        selected = (message.text or "").strip()
        if _is_group(message):
            # In groups, only explicit commands, mentions and inline callbacks open menus.
            return
        user_id = message.from_user.id
        await db.save_user(user_id, message.from_user.username, message.from_user.first_name)
        language = await db.get_language(user_id)
        role = await db.get_role(user_id)
        is_staff = role in {"owner", "admin"}
        is_owner = role == "owner"

        if selected == MAIN_LABELS["my_ip"]:
            await state.clear()
            await send_my_ip_prompt(message)
            return

        if selected == MAIN_LABELS["home"]:
            await state.clear()
            await message.answer(tr(language, "main"), reply_markup=_main_menu_markup(message, is_staff))
            return

        if selected in CATEGORY_INFO:
            await state.clear()
            text_key, category = CATEGORY_INFO[selected]
            await message.answer(
                tr(language, text_key),
                reply_markup=_category_menu_markup(message, category),
            )
            return

        if selected == MAIN_LABELS["language"]:
            await state.clear()
            await message.answer(tr(language, "choose_language"), reply_markup=language_keyboard())
            return

        if selected in LANGUAGE_LABELS.values():
            language = next(key for key, label in LANGUAGE_LABELS.items() if label == selected)
            await db.set_language(user_id, language)
            await state.clear()
            await message.answer(tr(language, "main"), reply_markup=_main_menu_markup(message, is_staff))
            return

        if selected == MAIN_LABELS["help"]:
            await state.clear()
            await message.answer(tr(language, "help"), reply_markup=_main_menu_markup(message, is_staff))
            return

        if selected == "ℹ️ ABOUT":
            await state.clear()
            await message.answer(tr(language, "about"), reply_markup=_category_menu_markup(message, "utilities"))
            return

        if selected in TOOL_ACTIONS:
            kind, prompt_key, category = TOOL_ACTIONS[selected]
            await state.clear()
            await state.set_state(TargetFlow.wait_target)
            await state.update_data(lookup_kind=kind, menu_category=category)
            await message.answer(
                tr(language, prompt_key),
                reply_markup=_category_menu_markup(message, category),
            )
            return

        if selected == MAIN_LABELS["owner"]:
            if not is_staff:
                await message.answer(tr(language, "owner_only"), reply_markup=_main_menu_markup(message, False))
                return
            await state.clear()
            await message.answer(
                tr(language, "owner_title"),
                reply_markup=owner_keyboard(is_owner),
            )
            return

        if selected in OWNER_ACTIONS:
            if not is_staff:
                await message.answer(tr(language, "owner_only"), reply_markup=_main_menu_markup(message, False))
                return
            action = OWNER_ACTIONS[selected]
            if action in {"stats", "users", "staff", "logs"}:
                await state.clear()
                await _show_owner_report(message, db, action, is_owner)
                return
            if action in {"add_admin", "remove_admin"} and not is_owner:
                await message.answer(tr(language, "owner_only"), reply_markup=owner_keyboard(False))
                return
            await state.clear()
            await state.set_state(AdminFlow.wait_target)
            await state.update_data(admin_action=action)
            await message.answer(
                tr(language, "admin_prompt"),
                reply_markup=owner_keyboard(is_owner),
            )

    @router.message(
        F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP}),
        F.text,
        lambda message: _is_bot_mentioned(message.text or "", bot_username),
    )
    async def group_bot_mention(message: Message, state: FSMContext):
        text = message.text or ""
        mention_pattern = re.compile(
            rf"(?<![A-Za-z0-9_])@{re.escape(bot_username or '')}(?![A-Za-z0-9_])",
            re.IGNORECASE,
        )
        match = mention_pattern.search(text)
        if not match:
            return

        await db.save_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
        )
        remainder = (text[:match.start()] + " " + text[match.end():]).strip()
        args = remainder.split()
        if args:
            candidate = args[-1].strip(" ,:;")
            detected = classify_target(candidate)
            if detected in {"ip", "domain", "url"}:
                await state.clear()
                await _perform_lookup(
                    message,
                    candidate,
                    db,
                    kind=detected,
                    reply_markup=group_main_keyboard(),
                )
                return

        await state.clear()
        language = await db.get_language(message.from_user.id)
        await message.answer(
            tr(language, "main") + "\n\n👋 Select a tool below. "
            "Then reply to the bot's prompt with the IP, domain or URL.",
            reply_markup=group_main_keyboard(),
            disable_web_page_preview=True,
        )

    @router.callback_query(F.data.startswith("g"))
    async def group_inline_menu(callback: CallbackQuery, state: FSMContext):
        if not callback.message or callback.message.chat.type not in {ChatType.GROUP, ChatType.SUPERGROUP}:
            await callback.answer("This group menu is not available here.", show_alert=True)
            return

        data = callback.data or ""
        user_id = callback.from_user.id
        language = await db.get_language(user_id)
        await callback.answer()

        if data == "gmenu:home":
            await state.clear()
            await callback.message.answer(
                tr(language, "main"),
                reply_markup=group_main_keyboard(),
                disable_web_page_preview=True,
            )
            return

        if data.startswith("gcat:"):
            await state.clear()
            category = data.split(":", 1)[1]
            category_text = {
                "lookup": "lookup_menu",
                "connectivity": "connectivity_menu",
                "security": "security_menu",
                "utilities": "utilities_menu",
            }
            if category not in category_text:
                await callback.message.answer(
                    tr(language, "main"),
                    reply_markup=group_main_keyboard(),
                )
                return
            await callback.message.answer(
                tr(language, category_text[category]),
                reply_markup=group_category_keyboard(category),
                disable_web_page_preview=True,
            )
            return

        if data.startswith("glang:"):
            selected_language = data.split(":", 1)[1]
            if selected_language not in {"fa", "en", "mix"}:
                return
            await db.set_language(user_id, selected_language)
            await state.clear()
            await callback.message.answer(
                tr(selected_language, "main"),
                reply_markup=group_main_keyboard(),
            )
            return

        if data.startswith("gtool:"):
            tool = data.split(":", 1)[1]
            if tool == "language":
                await callback.message.answer(
                    tr(language, "choose_language"),
                    reply_markup=group_language_keyboard(),
                )
                return
            if tool == "help":
                await callback.message.answer(
                    tr(language, "help"),
                    reply_markup=group_main_keyboard(),
                    disable_web_page_preview=True,
                )
                return
            if tool == "about":
                await callback.message.answer(
                    tr(language, "about"),
                    reply_markup=group_main_keyboard(),
                    disable_web_page_preview=True,
                )
                return
            action = GROUP_TOOL_ACTIONS.get(tool)
            if not action:
                return
            kind, prompt_key, category = action
            await state.clear()
            await state.set_state(TargetFlow.wait_target)
            await state.update_data(lookup_kind=kind, menu_category=category)
            prompt = tr(language, prompt_key)
            prompt += "\n\n↪️ Reply to this message with the target."
            await callback.message.answer(
                prompt,
                reply_markup=group_category_keyboard(category),
                disable_web_page_preview=True,
            )
            return

    @router.message(AdminFlow.wait_target)
    async def moderation_apply(message: Message, state: FSMContext):
        role = await db.get_role(message.from_user.id)
        language = await db.get_language(message.from_user.id)
        if role not in {"owner", "admin"}:
            await state.clear()
            await message.answer(tr(language, "owner_only"), reply_markup=_main_menu_markup(message, False))
            return

        data = await state.get_data()
        action = data.get("admin_action")
        parts = (message.text or "").strip().split(maxsplit=2)
        if not parts or not parts[0].isdigit():
            await message.answer(tr(language, "bad_user_id"), reply_markup=owner_keyboard(role == "owner"))
            return

        target_id = int(parts[0])
        if target_id <= 0 or target_id > 9_223_372_036_854_775_807:
            await message.answer(tr(language, "bad_user_id"), reply_markup=owner_keyboard(role == "owner"))
            return

        target_role = await db.get_role(target_id)
        if target_id == message.from_user.id or target_id in owner_ids:
            await message.answer(tr(language, "staff_protected"), reply_markup=owner_keyboard(role == "owner"))
            await state.clear()
            return
        if target_role and role != "owner":
            await message.answer(tr(language, "staff_protected"), reply_markup=owner_keyboard(role == "owner"))
            await state.clear()
            return
        if action in {"add_admin", "remove_admin"} and role != "owner":
            await message.answer(tr(language, "owner_only"), reply_markup=owner_keyboard(False))
            await state.clear()
            return

        reason = " ".join(parts[1:]) if len(parts) > 1 else "No reason supplied"
        duration = None
        if action == "mute":
            if len(parts) < 2:
                await message.answer(
                    "Format: <code>USER_ID 2h reason</code> (use 30m, 2h, 7d or perm)",
                    reply_markup=owner_keyboard(role == "owner"),
                )
                return
            try:
                duration = parse_duration(parts[1])
            except ValueError as exc:
                await message.answer(_safe(str(exc)), reply_markup=owner_keyboard(role == "owner"))
                return
            reason = parts[2] if len(parts) > 2 else "No reason supplied"

        await state.clear()
        if action in {"ban", "kick", "mute"}:
            await db.set_restriction(target_id, action, message.from_user.id, reason, duration)
            await db.add_audit(message.from_user.id, action, target_id, reason)
            label = {"ban": "Banned", "kick": "Kicked from bot", "mute": "Muted"}[action]
            if action == "mute" and duration is not None:
                label += f" for {parts[1]}"
            try:
                await message.bot.send_message(
                    target_id,
                    f"⛔ Your VEXORA access was restricted.\nAction: <b>{label}</b>\nReason: {_safe(reason)}",
                )
            except Exception:
                pass
            await message.answer(
                tr(language, "done", action=label, user_id=target_id),
                reply_markup=owner_keyboard(role == "owner"),
            )
            return

        if action in {"unban", "unmute"}:
            existing = await db.get_restriction(target_id)
            expected = {"unban": {"ban", "kick"}, "unmute": {"mute"}}[action]
            if not existing or existing["action"] not in expected:
                await message.answer(tr(language, "not_restricted"), reply_markup=owner_keyboard(role == "owner"))
                return
            await db.clear_restriction(target_id)
            await db.add_audit(message.from_user.id, action, target_id, reason)
            try:
                await message.bot.send_message(target_id, "✅ Your VEXORA access restriction has been removed.")
            except Exception:
                pass
            await message.answer(
                tr(language, "done", action=action.upper(), user_id=target_id),
                reply_markup=owner_keyboard(role == "owner"),
            )
            return

        if action == "add_admin":
            await db.add_admin(target_id, message.from_user.id)
            await db.add_audit(message.from_user.id, "grant_admin", target_id, reason)
            await message.answer(tr(language, "admin_granted", user_id=target_id), reply_markup=owner_keyboard(True))
            return
        if action == "remove_admin":
            await db.remove_admin(target_id)
            await db.add_audit(message.from_user.id, "revoke_admin", target_id, reason)
            await message.answer(tr(language, "admin_removed", user_id=target_id), reply_markup=owner_keyboard(True))
            return

        await message.answer("Unknown action.", reply_markup=owner_keyboard(role == "owner"))

    @router.message(TargetFlow.wait_target)
    async def target_input(message: Message, state: FSMContext):
        data = await state.get_data()
        kind = data.get("lookup_kind")
        category = data.get("menu_category", "lookup")
        target = (message.text or "").strip()
        detected = classify_target(target)

        expected = {
            "ip": {"ip"},
            "domain": {"domain"},
            "rdap": {"domain"},
            "reverse": {"ip"},
            "tls": {"domain"},
            "mail": {"domain"},
            "url": {"domain", "url"},
            "status": {"domain", "url"},
            "headers": {"domain", "url"},
            "ping": {"ip", "domain"},
        }
        if kind in expected and detected not in expected[kind]:
            prompts = {
                "ip": "ask_ip", "domain": "ask_domain", "rdap": "ask_rdap",
                "reverse": "ask_reverse", "tls": "ask_tls", "mail": "ask_mail",
                "url": "ask_url", "status": "ask_status", "headers": "ask_headers",
                "ping": "ask_ping",
            }
            await message.answer(
                tr(await db.get_language(message.from_user.id), prompts[kind]),
                reply_markup=_category_menu_markup(message, category),
            )
            return

        await state.clear()
        await _perform_lookup(
            message,
            target,
            db,
            kind=kind,
            reply_markup=_category_menu_markup(message, category),
        )

    @router.message(F.text)
    async def auto_lookup(message: Message):
        if _is_group(message):
            # Stay silent on ordinary group chatter; commands, mentions and replies are explicit.
            if not message.reply_to_message or not message.reply_to_message.from_user or not message.reply_to_message.from_user.is_bot:
                return
        target = (message.text or "").strip()
        if not target or target.startswith("/"):
            return
        detected = classify_target(target)
        if detected not in {"ip", "domain", "url"}:
            await message.answer(
                tr(await db.get_language(message.from_user.id), "invalid"),
                reply_markup=_main_menu_markup(message, await _is_staff(db, message.from_user.id)),
            )
            return
        await db.save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
        await _perform_lookup(message, target, db, kind=detected)

    @router.callback_query()
    async def stale_inline_button(callback: CallbackQuery):
        await callback.answer(
            "This old button is no longer active. Send /start to open the current VEXORA menu.",
            show_alert=True,
        )

    return router
