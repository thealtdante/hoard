"""Reusable layout and combo-box helpers for GeneralSettingsTab."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from baixar.settings_ui.widgets import FolderIconButton, SelectBox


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
