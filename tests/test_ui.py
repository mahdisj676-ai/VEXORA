from aiogram.types import ReplyKeyboardMarkup

from vexora.ui import language_keyboard, main_keyboard, owner_keyboard


def _buttons(markup):
    assert isinstance(markup, ReplyKeyboardMarkup)
    return {
        button.text: button.style
        for row in markup.keyboard
        for button in row
    }


def test_main_menu_is_persistent_and_uses_colored_reply_buttons():
    markup = main_keyboard(is_staff=True)
    styles = _buttons(markup)

    assert markup.is_persistent is True
    assert markup.resize_keyboard is True
    assert styles["🌐 IP INTELLIGENCE"] == "success"
    assert styles["🧬 DOMAIN INTEL"] == "primary"
    assert styles["🔗 URL TRACE"] == "primary"
    assert styles["👑 OWNER CONSOLE"] == "success"


def test_owner_menu_uses_distinct_danger_and_success_styles():
    styles = _buttons(owner_keyboard(is_owner=True))

    assert styles["🚫 BAN USER"] == "danger"
    assert styles["🔇 MUTE USER"] == "danger"
    assert styles["👢 KICK FROM BOT"] == "danger"
    assert styles["♻️ UNBAN"] == "success"
    assert styles["🛡 GRANT ADMIN"] == "success"
    assert styles["🧹 REVOKE ADMIN"] == "danger"


def test_regular_admin_does_not_get_primary_owner_actions():
    styles = _buttons(owner_keyboard(is_owner=False))
    assert "🛡 GRANT ADMIN" not in styles
    assert "🧹 REVOKE ADMIN" not in styles


def test_language_menu_uses_reply_keyboard():
    markup = language_keyboard()
    styles = _buttons(markup)
    assert styles["🇮🇷 فارسی"] == "success"
    assert styles["🇬🇧 English"] == "primary"
