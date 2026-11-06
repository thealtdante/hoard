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

from baixar.home_ui.advanced_form import AdvancedForm
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.settings_ui import CloseIconButton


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
        title = QLabel("Modo Avançado", self._card)
        title.setStyleSheet(
            "color: #F2F2F2; font-size: 15px; font-weight: 600; background: transparent;"
        )
        header.addWidget(title)
        header.addStretch(1)

        reset_btn = QPushButton("Restaurar", self._card)
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        reset_btn.setStyleSheet(
            "QPushButton { background: transparent; color: #787878; border: none;"
            "  font-size: 11px; padding: 4px 8px; }"
            "QPushButton:hover { color: #E8E8E8; }"
        )
        reset_btn.clicked.connect(self._reset_defaults)
        header.addWidget(reset_btn)

        close_btn = CloseIconButton(self._card)
        close_btn.clicked.connect(self._apply_and_close)
        header.addWidget(close_btn)
        card_layout.addLayout(header)

        # Scrollable form body
        scroll = QScrollArea(self._card)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: #0A0A0A; width: 6px; margin: 0; }"
            "QScrollBar::handle:vertical { background: #262626; border-radius: 3px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        self._form = AdvancedForm(scroll)
        scroll.setWidget(self._form)
        card_layout.addWidget(scroll, 1)

        # Footer
        footer = QHBoxLayout()
        footer.addStretch(1)
        apply_btn = QPushButton("Aplicar", self._card)
        apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_btn.setFixedHeight(32)
        apply_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        apply_btn.setStyleSheet(
            "QPushButton { background: #F2F2F2; color: #000000; border: none;"
            "  border-radius: 8px; padding: 0 18px; font-size: 12px; font-weight: 600; }"
            "QPushButton:hover { background: #FFFFFF; }"
        )
        apply_btn.clicked.connect(self._apply_and_close)
        footer.addWidget(apply_btn)
        card_layout.addLayout(footer)

        row.addWidget(self._card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        self._form.load_options(self._options)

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

    def open_modal(self) -> None:
        self._form.load_options(self._options)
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
            painter.fillRect(self.rect(), self.BACKDROP_COLOR)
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
        painter.fillPath(path, self.BACKDROP_COLOR)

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
