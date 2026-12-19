from vexora.ui import main_keyboard, owner_keyboard


def _styles(markup):
    return {
        button.callback_data: button.style
        for row in markup.inline_keyboard
        for button in row
    }


def test_main_menu_uses_colored_actions():
    styles = _styles(main_keyboard(is_staff=True))
    assert styles["tool:ip"] == "primary"
    assert styles["tool:domain"] == "success"
    assert styles["owner:panel"] == "primary"


def test_owner_danger_and_success_actions_are_distinct():
    styles = _styles(owner_keyboard(is_owner=True))
    assert styles["mod:ban"] == "danger"
    assert styles["mod:kick"] == "danger"
    assert styles["mod:unban"] == "success"
    assert styles["mod:add_admin"] == "success"
    assert styles["mod:remove_admin"] == "danger"
