from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


# Pystellation Night: deliberately fixed rather than following the host palette so the
# network canvas and controls form one coherent visual instrument.
BG = "#07111D"
SURFACE = "#0B1725"
SURFACE_2 = "#102033"
SURFACE_3 = "#15283D"
BORDER = "#263B50"
BORDER_SOFT = "#1B2E41"
TEXT = "#EAF2F7"
MUTED = "#91A6B7"
GOLD = "#DDB34F"
GOLD_LIGHT = "#F2D783"
BLUE = "#65A9E8"
BLUE_DARK = "#173650"
DANGER = "#D97979"


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(BG))
    palette.setColor(QPalette.WindowText, QColor(TEXT))
    palette.setColor(QPalette.Base, QColor(SURFACE))
    palette.setColor(QPalette.AlternateBase, QColor("#0D1B2B"))
    palette.setColor(QPalette.ToolTipBase, QColor(SURFACE_3))
    palette.setColor(QPalette.ToolTipText, QColor(TEXT))
    palette.setColor(QPalette.Text, QColor(TEXT))
    palette.setColor(QPalette.Button, QColor(SURFACE_2))
    palette.setColor(QPalette.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.BrightText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Highlight, QColor(BLUE))
    palette.setColor(QPalette.HighlightedText, QColor("#06111C"))
    palette.setColor(QPalette.PlaceholderText, QColor(MUTED))
    palette.setColor(QPalette.Link, QColor(GOLD_LIGHT))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#53677A"))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#53677A"))
    palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#53677A"))
    app.setPalette(palette)

    app.setStyleSheet(
        f"""
        QMainWindow {{
            background: {BG};
        }}

        QToolBar#ControlsToolbar {{
            background: {SURFACE};
            border: 0;
            border-bottom: 1px solid {BORDER_SOFT};
            spacing: 0;
            padding: 0;
        }}
        QToolBar#ControlsToolbar::separator {{
            background: {BORDER_SOFT};
            width: 1px;
            margin: 8px 5px;
        }}

        QWidget#ModeControls {{
            background: {SURFACE};
            border: 0;
            border-bottom: 1px solid {BORDER_SOFT};
        }}
        QWidget#NetworkControls {{
            background: {SURFACE};
            border: 0;
            border-top: 1px solid {BORDER_SOFT};
        }}
        QWidget#NetworkFooter {{
            background: {BG};
        }}
        QWidget#TopControls {{
            background: transparent;
        }}
        QToolButton#BrandButton {{
            padding: 0px 8px 0px 3px;
            color: {TEXT};
            background: transparent;
            border: 1px solid transparent;
            border-radius: 8px;
            font-size: 15px;
            font-weight: 700;
        }}
        QToolButton#BrandButton:hover, QToolButton#BrandButton:pressed {{
            background: {SURFACE_2};
            border-color: {BORDER};
        }}
        QToolButton#BrandButton::menu-indicator {{
            image: none;
            width: 0px;
        }}
        QLabel[role="caption"] {{
            color: {MUTED};
            font-size: 11px;
            font-weight: 600;
            padding-left: 3px;
            padding-right: 2px;
        }}

        QMainWindow#PystellationMainWindow QPushButton,
        QMainWindow#PystellationMainWindow QToolButton {{
            padding: 0px 11px;
            color: {TEXT};
            background: {SURFACE_2};
            border: 1px solid {BORDER};
            border-radius: 8px;
        }}
        QMainWindow#PystellationMainWindow QPushButton:hover,
        QMainWindow#PystellationMainWindow QToolButton:hover {{
            background: {SURFACE_3};
            border-color: #36526D;
        }}
        QMainWindow#PystellationMainWindow QPushButton:pressed,
        QMainWindow#PystellationMainWindow QToolButton:pressed {{
            background: #0C1B2A;
        }}
        QMainWindow#PystellationMainWindow QPushButton:disabled,
        QMainWindow#PystellationMainWindow QToolButton:disabled {{
            color: #53677A;
            background: #0A1521;
            border-color: #17283A;
        }}
        QMainWindow#PystellationMainWindow QPushButton[role="primary"] {{
            color: #07111D;
            background: {GOLD};
            border-color: {GOLD};
            font-weight: 700;
        }}
        QMainWindow#PystellationMainWindow QPushButton[role="primary"]:hover {{
            background: {GOLD_LIGHT};
            border-color: {GOLD_LIGHT};
        }}
        QMainWindow#PystellationMainWindow QToolButton[role="mode"] {{
            min-width: 68px;
            background: #0D1B2A;
        }}
        QMainWindow#PystellationMainWindow QToolButton[role="mode"]:checked {{
            color: {GOLD_LIGHT};
            background: #142235;
            border: 1px solid #735F32;
            border-bottom: 2px solid {GOLD};
            font-weight: 700;
        }}
        QMainWindow#PystellationMainWindow QToolButton[role="toggle"]:checked {{
            color: {GOLD_LIGHT};
            background: #1D2A2D;
            border-color: #806A35;
        }}

        QMainWindow#PystellationMainWindow QLineEdit,
        QMainWindow#PystellationMainWindow QComboBox {{
            color: {TEXT};
            background: #081522;
            border: 1px solid {BORDER};
            border-radius: 8px;
            padding: 0px 9px;
            selection-background-color: {BLUE};
            selection-color: #06111C;
        }}
        QMainWindow#PystellationMainWindow QLineEdit:focus,
        QMainWindow#PystellationMainWindow QComboBox:focus {{
            border-color: {BLUE};
        }}
        QMainWindow#PystellationMainWindow QComboBox:disabled {{
            color: #53677A;
            background: #08131E;
            border-color: #17283A;
        }}
        QMainWindow#PystellationMainWindow QComboBox::drop-down {{
            border: 0;
            width: 24px;
        }}
        QMainWindow#PystellationMainWindow QComboBox QAbstractItemView {{
            color: {TEXT};
            background: {SURFACE_2};
            border: 1px solid {BORDER};
            selection-background-color: {BLUE_DARK};
            selection-color: {TEXT};
            outline: 0;
        }}

        QMainWindow#PystellationMainWindow QCheckBox {{
            color: #C6D3DD;
            spacing: 6px;
            min-height: 24px;
        }}
        QMainWindow#PystellationMainWindow QCheckBox:disabled {{
            color: #53677A;
        }}
        QDockWidget#ProjectDock {{
            color: {TEXT};
            font-weight: 700;
        }}
        QDockWidget#ProjectDock::title {{
            text-align: left;
            background: #091624;
            border-bottom: 1px solid {BORDER_SOFT};
            padding: 9px 10px;
        }}
        QTreeWidget#ProjectTree {{
            color: #DCE7EF;
            background: #081522;
            alternate-background-color: #0A1826;
            border: 0;
            outline: 0;
            padding-top: 4px;
            show-decoration-selected: 1;
        }}
        QTreeWidget#ProjectTree::item {{
            min-height: 26px;
            border: 0;
            border-radius: 0;
            padding: 1px 4px;
        }}
        QTreeWidget#ProjectTree::item:hover {{
            background: #10243A;
        }}
        QTreeWidget#ProjectTree::item:selected {{
            color: {GOLD_LIGHT};
            background: #122B43;
            border: 0;
            border-radius: 0;
        }}
        QTreeWidget#ProjectTree[touchMode="true"]::item {{
            min-height: 34px;
        }}

        QWidget#CentralSurface {{
            background: {BG};
        }}
        QLabel#InspectorLabel {{
            color: #B8C8D4;
            background: #091724;
            border: 1px solid {BORDER_SOFT};
            border-radius: 8px;
            padding: 7px 10px;
        }}
        QLabel#StatusLabel {{
            color: {MUTED};
            padding: 1px 4px;
            font-size: 11px;
        }}

        QDialog#NodeDetailsDialog {{
            color: {TEXT};
            background: {SURFACE};
        }}
        QMenu#BrandMenu {{
            color: {TEXT};
            background: {SURFACE_2};
            border: 1px solid {BORDER};
            padding: 5px;
        }}
        QMenu#BrandMenu::item {{
            padding: 7px 28px 7px 10px;
            border-radius: 5px;
        }}
        QMenu#BrandMenu::item:selected {{
            color: {TEXT};
            background: {BLUE_DARK};
        }}
        QMenu#BrandMenu::separator {{
            height: 1px;
            background: {BORDER_SOFT};
            margin: 5px 7px;
        }}
        QMessageBox {{
            background: {SURFACE};
        }}
        QToolTip {{
            color: {TEXT};
            background: {SURFACE_3};
            border: 1px solid {BORDER};
            padding: 5px;
        }}
        """
    )

