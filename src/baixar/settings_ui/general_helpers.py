"""Reusable layout and combo-box helpers for GeneralSettingsTab."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from baixar.settings_ui.presets import build_general_styles
from baixar.settings_ui.widgets import FolderIconButton, SelectBox
from baixar.theme import ThemePalette


def build_folder_row(
    label: QLabel,
    initial: Path,
    on_pick: Callable[[], None],
    on_commit: Callable[[], None],
    parent: QWidget,
    layout: QVBoxLayout,
) -> tuple[QLineEdit, FolderIconButton]:
    """Append a labeled path QLineEdit + folder picker button row to layout."""
    layout.addWidget(label)
    row = QHBoxLayout()
    row.setSpacing(8)
    edit = QLineEdit(str(initial), parent)
    edit.setFixedHeight(32)
    edit.setToolTip(str(initial))
    edit.editingFinished.connect(on_commit)
    row.addWidget(edit, 1)
    btn = FolderIconButton(parent)
    btn.clicked.connect(on_pick)
    row.addWidget(btn)
    layout.addLayout(row)
    return edit, btn


def labeled_col(sub_label: QLabel, widget: QWidget) -> QVBoxLayout:
    """Wrap a widget under a small sub-label inside a vertical column."""
    col = QVBoxLayout()
    col.setSpacing(4)
    col.addWidget(sub_label)
    col.addWidget(widget)
    return col


def make_combo(items: Sequence[tuple[str, str]], parent: QWidget) -> SelectBox:
    """Create a fixed-height SelectBox populated with (data, label) pairs."""
    combo = SelectBox(parent)
    combo.setFixedHeight(32)
    for code, text in items:
        combo.addItem(text, code)
    return combo


def refresh_combo_labels(combo: SelectBox, items: Sequence[tuple[str, str]]) -> None:
    """Update item labels on an existing SelectBox without losing current selection."""
    cur = str(combo.currentData())
    combo.blockSignals(True)
    for idx, (_code, text) in enumerate(items):
        if idx < combo.count():
            combo.setItemText(idx, text)
    pos = combo.findData(cur)
    if pos >= 0:
        combo.setCurrentIndex(pos)
    combo.blockSignals(False)


def set_combo_value(combo: SelectBox, value: str) -> None:
    """Select an item by its data value without emitting signals."""
    idx = combo.findData(value)
    if idx >= 0:
        combo.blockSignals(True)
        combo.setCurrentIndex(idx)
        combo.blockSignals(False)


def apply_general_theme(
    pal: ThemePalette,
    labels: list[QLabel],
    sublabels: list[QLabel],
    dividers: list[QFrame],
    combos: list[SelectBox],
    edits: tuple[QLineEdit, ...],
    buttons: tuple[QPushButton, ...],
    turbo_desc: QLabel | None = None,
    sys_feedback: QLabel | None = None,
    turbo_warn: QFrame | None = None,
    turbo_warn_lbl: QLabel | None = None,
    install_aria_btn: QPushButton | None = None,
) -> None:
    """Apply active ThemePalette styles to General/Downloads settings widgets."""
    for lbl in labels:
        lbl.setStyleSheet(f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;")
    for sub in sublabels:
        sub.setStyleSheet(f"color: {pal.text_subtle}; font-size: 10px; background: transparent;")
    for div in dividers:
        div.setStyleSheet(f"background: {pal.divider}; border: none;")
    if turbo_desc is not None:
        turbo_desc.setStyleSheet(f"color: {pal.text_subtle}; font-size: 11px; background: transparent;")
    if sys_feedback is not None:
        sys_feedback.setStyleSheet(f"color: {pal.text_muted}; font-size: 11px; background: transparent;")
    styles = build_general_styles(pal)
    for edit in edits:
        edit.setStyleSheet(styles["edit"])
    for combo in combos:
        combo.setStyleSheet(styles["combo"])
    for btn in buttons:
        btn.setStyleSheet(styles["btn"])
    if turbo_warn is not None:
        turbo_warn.setStyleSheet(styles["warn_frame"])
    if turbo_warn_lbl is not None:
        turbo_warn_lbl.setStyleSheet("color: #F5A623; font-size: 11px; background: transparent;")
    if install_aria_btn is not None:
        install_aria_btn.setStyleSheet(styles["warn_btn"])
