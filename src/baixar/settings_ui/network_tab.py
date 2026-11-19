"""Settings -> Rede tab for global speed limit and proxy configuration."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QFrame, QLabel, QLineEdit, QVBoxLayout, QWidget

from baixar.theme import ThemePalette, theme_manager

RATE_LIMIT_PRESETS: tuple[tuple[str, str], ...] = (
    ("", "Ilimitado"),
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
        rate_block.addWidget(self._make_label("Limite de velocidade"))
        self._rate_combo = QComboBox(self)
        self._rate_combo.setFixedHeight(32)
        self._rate_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        for code, text in RATE_LIMIT_PRESETS:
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
        proxy_block.addWidget(self._make_label("Proxy global (opcional)"))
        self._proxy_edit = QLineEdit(self)
        self._proxy_edit.setPlaceholderText("ex.: http://127.0.0.1:8080 ou socks5://127.0.0.1:1080")
        self._proxy_edit.setFixedHeight(32)
        self._proxy_edit.editingFinished.connect(
            lambda: self.proxy_changed.emit(self.proxy_url)
        )
        proxy_block.addWidget(self._proxy_edit)

        self._proxy_desc = QLabel(
            "Aplicado automaticamente a todos os downloads e verificações de duração.",
            self,
        )
        self._proxy_desc.setWordWrap(True)
        proxy_block.addWidget(self._proxy_desc)
        layout.addLayout(proxy_block)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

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
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 24px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        )
