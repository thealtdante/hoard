"""In-window modal popup notifying the user of a new Hoard release."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.i18n import i18n, tr
from baixar.theme import ThemePalette, theme_manager
from baixar.updater.checker import AppReleaseInfo


class AppUpdateDialog(QWidget):
    """Centered translucent overlay card for in-app update notifications."""

    update_clicked = Signal(object)

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self._host = host
        self._host.installEventFilter(self)
        self._release: AppReleaseInfo | None = None
        self._busy = False
        self._backdrop_color = QColor(0, 0, 0, 178)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)

        self._card = QFrame(self)
        self._card.setObjectName("UpdatePopupCard")
        self._card.setFixedWidth(320)
        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(22, 20, 22, 18)
        card_layout.setSpacing(14)

        self._title = QLabel("", self._card)
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setWordWrap(True)
        card_layout.addWidget(self._title)

        self._status = QLabel("", self._card)
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setWordWrap(True)
        self._status.hide()
        card_layout.addWidget(self._status)

        self._progress = QProgressBar(self._card)
        self._progress.setRange(0, 100)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        self._progress.hide()
        card_layout.addWidget(self._progress)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self._update_btn = QPushButton(tr("upd.update_now"), self._card)
        self._update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_btn.setFixedHeight(34)
        self._update_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._update_btn.clicked.connect(self._on_update_clicked)
        btns.addWidget(self._update_btn, 1)

        self._close_btn = QPushButton(tr("upd.close"), self._card)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setFixedHeight(34)
        self._close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._close_btn.clicked.connect(self.close_dialog)
        btns.addWidget(self._close_btn, 1)
        card_layout.addLayout(btns)

        row.addWidget(self._card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    @property
    def current_release(self) -> AppReleaseInfo | None:
        return self._release

    def open_release(self, release: AppReleaseInfo) -> None:
        self._release = release
        self._busy = False
        self._title.setText(tr("upd.title", version=release.version))
        self._status.hide()
        self._progress.hide()
        self._progress.setValue(0)
        self._update_btn.setEnabled(True)
        self._close_btn.setEnabled(True)
        self._sync_size()
        self.raise_()
        self.show()
        self.setFocus()

    def set_downloading(self, pct: int | None = None) -> None:
        self._busy = True
        self._update_btn.setEnabled(False)
        self._close_btn.setEnabled(False)
        self._status.setText(
            tr("upd.downloading_pct", pct=pct) if pct is not None else tr("upd.downloading")
        )
        self._status.show()
        self._progress.show()
        if pct is not None:
            self._progress.setRange(0, 100)
            self._progress.setValue(pct)
        else:
            self._progress.setRange(0, 0)

    def set_status_message(self, text: str, allow_close: bool = True) -> None:
        self._busy = not allow_close
        self._progress.hide()
        self._status.setText(text)
        self._status.show()
        self._update_btn.setEnabled(allow_close)
        self._close_btn.setEnabled(allow_close)

    def close_dialog(self) -> None:
        if not self._busy:
            self.hide()

    def retranslate_ui(self, _lang: str = "") -> None:
        if self._release is not None:
            self._title.setText(tr("upd.title", version=self._release.version))
        self._update_btn.setText(tr("upd.update_now"))
        self._close_btn.setText(tr("upd.close"))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._backdrop_color = QColor(*pal.backdrop_rgba)
        top_border = pal.bevel_top if pal.is_3d else pal.border_strong
        self._card.setStyleSheet(
            f"QFrame#UpdatePopupCard {{ background: {pal.surface}; border: 1px solid {pal.border};"
            f"  border-top-color: {top_border}; border-radius: 12px; }}"
        )
        self._title.setStyleSheet(
            f"color: {pal.text}; font-size: 14px; font-weight: 600; background: transparent;"
        )
        self._status.setStyleSheet(
            f"color: {pal.text_muted}; font-size: 11px; background: transparent;"
        )
        self._progress.setStyleSheet(
            f"QProgressBar {{ background: {pal.border}; border: none; border-radius: 2px; }}"
            f"QProgressBar::chunk {{ background: {pal.accent}; border-radius: 2px; }}"
        )
        self._update_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.accent}; color: {pal.accent_text}; border: none;"
            "  border-radius: 8px; font-size: 12px; font-weight: 600; }"
            f"QPushButton:hover {{ background: {pal.accent_hover}; }}"
            f"QPushButton:pressed {{ background: {pal.accent_pressed}; }}"
            f"QPushButton:disabled {{ background: {pal.surface_alt}; color: {pal.text_subtle}; }}"
        )
        self._close_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 8px; font-size: 12px; font-weight: 500; }}"
            f"QPushButton:hover {{ border-color: {pal.border_strong}; background: {pal.surface_hover}; }}"
            f"QPushButton:disabled {{ color: {pal.text_subtle}; }}"
        )
        self.update()

    def _on_update_clicked(self) -> None:
        if self._release is not None and not self._busy:
            self.update_clicked.emit(self._release)

    def _sync_size(self) -> None:
        self.setGeometry(self._host.rect())

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._host and event.type() == QEvent.Type.Resize and self.isVisible():
            self._sync_size()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_dialog()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._card.geometry().contains(event.pos()):
            self.close_dialog()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        win = self.window()
        if win is not None and (win.isMaximized() or win.isFullScreen()):
            painter.fillRect(self.rect(), self._backdrop_color)
            return
        r = 13.0
        w, h = float(self.width()), float(self.height())
        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.lineTo(w, 0.0)
        path.lineTo(w, h - r)
        path.arcTo(QRectF(w - 2 * r, h - 2 * r, 2 * r, 2 * r), 0.0, -90.0)
        path.lineTo(r, h)
        path.arcTo(QRectF(0.0, h - 2 * r, 2 * r, 2 * r), -90.0, -90.0)
        path.closeSubpath()
        painter.fillPath(path, self._backdrop_color)
