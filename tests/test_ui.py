from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup

from vexora.ui import (
    CONNECTIVITY_LABELS,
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
)


def _buttons(markup):
    assert isinstance(markup, ReplyKeyboardMarkup)
    assert markup.resize_keyboard is True
    assert markup.is_persistent is True
    return {
        button.text: button.style
        for row in markup.keyboard
        for button in row
    }


def test_main_menu_groups_tools_into_categories():
    styles = _buttons(main_keyboard(is_staff=True))
    assert MAIN_LABELS["lookup"] in styles
    assert MAIN_LABELS["connectivity"] in styles
    assert MAIN_LABELS["security"] in styles
    assert MAIN_LABELS["utilities"] in styles
    assert MAIN_LABELS["owner"] in styles
    assert styles[MAIN_LABELS["lookup"]] == "success"


def test_lookup_category_contains_all_lookup_tools():
    styles = _buttons(category_keyboard("lookup"))
    assert set(LOOKUP_LABELS.values()).issubset(styles)
    assert MAIN_LABELS["home"] in styles


def test_connectivity_and_security_categories_are_separate():
    connectivity = _buttons(category_keyboard("connectivity"))
    security = _buttons(category_keyboard("security"))
    assert set(CONNECTIVITY_LABELS.values()).issubset(connectivity)
    assert set(SECURITY_LABELS.values()).issubset(security)
    assert not set(SECURITY_LABELS.values()).intersection(connectivity)


def test_owner_danger_and_success_actions_are_distinct():
    styles = _buttons(owner_keyboard(is_owner=True))
    assert styles[OWNER_LABELS["ban"]] == "danger"
    assert styles[OWNER_LABELS["mute"]] == "danger"
    assert styles[OWNER_LABELS["kick"]] == "danger"
    assert styles[OWNER_LABELS["unban"]] == "success"
    assert styles[OWNER_LABELS["add_admin"]] == "success"
    assert styles[OWNER_LABELS["remove_admin"]] == "danger"


def test_regular_admin_does_not_get_primary_owner_actions():
    styles = _buttons(owner_keyboard(is_owner=False))
    assert OWNER_LABELS["add_admin"] not in styles
    assert OWNER_LABELS["remove_admin"] not in styles


def test_language_menu_uses_persistent_reply_keyboard():
    styles = _buttons(language_keyboard())
    assert "🇮🇷 فارسی" in styles
    assert "🇬🇧 English" in styles
    assert "🌐 FA + EN" in styles


def _inline_buttons(markup):
    assert isinstance(markup, InlineKeyboardMarkup)
    return {
        button.text: button.callback_data
        for row in markup.inline_keyboard
        for button in row
    }


def test_group_main_menu_is_inline_only():
    styles = _inline_buttons(group_main_keyboard())
    assert styles["🌐 LOOKUP"] == "gcat:lookup"
    assert styles["📡 CONNECTIVITY"] == "gcat:connectivity"
    assert styles["🛡 WEB SECURITY"] == "gcat:security"
    assert styles["🧰 UTILITIES"] == "gcat:utilities"


def test_group_categories_use_inline_tool_callbacks_and_no_reply_keyboard():
    styles = _inline_buttons(group_category_keyboard("lookup"))
    assert styles["🌐 IP INTELLIGENCE"] == "gtool:ip"
    assert styles["🧬 DOMAIN DNS"] == "gtool:domain"
    assert styles["🏠 MAIN MENU"] == "gmenu:home"


def test_group_language_keyboard_is_inline():
    styles = _inline_buttons(group_language_keyboard())
    assert styles["🇮🇷 فارسی"] == "glang:fa"
    assert styles["🇬🇧 English"] == "glang:en"
