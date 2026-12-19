from __future__ import annotations

import html
import logging
import time
from datetime import datetime, timezone

from aiogram import BaseMiddleware, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from vexora.db import Database
from vexora.security import classify_target, parse_duration
from vexora.services import domain_lookup, ip_lookup, ping_test, url_trace
from vexora.ui import language_keyboard, main_keyboard, owner_keyboard, tr

log = logging.getLogger("vexora.handlers")
_last_lookup_at: dict[int, float] = {}


async def _lookup_cooldown(message: Message, db: Database) -> bool:
    now = time.monotonic()
    previous = _last_lookup_at.get(message.from_user.id, 0.0)
    if now - previous < 2.5:
        await _panel_from_message(message, db, "⏳ Please wait a moment before the next network request.", reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
        return True
    _last_lookup_at[message.from_user.id] = now
    return False


class LookupFlow(StatesGroup):
    wait_target = State()


class PingFlow(StatesGroup):
    wait_target = State()


class AdminFlow(StatesGroup):
    wait_target = State()


class RestrictionMiddleware(BaseMiddleware):
    def __init__(self, db: Database):
        self.db = db

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        chat = data.get("event_chat")
        if user and chat and chat.type == ChatType.PRIVATE:
            restriction = await self.db.get_restriction(user.id)
            if restriction:
                if restriction["action"] in {"ban", "kick"}:
                    message = "Access to VEXORA has been revoked. Contact the bot owner if you believe this is an error."
                    if isinstance(event, Message):
                        await _panel_from_message(event, self.db, "⛔ " + message)
                    elif isinstance(event, CallbackQuery):
                        await event.answer("⛔ Access revoked", show_alert=True)
                    return None
                if restriction["action"] == "mute":
                    return None
        return await handler(event, data)


def _yes_no(value) -> str:
    if value is None:
        return "Unknown"
    return "Yes" if value else "No"


def _safe(value) -> str:
    return html.escape(str(value if value not in (None, "") else "Unknown"))


async def _is_staff(db: Database, user_id: int) -> bool:
    return await db.get_role(user_id) in {"owner", "admin"}


async def _replace_panel(
    bot,
    chat_id: int,
    db: Database,
    user_id: int,
    text: str,
    reply_markup=None,
    delete_message: Message | None = None,
) -> Message:
    """Keep one tracked dashboard message and move it to the bottom of the chat."""
    deleted_message_id = None
    if delete_message is not None:
        try:
            await delete_message.delete()
            deleted_message_id = delete_message.message_id
        except Exception as exc:
            log.debug("Could not delete incoming message %s: %s", delete_message.message_id, exc)

    previous_id = await db.get_panel_message_id(user_id)
    if previous_id is not None and previous_id != deleted_message_id:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=previous_id)
        except Exception as exc:
            log.debug("Could not delete previous panel %s: %s", previous_id, exc)

    sent = await bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=reply_markup,
        disable_web_page_preview=True,
    )
    await db.set_panel_message_id(user_id, sent.message_id)
    return sent


async def _panel_from_message(message: Message, db: Database, text: str, reply_markup=None) -> Message:
    return await _replace_panel(
        message.bot, message.chat.id, db, message.from_user.id, text,
        reply_markup=reply_markup, delete_message=message,
    )


async def _panel_from_callback(callback: CallbackQuery, db: Database, text: str, reply_markup=None) -> Message:
    return await _replace_panel(
        callback.message.bot, callback.message.chat.id, db, callback.from_user.id, text,
        reply_markup=reply_markup, delete_message=callback.message,
    )


async def _show_home(message: Message, db: Database, user_id: int) -> None:
    language = await db.get_language(user_id)
    staff = await _is_staff(db, user_id)
    await _panel_from_message(message, db, tr(language, "main"), reply_markup=main_keyboard(staff))


async def _perform_lookup(message: Message, target: str, db: Database, kind: str | None = None) -> None:
    if await _lookup_cooldown(message, db):
        return
    language = await db.get_language(message.from_user.id)
    detected = kind or classify_target(target)
    status = await _panel_from_message(message, db, tr(language, "working"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
    try:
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
                "<b>Risk indicators (provider data):</b>",
                f"VPN: {_yes_no(result['vpn'])}  •  Proxy: {_yes_no(result['proxy'])}",
                f"Tor: {_yes_no(result['tor'])}  •  Hosting: {_yes_no(result['hosting'])}",
                "",
                "<i>Geolocation is approximate and provider-dependent.</i>",
            ]
            if result.get("latitude") is not None and result.get("longitude") is not None:
                lines.insert(4, f"🗺 <b>Coordinates:</b> <code>{_safe(result['latitude'])}, {_safe(result['longitude'])}</code>")
            text = "\n".join(lines)
        elif detected == "domain":
            domain = target.strip()
            result = await domain_lookup(domain)
            lines = [f"🧬 <b>VEXORA • DOMAIN INTELLIGENCE</b>", f"🎯 <code>{_safe(domain)}</code>"]
            for record_type, values in result.items():
                if values:
                    lines.append(f"\n<b>{record_type}</b>")
                    for value in values[:5]:
                        lines.append(f"• <code>{_safe(value[:190])}</code>")
            text = "\n".join(lines)
        elif detected == "url":
            result = await url_trace(target)
            lines = [
                "🔗 <b>VEXORA • URL TRACE</b>",
                f"✅ <b>HTTP:</b> <code>{_safe(result['status'])}</code>",
                f"🏁 <b>Final URL:</b> <code>{_safe(result['final_url'])}</code>",
                f"📄 <b>Page title:</b> {_safe(result['title'])}",
                f"📦 <b>Content-Type:</b> {_safe(result['content_type'])}",
                f"🖥 <b>Server:</b> {_safe(result['server'])}",
                "",
                "<b>Redirect chain:</b>",
            ]
            for index, hop in enumerate(result["chain"], start=1):
                lines.append(f"{index}. <code>{_safe(hop['status'])}</code> {_safe(hop['url'])}")
            lines.append("\n<i>Only public HTTP/HTTPS destinations are requested. Internal network addresses are blocked.</i>")
            text = "\n".join(lines)
        else:
            await status.edit_text(tr(language, "invalid"))
            return
        await status.edit_text(text, disable_web_page_preview=True)
    except Exception as exc:
        log.warning("Lookup failed for type %s: %s", detected, exc)
        msg = tr(language, "error", error=_safe(str(exc)[:220]))
        await status.edit_text(msg)


def _format_timestamp(value: float | None) -> str:
    if value is None:
        return "Permanent"
    return datetime.fromtimestamp(value, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def build_router(db: Database, owner_ids: frozenset[int]) -> Router:
    router = Router(name="vexora")
    router.message.middleware(RestrictionMiddleware(db))
    router.callback_query.middleware(RestrictionMiddleware(db))

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext):
        await state.clear()
        user = message.from_user
        await db.save_user(user.id, user.username, user.first_name)
        language = await db.get_language(user.id)
        role = await db.get_role(user.id)
        text = tr(language, "owner_title") if role in {"owner", "admin"} else tr(language, "main")
        markup = owner_keyboard(role == "owner") if role in {"owner", "admin"} else main_keyboard(False)
        await _panel_from_message(message, db, text, reply_markup=markup)

    @router.message(Command("id"))
    async def id_command(message: Message):
        await _panel_from_message(message, db, f"🪪 Your Telegram ID: <code>{message.from_user.id}</code>")

    @router.message(Command("help"))
    async def help_command(message: Message):
        language = await db.get_language(message.from_user.id)
        await _panel_from_message(message, db, tr(language, "help"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))

    @router.message(Command("owner"))
    async def owner_command(message: Message, state: FSMContext):
        role = await db.get_role(message.from_user.id)
        language = await db.get_language(message.from_user.id)
        if role not in {"owner", "admin"}:
            await _panel_from_message(message, db, tr(language, "owner_only"), reply_markup=owner_keyboard(role == "owner"))
            return
        await state.clear()
        await _panel_from_message(message, db, tr(language, "owner_title"), reply_markup=owner_keyboard(role == "owner"))

    @router.message(F.text.in_({
        "🌐 IP INTELLIGENCE", "🧬 DOMAIN INTEL", "🔗 URL TRACE",
        "📡 PING TEST", "🌍 LANGUAGE", "👑 OWNER CONSOLE",
        "🇮🇷 فارسی", "🇬🇧 English", "🌐 FA + EN",
        "⬅️ MAIN MENU", "📊 OVERVIEW", "👥 RECENT USERS",
        "🛡 STAFF LIST", "🧾 AUDIT LOG", "🚫 BAN USER",
        "🔇 MUTE USER", "👢 KICK FROM BOT", "♻️ UNBAN",
        "🔊 UNMUTE", "🛡 GRANT ADMIN", "🧹 REVOKE ADMIN",
    }))
    async def reply_menu(message: Message, state: FSMContext):
        selected = (message.text or "").strip()
        user_id = message.from_user.id
        await db.save_user(user_id, message.from_user.username, message.from_user.first_name)
        language = await db.get_language(user_id)
        role = await db.get_role(user_id)
        is_staff = role in {"owner", "admin"}
        is_owner = role == "owner"

        if selected == "⬅️ MAIN MENU":
            await state.clear()
            await _panel_from_message(message, db, tr(language, "main"), reply_markup=main_keyboard(is_staff))
            return

        if selected in {"🇮🇷 فارسی", "🇬🇧 English", "🌐 FA + EN"}:
            language = {
                "🇮🇷 فارسی": "fa",
                "🇬🇧 English": "en",
                "🌐 FA + EN": "mix",
            }[selected]
            await db.set_language(user_id, language)
            await state.clear()
            await _panel_from_message(
                message, db, tr(language, "main"),
                reply_markup=main_keyboard(is_staff),
            )
            return

        if selected == "🌍 LANGUAGE":
            await state.clear()
            await _panel_from_message(
                message, db, tr(language, "choose_language"),
                reply_markup=language_keyboard(),
            )
            return

        tool_prompts = {
            "🌐 IP INTELLIGENCE": ("ip", "ask_ip"),
            "🧬 DOMAIN INTEL": ("domain", "ask_domain"),
            "🔗 URL TRACE": ("url", "ask_url"),
            "📡 PING TEST": ("ping", "ask_ping"),
        }
        if selected in tool_prompts:
            tool, prompt_key = tool_prompts[selected]
            await state.clear()
            if tool == "ping":
                await state.set_state(PingFlow.wait_target)
            else:
                await state.set_state(LookupFlow.wait_target)
                await state.update_data(lookup_kind=tool)
            await _panel_from_message(
                message, db, tr(language, prompt_key),
                reply_markup=main_keyboard(is_staff),
            )
            return

        owner_actions = {
            "👑 OWNER CONSOLE", "📊 OVERVIEW", "👥 RECENT USERS",
            "🛡 STAFF LIST", "🧾 AUDIT LOG", "🚫 BAN USER",
            "🔇 MUTE USER", "👢 KICK FROM BOT", "♻️ UNBAN",
            "🔊 UNMUTE", "🛡 GRANT ADMIN", "🧹 REVOKE ADMIN",
        }
        if selected in owner_actions:
            if not is_staff:
                await _panel_from_message(
                    message, db, tr(language, "owner_only"),
                    reply_markup=main_keyboard(False),
                )
                return

            if selected == "👑 OWNER CONSOLE":
                await state.clear()
                await _panel_from_message(
                    message, db, tr(language, "owner_title"),
                    reply_markup=owner_keyboard(is_owner),
                )
                return

            if selected == "📊 OVERVIEW":
                stats = await db.counts()
                text = (
                    "📊 <b>VEXORA SYSTEM OVERVIEW</b>\\n\\n"
                    f"👥 Users: <code>{stats['users']}</code>\\n"
                    f"🛡 Owners: <code>{stats['owners']}</code>\\n"
                    f"🔧 Admins: <code>{stats['admins']}</code>\\n"
                    f"🚫 Banned / kicked: <code>{stats['bans']}</code>\\n"
                    f"🔇 Muted: <code>{stats['mutes']}</code>"
                )
                await _panel_from_message(message, db, text, reply_markup=owner_keyboard(is_owner))
                return

            if selected == "👥 RECENT USERS":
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
                await _panel_from_message(message, db, "\\n".join(lines), reply_markup=owner_keyboard(is_owner))
                return

            if selected == "🛡 STAFF LIST":
                staff = await db.staff_list()
                lines = ["🛡 <b>VEXORA STAFF DIRECTORY</b>"]
                if not staff:
                    lines.append("No additional admins have been granted access.")
                for item in staff:
                    username = "@" + item["username"] if item["username"] else "not linked yet"
                    lines.append(
                        f"• <code>{item['user_id']}</code> — {_safe(username)} · "
                        f"{_safe(item['first_name'] or 'Unknown')}"
                    )
                await _panel_from_message(message, db, "\\n".join(lines), reply_markup=owner_keyboard(is_owner))
                return

            if selected == "🧾 AUDIT LOG":
                entries = await db.audit_log(15)
                lines = ["🧾 <b>SECURITY AUDIT LOG</b>"]
                for item in entries:
                    stamp = _format_timestamp(item["created_at"])
                    lines.append(
                        f"• <code>{item['actor_id']}</code> {_safe(item['action'])} "
                        f"→ <code>{_safe(item['target_id'])}</code> · {_safe(stamp)}"
                    )
                    if item["details"]:
                        lines.append(f"  <i>{_safe(item['details'])}</i>")
                if len(lines) == 1:
                    lines.append("No admin actions yet.")
                await _panel_from_message(message, db, "\\n".join(lines), reply_markup=owner_keyboard(is_owner))
                return

            moderation_actions = {
                "🚫 BAN USER": "ban",
                "🔇 MUTE USER": "mute",
                "👢 KICK FROM BOT": "kick",
                "♻️ UNBAN": "unban",
                "🔊 UNMUTE": "unmute",
                "🛡 GRANT ADMIN": "add_admin",
                "🧹 REVOKE ADMIN": "remove_admin",
            }
            action = moderation_actions[selected]
            if action in {"add_admin", "remove_admin"} and not is_owner:
                await _panel_from_message(
                    message, db, tr(language, "owner_only"),
                    reply_markup=owner_keyboard(False),
                )
                return
            labels = {
                "ban": "BAN", "mute": "MUTE", "kick": "KICK FROM BOT",
                "unban": "UNBAN", "unmute": "UNMUTE",
                "add_admin": "GRANT ADMIN", "remove_admin": "REVOKE ADMIN",
            }
            await state.clear()
            await state.set_state(AdminFlow.wait_target)
            await state.update_data(admin_action=action)
            extra = (
                "\\n\\nNote: Kick revokes access to this bot; Telegram bots cannot "
                "eject a person from a private bot chat."
                if action == "kick" else ""
            )
            await _panel_from_message(
                message, db,
                f"⚙️ <b>{labels[action]}</b>\\n{tr(language, 'admin_prompt')}{extra}",
                reply_markup=owner_keyboard(is_owner),
            )
            return

    @router.callback_query(F.data.startswith("lang:"))
    async def language_callback(callback: CallbackQuery):
        language = callback.data.split(":", 1)[1]
        await db.set_language(callback.from_user.id, language)
        await callback.answer("Language updated")
        await _panel_from_callback(callback, db, 
            tr(language, "main"),
            reply_markup=main_keyboard(await _is_staff(db, callback.from_user.id)),
        )

    @router.callback_query(F.data == "tool:language")
    async def language_menu(callback: CallbackQuery):
        await callback.answer()
        await _panel_from_callback(callback, db, 
            tr(await db.get_language(callback.from_user.id), "choose_language"),
            reply_markup=language_keyboard(),
        )

    @router.callback_query(F.data == "tool:home")
    async def home_callback(callback: CallbackQuery, state: FSMContext):
        await state.clear()
        await callback.answer()
        await _panel_from_callback(callback, db, 
            tr(await db.get_language(callback.from_user.id), "main"),
            reply_markup=main_keyboard(await _is_staff(db, callback.from_user.id)),
        )

    @router.callback_query(F.data.startswith("tool:"))
    async def tool_callback(callback: CallbackQuery, state: FSMContext):
        tool = callback.data.split(":", 1)[1]
        language = await db.get_language(callback.from_user.id)
        await callback.answer()
        if tool == "ping":
            await state.set_state(PingFlow.wait_target)
            await _panel_from_callback(callback, db, tr(language, "ask_ping"), reply_markup=main_keyboard(await _is_staff(db, callback.from_user.id)))
            return
        if tool not in {"ip", "domain", "url"}:
            return
        await state.set_state(LookupFlow.wait_target)
        prompt_key = {"ip": "ask_ip", "domain": "ask_domain", "url": "ask_url"}[tool]
        await state.update_data(lookup_kind=tool)
        await _panel_from_callback(callback, db, tr(language, prompt_key), reply_markup=main_keyboard(await _is_staff(db, callback.from_user.id)))

    @router.callback_query(F.data == "owner:panel")
    async def owner_panel(callback: CallbackQuery, state: FSMContext):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        await state.clear()
        await callback.answer()
        await _panel_from_callback(callback, db, tr(language, "owner_title"), reply_markup=owner_keyboard(role == "owner"))

    @router.callback_query(F.data == "owner:stats")
    async def owner_stats(callback: CallbackQuery):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        stats = await db.counts()
        await callback.answer()
        text = (
            "📊 <b>VEXORA SYSTEM OVERVIEW</b>\n\n"
            f"👥 Users: <code>{stats['users']}</code>\n"
            f"🛡 Owners: <code>{stats['owners']}</code>\n"
            f"🔧 Admins: <code>{stats['admins']}</code>\n"
            f"🚫 Banned / kicked: <code>{stats['bans']}</code>\n"
            f"🔇 Muted: <code>{stats['mutes']}</code>"
        )
        await _panel_from_callback(callback, db, text, reply_markup=owner_keyboard(role == "owner"))

    @router.callback_query(F.data == "owner:users")
    async def owner_users(callback: CallbackQuery):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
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
        await callback.answer()
        await _panel_from_callback(callback, db, "\n".join(lines), reply_markup=owner_keyboard(role == "owner"))

    @router.callback_query(F.data == "owner:staff")
    async def owner_staff(callback: CallbackQuery):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        staff = await db.staff_list()
        lines = ["🛡 <b>VEXORA STAFF DIRECTORY</b>"]
        if not staff:
            lines.append("No additional admins have been granted access.")
        for item in staff:
            username = "@" + item["username"] if item["username"] else "not linked yet"
            lines.append(f"• <code>{item['user_id']}</code> — {_safe(username)} · {_safe(item['first_name'] or 'Unknown')}")
        await callback.answer()
        await _panel_from_callback(callback, db, "\n".join(lines), reply_markup=owner_keyboard(role == "owner"))

    @router.callback_query(F.data == "owner:logs")
    async def owner_logs(callback: CallbackQuery):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        entries = await db.audit_log(15)
        lines = ["🧾 <b>SECURITY AUDIT LOG</b>"]
        for item in entries:
            stamp = _format_timestamp(item["created_at"])
            lines.append(
                f"• <code>{item['actor_id']}</code> {_safe(item['action'])} "
                f"→ <code>{_safe(item['target_id'])}</code> · {_safe(stamp)}"
            )
            if item["details"]:
                lines.append(f"  <i>{_safe(item['details'])}</i>")
        if len(lines) == 1:
            lines.append("No admin actions yet.")
        await callback.answer()
        await _panel_from_callback(callback, db, "\n".join(lines), reply_markup=owner_keyboard(role == "owner"))

    @router.callback_query(F.data.startswith("mod:"))
    async def moderation_start(callback: CallbackQuery, state: FSMContext):
        role = await db.get_role(callback.from_user.id)
        language = await db.get_language(callback.from_user.id)
        if role not in {"owner", "admin"}:
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        action = callback.data.split(":", 1)[1]
        if action in {"add_admin", "remove_admin"} and role != "owner":
            await callback.answer(tr(language, "owner_only"), show_alert=True)
            return
        labels = {
            "ban": "BAN", "mute": "MUTE", "kick": "KICK FROM BOT",
            "unban": "UNBAN", "unmute": "UNMUTE",
            "add_admin": "GRANT ADMIN", "remove_admin": "REVOKE ADMIN",
        }
        if action not in labels:
            await callback.answer("Unknown action", show_alert=True)
            return
        await state.set_state(AdminFlow.wait_target)
        await state.update_data(admin_action=action)
        await callback.answer()
        extra = "\n\nNote: Kick revokes access to this bot; Telegram bots cannot eject a person from a private bot chat." if action == "kick" else ""
        await _panel_from_callback(callback, db, 
            f"⚙️ <b>{labels[action]}</b>\n{tr(language, 'admin_prompt')}{extra}",
            reply_markup=owner_keyboard(role == "owner"),
        )

    @router.message(AdminFlow.wait_target)
    async def moderation_apply(message: Message, state: FSMContext):
        role = await db.get_role(message.from_user.id)
        language = await db.get_language(message.from_user.id)
        if role not in {"owner", "admin"}:
            await state.clear()
            await _panel_from_message(message, db, tr(language, "owner_only"), reply_markup=owner_keyboard(role == "owner"))
            return
        data = await state.get_data()
        action = data.get("admin_action")
        parts = (message.text or "").strip().split(maxsplit=2)
        if not parts or not parts[0].isdigit():
            await _panel_from_message(message, db, tr(language, "bad_user_id"), reply_markup=owner_keyboard(role == "owner"))
            return
        target_id = int(parts[0])
        if target_id <= 0 or target_id > 9_223_372_036_854_775_807:
            await _panel_from_message(message, db, tr(language, "bad_user_id"), reply_markup=owner_keyboard(role == "owner"))
            return
        target_role = await db.get_role(target_id)
        if target_id == message.from_user.id or target_id in owner_ids:
            await _panel_from_message(message, db, tr(language, "staff_protected"), reply_markup=owner_keyboard(role == "owner"))
            await state.clear()
            return
        if target_role and role != "owner":
            await _panel_from_message(message, db, tr(language, "staff_protected"), reply_markup=owner_keyboard(role == "owner"))
            await state.clear()
            return
        if action in {"add_admin", "remove_admin"} and role != "owner":
            await _panel_from_message(message, db, tr(language, "owner_only"), reply_markup=owner_keyboard(role == "owner"))
            await state.clear()
            return

        reason = ""
        duration = None
        if action == "mute":
            if len(parts) < 2:
                await _panel_from_message(message, db, "Format: <code>USER_ID 2h reason</code> (use 30m, 2h, 7d or perm)", reply_markup=owner_keyboard(role == "owner"))
                return
            try:
                duration = parse_duration(parts[1])
            except ValueError as exc:
                await _panel_from_message(message, db, _safe(str(exc)), reply_markup=owner_keyboard(role == "owner"))
                return
            reason = parts[2] if len(parts) > 2 else "No reason supplied"
        else:
            reason = " ".join(parts[1:]) if len(parts) > 1 else "No reason supplied"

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
            await _panel_from_message(message, db, tr(language, "done", action=label, user_id=target_id), reply_markup=owner_keyboard(role == "owner"))
            return

        if action in {"unban", "unmute"}:
            existing = await db.get_restriction(target_id)
            expected = {"unban": {"ban", "kick"}, "unmute": {"mute"}}[action]
            if not existing or existing["action"] not in expected:
                await _panel_from_message(message, db, tr(language, "not_restricted"), reply_markup=owner_keyboard(role == "owner"))
                return
            await db.clear_restriction(target_id)
            await db.add_audit(message.from_user.id, action, target_id, reason)
            try:
                await message.bot.send_message(target_id, "✅ Your VEXORA access restriction has been removed.")
            except Exception:
                pass
            await _panel_from_message(message, db, tr(language, "done", action=action.upper(), user_id=target_id), reply_markup=owner_keyboard(role == "owner"))
            return

        if action == "add_admin":
            await db.add_admin(target_id, message.from_user.id)
            await db.add_audit(message.from_user.id, "grant_admin", target_id, reason)
            await _panel_from_message(message, db, tr(language, "admin_granted", user_id=target_id), reply_markup=owner_keyboard(True))
            return
        if action == "remove_admin":
            await db.remove_admin(target_id)
            await db.add_audit(message.from_user.id, "revoke_admin", target_id, reason)
            await _panel_from_message(message, db, tr(language, "admin_removed", user_id=target_id), reply_markup=owner_keyboard(True))
            return

    @router.message(PingFlow.wait_target)
    async def ping_message(message: Message, state: FSMContext):
        if await _lookup_cooldown(message, db):
            return
        target = (message.text or "").strip()
        await state.clear()
        language = await db.get_language(message.from_user.id)
        status = await _panel_from_message(message, db, tr(language, "working"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
        try:
            result = await ping_test(target)
            text = (
                "📡 <b>VEXORA • CONNECTIVITY TEST</b>\n"
                f"🎯 Target: <code>{_safe(result['target'])}</code>\n"
                f"🌐 Resolved IP: <code>{_safe(result['resolved_ip'])}</code>\n"
                f"📉 Packet loss: <b>{_safe(result['packet_loss'])}</b>\n"
                f"⚡ Min / Avg / Max: <code>{_safe(result['min_ms'])} / {_safe(result['avg_ms'])} / {_safe(result['max_ms'])}</code> ms\n"
                f"📍 Probe: <i>VEXORA host server</i>\n"
                "<i>This is a single-region test, not a global probe network.</i>"
            )
            await status.edit_text(text)
        except Exception as exc:
            await status.edit_text(tr(language, "error", error=_safe(str(exc)[:220])))

    @router.message(LookupFlow.wait_target)
    async def lookup_message(message: Message, state: FSMContext):
        data = await state.get_data()
        kind = data.get("lookup_kind")
        target = (message.text or "").strip()
        await state.clear()
        detected = classify_target(target)
        if kind == "ip" and detected != "ip":
            await _panel_from_message(message, db, tr(await db.get_language(message.from_user.id), "ask_ip"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
            return
        if kind == "domain" and detected != "domain":
            await _panel_from_message(message, db, tr(await db.get_language(message.from_user.id), "ask_domain"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
            return
        if kind == "url" and detected != "url":
            await _panel_from_message(message, db, tr(await db.get_language(message.from_user.id), "ask_url"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))
            return
        await _perform_lookup(message, target, db, detected)

    @router.message(F.text)
    async def auto_lookup(message: Message):
        text = (message.text or "").strip()
        if text.startswith("/"):
            return
        await db.save_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
        detected = classify_target(text)
        if detected in {"ip", "domain", "url"}:
            await _perform_lookup(message, text, db, detected)
            return
        language = await db.get_language(message.from_user.id)
        await _panel_from_message(message, db, tr(language, "invalid"), reply_markup=main_keyboard(await _is_staff(db, message.from_user.id)))

    return router
