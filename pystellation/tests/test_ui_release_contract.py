from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MAIN_WINDOW = (ROOT / "pystellation" / "main_window.py").read_text(encoding="utf-8")
THEME = (ROOT / "pystellation" / "theme.py").read_text(encoding="utf-8")


def test_workspace_rows_are_network_local_below_the_single_top_toolbar():
    assert 'self.addToolBar(Qt.TopToolBarArea, toolbar)' in MAIN_WINDOW
    assert 'addToolBar(Qt.BottomToolBarArea' not in MAIN_WINDOW
    assert 'setObjectName("ModeControls")' in MAIN_WINDOW
    assert 'setObjectName("NetworkSurface")' in MAIN_WINDOW
    assert 'setObjectName("NetworkControls")' in MAIN_WINDOW
    assert 'setObjectName("NetworkFooter")' in MAIN_WINDOW
    assert MAIN_WINDOW.index('setObjectName("ModeControls")') < MAIN_WINDOW.index('setObjectName("NetworkSurface")')
    assert MAIN_WINDOW.index('setObjectName("NetworkSurface")') < MAIN_WINDOW.index('setObjectName("NetworkFooter")')
    assert MAIN_WINDOW.index('setObjectName("NetworkFooter")') < MAIN_WINDOW.index('setObjectName("NetworkControls")')


def test_mode_shortcuts_are_ctrl_1_through_ctrl_4():
    for mode, shortcut in (
        ('"files", "Ctrl+1"', "Ctrl+1"),
        ('"connections", "Ctrl+2"', "Ctrl+2"),
        ('"focus", "Ctrl+3"', "Ctrl+3"),
        ('"flow", "Ctrl+4"', "Ctrl+4"),
    ):
        assert mode in MAIN_WINDOW, shortcut
    assert 'action.triggered.connect(lambda checked=False, value=mode: self.set_mode(value))' in MAIN_WINDOW


def test_mode_specific_network_control_policy_is_preserved():
    assert 'traversed = self._mode in {"focus", "flow"}' in MAIN_WINDOW
    assert '"files": {"imports"}' in MAIN_WINDOW
    assert '"connections": {"calls", "contains", "inherits"}' in MAIN_WINDOW
    assert '"focus": {"calls", "imports", "contains", "inherits"}' in MAIN_WINDOW
    assert '"flow": {"calls", "imports", "contains", "inherits"}' in MAIN_WINDOW


def test_menu_begins_with_details_then_separator_then_project_sidebar():
    details = MAIN_WINDOW.index('QAction("Details on selection", self)')
    first_separator = MAIN_WINDOW.index('self.brand_menu.addSeparator()', details)
    project = MAIN_WINDOW.index('QAction("Project sidebar", self)', first_separator)
    side = MAIN_WINDOW.index('addMenu("Project sidebar side")', project)
    help_action = MAIN_WINDOW.index('QAction("Help", self)', side)
    assert details < first_separator < project < side < help_action


def test_primary_visible_controls_are_height_locked_at_32_px():
    assert 'self.brand_button.setFixedHeight(32)' in MAIN_WINDOW
    assert 'for widget in self._height_locked_controls[1:]:' in MAIN_WINDOW
    assert 'widget.setFixedHeight(32)' in MAIN_WINDOW
    assert 'button.setFixedHeight(32)' in MAIN_WINDOW
    assert 'self.direction_combo.setFixedHeight(32)' in MAIN_WINDOW
    assert 'self.depth_combo.setFixedHeight(32)' in MAIN_WINDOW
    assert 'widget.setMinimumHeight(42)' not in MAIN_WINDOW
    assert 'button.setMinimumHeight(44)' not in MAIN_WINDOW
    assert 'min-height: 30px' not in THEME
    assert 'QWidget#ModeControls' in THEME
    assert 'QWidget#NetworkControls' in THEME
