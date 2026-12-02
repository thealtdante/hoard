"""Minimal fast startup loading view with centered spinner and 'Carregando...'."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from baixar.i18n import i18n, tr
from baixar.theme import ThemePalette, theme_manager


class _LoadingRing(QWidget):
    """Smooth anti-aliased rotating arc spinner."""

    SIZE = 34

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._angle = 0
        self.setFixedSize(self.SIZE, self.SIZE)
        self._timer = QTimer(self)
        self._timer.setInterval(20)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _tick(self) -> None:
        self._angle = (self._angle + 12) % 360
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pal = theme_manager.current

        rect = QRectF(3.5, 3.5, self.SIZE - 7.0, self.SIZE - 7.0)
        painter.setPen(QPen(QColor(pal.border), 2.4))
        painter.drawEllipse(rect)

        arc_pen = QPen(QColor(pal.accent), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(arc_pen)
        painter.drawArc(rect, -self._angle * 16, 100 * 16)


class SplashView(QWidget):
    """Centered mini loading screen displayed briefly while checking core deps."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addStretch(1)

        self._ring = _LoadingRing(self)
        layout.addWidget(self._ring, 0, Qt.AlignmentFlag.AlignHCenter)

        self._label = QLabel(tr("splash.checking"), self)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label, 0, Qt.AlignmentFlag.AlignHCenter)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(lambda: self._label.setText(tr("splash.checking")))
        self.apply_theme(theme_manager.current)

    def apply_theme(self, pal: ThemePalette) -> None:
        self._label.setStyleSheet(
            f"color: {pal.text_muted}; font-size: 12px; font-weight: 500;"
            " letter-spacing: 0.3px; background: transparent;"
        )
        self._ring.update()

    def start_animation(self) -> None:
        self._ring.start()

    def stop_animation(self) -> None:
        self._ring.stop()
