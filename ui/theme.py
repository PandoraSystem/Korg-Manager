"""Pandora®-Dark-Red-Stil mit Korg-Akzenten (Orange, Grün)."""

ORANGE = "#ff9a2e"
GREEN = "#6fd88a"
RED = "#d63a2a"
BG = "#121212"
PANEL = "#1c1c1c"

QSS = f"""
QMainWindow, QWidget {{ background: {BG}; color: #e0e0e0; font-size: 13px; }}
QLabel#title {{ color: {ORANGE}; font-weight: bold; font-size: 15px; }}
QLabel#value {{ color: {GREEN}; font-weight: bold; font-size: 20px; }}
QFrame#panelOrange {{ border: 2px solid {ORANGE}; background: {PANEL}; }}
QFrame#panelGreen {{ border: 2px solid {GREEN}; background: {PANEL}; }}
QFrame#panelGrey {{ border: 1px solid #555; background: {PANEL}; }}
QPushButton {{ background: #8B0000; color: #eee; border: 1px solid #cc0000;
  border-radius: 4px; padding: 6px 14px; }}
QPushButton:hover {{ background: #a00000; }}
QPushButton:pressed {{ background: #660000; }}
QPushButton:disabled {{ background: #3a3a3a; color: #777; border-color: #444; }}
QPushButton:checked {{ background: {ORANGE}; color: #111; }}
QTabWidget::pane {{ border: 1px solid #333; }}
QTabBar::tab {{ background: #3a3d42; color: #aaa; padding: 10px 16px; margin-right: 2px; }}
QTabBar::tab:selected {{ background: {RED}; color: #fff; }}
QComboBox, QLineEdit, QPlainTextEdit, QSpinBox {{ background: #2a2a2a; color: #e0e0e0;
  border: 1px solid #555; border-radius: 4px; padding: 4px 8px; }}
QSlider::groove:vertical {{ background: #333; width: 6px; border-radius: 3px; }}
QSlider::handle:vertical {{ background: {ORANGE}; height: 18px; margin: 0 -7px; border-radius: 3px; }}
QSlider::groove:horizontal {{ background: #333; height: 6px; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {ORANGE}; width: 18px; margin: -7px 0; border-radius: 3px; }}
"""
