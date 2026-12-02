"""Individual dependency status row for the interactive setup screen."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from baixar.deps import DepResult, DepSpec, DepStatus
from baixar.i18n import i18n, tr
from baixar.settings_ui.widgets import ElidedLabel

_INSTALLABLE_KEYS = frozenset({"yt-dlp", "ffmpeg", "ffprobe", "mutagen", "js_runtime", "aria2"})


class _StatusIcon(QWidget):
    """Crisp 16x16 anti-aliased status glyph with smooth spinner animation."""

    SIZE = 16

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._status = DepStatus.PENDING
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.setInterval(32)
        self._timer.timeout.connect(self._tick)
        self.setFixedSize(self.SIZE, self.SIZE)

    def set_status(self, status: DepStatus) -> None:
        self._status = status
        if status in (DepStatus.CHECKING, DepStatus.INSTALLING):
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._angle = (self._angle + 18) % 360
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() / 2.0, self.height() / 2.0

        if self._status == DepStatus.PENDING:
            painter.setPen(QPen(QColor("#383838"), 1.4))
            painter.drawEllipse(QPointF(cx, cy), 4.5, 4.5)
        elif self._status in (DepStatus.CHECKING, DepStatus.INSTALLING):
            color = QColor("#F5A623") if self._status == DepStatus.INSTALLING else QColor("#D4D4D4")
            pen = QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            rect = QRectF(3.0, 3.0, self.SIZE - 6.0, self.SIZE - 6.0)
            painter.drawArc(rect, -self._angle * 16, 110 * 16)
        elif self._status == DepStatus.OK:
            pen = QPen(QColor("#28C840"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(QPointF(3.8, 8.2), QPointF(6.8, 11.2))
            painter.drawLine(QPointF(6.8, 11.2), QPointF(12.4, 5.2))
        elif self._status == DepStatus.MISSING:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#F5A623"))
            painter.drawEllipse(QPointF(cx, cy), 4.0, 4.0)
        elif self._status == DepStatus.OPTIONAL_MISSING:
            painter.setPen(QPen(QColor("#525252"), 1.4))
            painter.drawEllipse(QPointF(cx, cy), 4.0, 4.0)
        elif self._status == DepStatus.ERROR:
            pen = QPen(QColor("#FF5F56"), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(QPointF(4.5, 4.5), QPointF(11.5, 11.5))
            painter.drawLine(QPointF(11.5, 4.5), QPointF(4.5, 11.5))


class DepRowWidget(QWidget):
    """Single dependency row with live status, version detail, and action."""

    install_requested = Signal(str)

    def __init__(self, spec: DepSpec, show_divider: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._show_divider = show_divider
        self.setFixedHeight(44)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 14, 0)
        layout.setSpacing(10)

        self._icon = _StatusIcon(self)
        layout.addWidget(self._icon)

        self._name_label = QLabel(spec.label, self)
        self._name_label.setStyleSheet(
            "color: #F0F0F0; font-size: 13px; font-weight: 500; background: transparent;"
        )
        layout.addWidget(self._name_label)

        self._desc_label = ElidedLabel(tr(f"deps.desc.{spec.key}"), self)
        self._desc_label.setStyleSheet(
            "color: #5C5C5C; font-size: 11px; background: transparent;"
        )
        layout.addWidget(self._desc_label, 1)

        self._status_label = QLabel(tr("setup.waiting"), self)
        self._status_label.setStyleSheet(
            "color: #5C5C5C; font-size: 12px; background: transparent;"
        )
        layout.addWidget(self._status_label)

        self._action_btn = QPushButton(tr("setup.btn_install"), self)
        self._last_result: DepResult | None = None
        i18n.language_changed.connect(self._retranslate)
        self._action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._action_btn.setFixedHeight(24)
        self._action_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._action_btn.setStyleSheet(
            "QPushButton {"
            "  background: #161616; color: #E8E8E8; border: 1px solid #2A2A2A;"
            "  border-radius: 6px; padding: 0 10px; font-size: 11px; font-weight: 500;"
            "}"
            "QPushButton:hover { background: #222222; border-color: #3A3A3A; }"
            "QPushButton:pressed { background: #2A2A2A; }"
            "QPushButton:disabled { color: #555555; border-color: #1A1A1A; }"
        )
        self._action_btn.clicked.connect(lambda: self.install_requested.emit(self.spec.key))
        self._action_btn.hide()
        layout.addWidget(self._action_btn)

    def apply_result(self, result: DepResult) -> None:
        self._last_result = result
        self._icon.set_status(result.status)

        color_map = {
            DepStatus.PENDING: "#5C5C5C",
            DepStatus.CHECKING: "#A0A0A0",
            DepStatus.OK: "#28C840",
            DepStatus.MISSING: "#F5A623",
            DepStatus.OPTIONAL_MISSING: "#6E6E6E",
            DepStatus.INSTALLING: "#F5A623",
            DepStatus.ERROR: "#FF5F56",
        }
        color = color_map.get(result.status, "#A0A0A0")
        text = self._format_status_text(result)
        self._status_label.setText(text)
        self._status_label.setStyleSheet(
            f"color: {color}; font-size: 12px; background: transparent;"
        )

        can_install = self.spec.key in _INSTALLABLE_KEYS
        if result.status in (DepStatus.MISSING, DepStatus.OPTIONAL_MISSING) and can_install:
            self._action_btn.setText(tr("setup.btn_install"))
            self._action_btn.setEnabled(True)
            self._action_btn.show()
        elif result.status == DepStatus.ERROR and can_install:
            self._action_btn.setText(tr("setup.btn_retry"))
            self._action_btn.setEnabled(True)
            self._action_btn.show()
        else:
            self._action_btn.hide()

    def _retranslate(self) -> None:
        self._desc_label.setText(tr(f"deps.desc.{self.spec.key}"))
        if self._last_result is not None:
            self.apply_result(self._last_result)
        else:
            self._status_label.setText(tr("setup.waiting"))

    def set_busy(self, busy: bool) -> None:
        if self._action_btn.isVisible():
            self._action_btn.setEnabled(not busy)

    def _format_status_text(self, result: DepResult) -> str:
        if result.status == DepStatus.OK:
            return f"ok · {result.detail}" if result.detail else "ok"
        return result.detail or result.status.value

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if not self._show_divider:
            return
        painter = QPainter(self)
        painter.setPen(QPen(QColor("#141414"), 1.0))
        y = self.height() - 1
        painter.drawLine(14, y, self.width() - 14, y)
