"""In-window Advanced Mode modal overlay (no separate OS window)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from baixar.deps import DepResult
from baixar.home_ui.advanced_form import AdvancedForm
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.i18n import i18n, tr
from baixar.settings_ui import CloseIconButton
from baixar.theme import ThemePalette, theme_manager


class AdvancedModal(QWidget):
    """Translucent backdrop + centered Advanced Mode card inside the main window."""

    options_changed = Signal(object)
    BACKDROP_COLOR = QColor(0, 0, 0, 178)

    def __init__(self, host: QWidget, options: AdvancedOptions) -> None:
        super().__init__(host)
        self._host = host
        self._options = options
        self._host.installEventFilter(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.hide()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)

        self._card = QFrame(self)
        self._card.setObjectName("AdvancedCard")
        self._card.setStyleSheet(
            "QFrame#AdvancedCard {"
            "  background: #0A0A0A; border: 1px solid #242424; border-radius: 12px;"
            "}"
        )
        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(22, 16, 22, 16)
        card_layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        self._title = QLabel(tr("adv.title"), self._card)
        header.addWidget(self._title)
        header.addStretch(1)

        self._reset_btn = QPushButton(tr("adv.reset"), self._card)
        self._reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._reset_btn.clicked.connect(self._reset_defaults)
        header.addWidget(self._reset_btn)

        close_btn = CloseIconButton(self._card)
        close_btn.clicked.connect(self._apply_and_close)
        header.addWidget(close_btn)
        card_layout.addLayout(header)

        # Scrollable form body
        self._scroll = QScrollArea(self._card)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._form = AdvancedForm(self._scroll)
        self._scroll.setWidget(self._form)
        card_layout.addWidget(self._scroll, 1)

        # Footer
        footer = QHBoxLayout()
        footer.addStretch(1)
        self._apply_btn = QPushButton(tr("adv.apply"), self._card)
        self._apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_btn.setFixedHeight(32)
        self._apply_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._apply_btn.clicked.connect(self._apply_and_close)
        footer.addWidget(self._apply_btn)
        card_layout.addLayout(footer)

        row.addWidget(self._card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        self._form.load_options(self._options)
        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self._retranslate)
        self.apply_theme(theme_manager.current)

    def _retranslate(self) -> None:
        self._title.setText(tr("adv.title"))
        self._reset_btn.setText(tr("adv.reset"))
        self._apply_btn.setText(tr("adv.apply"))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._backdrop_color = QColor(*pal.backdrop_rgba)
        top_border = pal.bevel_top if pal.is_3d else pal.border_strong
        self._card.setStyleSheet(
            f"QFrame#AdvancedCard {{ background: {pal.surface}; border: 1px solid {pal.border};"
            f"  border-top-color: {top_border}; border-radius: 12px; }}"
        )
        self._title.setStyleSheet(
            f"color: {pal.text}; font-size: 15px; font-weight: 600; background: transparent;"
        )
        self._reset_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {pal.text_muted}; border: none;"
            "  font-size: 11px; padding: 4px 8px; }"
            f"QPushButton:hover {{ color: {pal.text}; }}"
        )
        self._scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            f"QScrollBar:vertical {{ background: {pal.surface}; width: 6px; margin: 0; }}"
            f"QScrollBar::handle:vertical {{ background: {pal.border_strong}; border-radius: 3px; min-height: 24px; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        self._apply_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.accent}; color: {pal.accent_text}; border: none;"
            "  border-radius: 8px; padding: 0 18px; font-size: 12px; font-weight: 600; }"
            f"QPushButton:hover {{ background: {pal.accent_hover}; }}"
        )
        self.update()

    def _reset_defaults(self) -> None:
        fresh = AdvancedOptions()
        for field_name in fresh.__dataclass_fields__:
            setattr(self._options, field_name, getattr(fresh, field_name))
        self._form.load_options(self._options)
        self.options_changed.emit(self._options)

    def _sync_size(self) -> None:
        rect = self._host.rect()
        self.setGeometry(rect)
        max_w = max(360, rect.width() - 48)
        max_h = max(340, rect.height() - 40)
        card_w = min(max_w, max(480, min(860, int(rect.width() * 0.82))))
        card_h = min(max_h, max(400, min(680, int(rect.height() * 0.84))))
        self._card.setFixedSize(card_w, card_h)

    def open_modal(self, url: str = "", deps: dict[str, DepResult] | None = None) -> None:
        self._form.load_options(self._options)
        self._form.set_probe_context(url, deps or {})
        self._sync_size()
        self.raise_()
        self.show()
        self.setFocus()

    def _apply_and_close(self) -> None:
        self._form.save_options(self._options)
        self.options_changed.emit(self._options)
        self.hide()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._host and event.type() == QEvent.Type.Resize and self.isVisible():
            self._sync_size()
        return super().eventFilter(watched, event)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        win = self.window()
        full_bleed = win is not None and (win.isMaximized() or win.isFullScreen())
        if full_bleed:
            painter.fillRect(self.rect(), self._backdrop_color)
            return

        r = 13.0
        w = float(self.width())
        h = float(self.height())
        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.lineTo(w, 0.0)
        path.lineTo(w, h - r)
        path.arcTo(QRectF(w - 2 * r, h - 2 * r, 2 * r, 2 * r), 0.0, -90.0)
        path.lineTo(r, h)
        path.arcTo(QRectF(0.0, h - 2 * r, 2 * r, 2 * r), -90.0, -90.0)
        path.closeSubpath()
        painter.fillPath(path, self._backdrop_color)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._card.geometry().contains(event.position().toPoint()):
            self._apply_and_close()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self._apply_and_close()
            event.accept()
            return
        super().keyPressEvent(event)
