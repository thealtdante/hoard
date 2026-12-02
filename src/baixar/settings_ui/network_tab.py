"""Settings -> Rede tab for global speed limit and proxy configuration."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QLineEdit, QVBoxLayout, QWidget

from baixar.i18n import i18n, tr
from baixar.settings_ui.widgets import SelectBox
from baixar.theme import ThemePalette, theme_manager


def rate_limit_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("", tr("net.rate_unlimited")),
        ("2M", "2 MB/s"),
        ("5M", "5 MB/s"),
        ("10M", "10 MB/s"),
        ("20M", "20 MB/s"),
    )


class NetworkSettingsTab(QWidget):
    """Global download speed limit and proxy preferences."""

    rate_limit_changed = Signal(str)
    proxy_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._labels: list[QLabel] = []
        self._dividers: list[QFrame] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # Rate limit
        rate_block = QVBoxLayout()
        rate_block.setSpacing(6)
        self._rate_lbl = self._make_label(tr("net.rate_limit"))
        rate_block.addWidget(self._rate_lbl)
        self._rate_combo = SelectBox(self)
        self._rate_combo.setFixedHeight(32)
        for code, text in rate_limit_presets():
            self._rate_combo.addItem(text, code)
        self._rate_combo.currentIndexChanged.connect(
            lambda _i: self.rate_limit_changed.emit(self.rate_limit)
        )
        rate_block.addWidget(self._rate_combo)
        layout.addLayout(rate_block)

        layout.addWidget(self._make_divider())

        # Proxy
        proxy_block = QVBoxLayout()
        proxy_block.setSpacing(6)
        self._proxy_lbl = self._make_label(tr("net.proxy"))
        proxy_block.addWidget(self._proxy_lbl)
        self._proxy_edit = QLineEdit(self)
        self._proxy_edit.setPlaceholderText(tr("net.proxy_ph"))
        self._proxy_edit.setFixedHeight(32)
        self._proxy_edit.editingFinished.connect(
            lambda: self.proxy_changed.emit(self.proxy_url)
        )
        proxy_block.addWidget(self._proxy_edit)

        self._proxy_desc = QLabel(tr("net.proxy_desc"), self)
        self._proxy_desc.setWordWrap(True)
        proxy_block.addWidget(self._proxy_desc)
        layout.addLayout(proxy_block)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._rate_lbl.setText(tr("net.rate_limit"))
        for idx, (_code, text) in enumerate(rate_limit_presets()):
            self._rate_combo.setItemText(idx, text)
        self._proxy_lbl.setText(tr("net.proxy"))
        self._proxy_edit.setPlaceholderText(tr("net.proxy_ph"))
        self._proxy_desc.setText(tr("net.proxy_desc"))

    @property
    def rate_limit(self) -> str:
        return str(self._rate_combo.currentData())

    @property
    def proxy_url(self) -> str:
        return self._proxy_edit.text().strip()

    def apply_saved(self, rate_limit: str, proxy_url: str) -> None:
        idx = self._rate_combo.findData(rate_limit)
        if idx >= 0:
            self._rate_combo.blockSignals(True)
            self._rate_combo.setCurrentIndex(idx)
            self._rate_combo.blockSignals(False)
        self._proxy_edit.blockSignals(True)
        self._proxy_edit.setText(proxy_url)
        self._proxy_edit.blockSignals(False)

    def _make_label(self, text: str) -> QLabel:
        lbl = QLabel(text, self)
        self._labels.append(lbl)
        return lbl

    def _make_divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def apply_theme(self, pal: ThemePalette) -> None:
        for lbl in self._labels:
            lbl.setStyleSheet(
                f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
            )
        for div in self._dividers:
            div.setStyleSheet(f"background: {pal.divider}; border: none;")
        self._proxy_desc.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        self._proxy_edit.setStyleSheet(
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
        )
        self._rate_combo.setStyleSheet(
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 26px 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 24px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        )
