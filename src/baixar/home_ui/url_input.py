"""URL input bar with smooth edge fade, Paste/Clear, .txt picker, and Drag & Drop."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QLinearGradient,
    QPainter,
    QPaintEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

from baixar.downloader import count_batch_links
from baixar.i18n import i18n, tr
from baixar.theme import ThemePalette, theme_manager


class _FadingLineEdit(QLineEdit):
    """QLineEdit that softly fades overflowing text edges instead of hard-clipping."""

    FADE_WIDTH = 22.0

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        text = self.text()
        if not text:
            return

        text_w = self.fontMetrics().horizontalAdvance(text)
        w = float(self.width())
        h = float(self.height())
        if text_w <= w - 4.0:
            return

        surface = QColor(theme_manager.current.surface)
        clear = QColor(surface.red(), surface.green(), surface.blue(), 0)
        fade = min(self.FADE_WIDTH, w * 0.25)

        painter = QPainter(self)
        painter.setPen(Qt.PenStyle.NoPen)

        # Left fade when cursor/scroll moved away from start
        if self.cursorPosition() > 0:
            left_grad = QLinearGradient(0.0, 0.0, fade, 0.0)
            left_grad.setColorAt(0.0, surface)
            left_grad.setColorAt(1.0, clear)
            painter.fillRect(QRectF(0.0, 0.0, fade, h), left_grad)

        # Right fade whenever text overflows
        right_grad = QLinearGradient(w - fade, 0.0, w, 0.0)
        right_grad.setColorAt(0.0, clear)
        right_grad.setColorAt(1.0, surface)
        painter.fillRect(QRectF(w - fade, 0.0, fade, h), right_grad)


class UrlInputBar(QFrame):
    """Single URL input that also accepts .txt batch files via button or Drag & Drop."""

    submitted = Signal()
    activated = Signal()
    changed = Signal()
    invalid_batch = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._batch_file: Path | None = None
        self._batch_count = 0
        self._drag_active = False

        self.setObjectName("UrlInputFrame")
        self.setFixedHeight(46)
        self.setAcceptDrops(True)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 8, 0)
        row.setSpacing(6)

        self._input = _FadingLineEdit(self)
        self._input.setPlaceholderText(tr("home.url_placeholder"))
        self._input.textChanged.connect(self._on_text_changed)
        self._input.returnPressed.connect(self.submitted.emit)
        row.addWidget(self._input, 1)

        self._txt_btn = QPushButton(".txt", self)
        self._txt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._txt_btn.setFixedHeight(28)
        self._txt_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._txt_btn.setToolTip(tr("home.txt_tip"))
        self._txt_btn.clicked.connect(self._pick_txt_file)
        row.addWidget(self._txt_btn)

        self._paste_btn = QPushButton(tr("home.paste_tip").split()[0], self)
        self._paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paste_btn.setFixedHeight(28)
        self._paste_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._paste_btn.clicked.connect(self._on_paste_or_clear)
        row.addWidget(self._paste_btn)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self._retranslate)
        self.apply_theme(theme_manager.current)

    @property
    def batch_file(self) -> Path | None:
        return self._batch_file

    @property
    def url_text(self) -> str:
        return "" if self._batch_file is not None else self._input.text().strip()

    def focus_input(self) -> None:
        self._input.setFocus()

    def set_interactive(self, enabled: bool) -> None:
        self._input.setEnabled(enabled)
        self._txt_btn.setEnabled(enabled)
        self._paste_btn.setEnabled(enabled)
        self.setAcceptDrops(enabled)

    def load_batch_file(self, path: Path) -> bool:
        if path.suffix.lower() != ".txt" or not path.is_file():
            self.invalid_batch.emit(tr("home.invalid_url"))
            return False

        count = count_batch_links(path)
        if count <= 0:
            self.invalid_batch.emit(tr("home.invalid_url"))
            return False

        self._batch_file = path
        self._batch_count = count
        self._input.setReadOnly(True)
        self._input.setText(tr("home.batch_links", name=path.name, count=count))
        self._input.setCursorPosition(0)
        self._input.setToolTip(str(path))
        self._txt_btn.hide()
        self._paste_btn.setText(tr("home.clear"))
        self.activated.emit()
        self.changed.emit()
        return True

    def clear_all(self) -> None:
        self._batch_file = None
        self._batch_count = 0
        self._input.setReadOnly(False)
        self._input.setToolTip("")
        self._input.clear()
        self._txt_btn.show()
        self._paste_btn.setText(tr("home.paste_tip").split()[0])
        self._input.setFocus()
        self.changed.emit()

    def _retranslate(self) -> None:
        self._input.setPlaceholderText(tr("home.url_placeholder"))
        self._txt_btn.setToolTip(tr("home.txt_tip"))
        self._paste_btn.setToolTip(tr("home.paste_tip"))
        if self._batch_file is not None:
            self._paste_btn.setText(tr("home.clear"))
            self._input.setText(tr("home.batch_links", name=self._batch_file.name, count=self._batch_count))
        else:
            has_text = bool(self._input.text().strip())
            self._paste_btn.setText(tr("home.clear") if has_text else tr("home.paste_tip").split()[0])

    def apply_theme(self, pal: ThemePalette) -> None:
        bevel = f" border-top-color: {pal.bevel_top}; border-bottom: 2px solid {pal.bg};" if pal.is_3d else ""
        border_col = pal.accent if self._drag_active else pal.border
        self.setStyleSheet(
            f"QFrame#UrlInputFrame {{ background: {pal.surface}; border: 1px solid {border_col};"
            f"{bevel} border-radius: 10px; }}"
            f"QFrame#UrlInputFrame:focus-within {{ border-color: {pal.border_strong}; }}"
        )
        self._input.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; color: {pal.text};"
            f"  font-size: 13px; selection-background-color: {pal.border_strong}; }}"
        )
        btn_style = (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px;"
            "  padding: 0 9px; font-size: 11px; font-weight: 500; }"
            f"QPushButton:hover {{ color: {pal.text}; background: {pal.surface_hover};"
            f"  border-color: {pal.border_strong}; }}"
        )
        self._txt_btn.setStyleSheet(btn_style)
        self._paste_btn.setStyleSheet(btn_style)
        self._input.update()

    def _on_text_changed(self, text: str) -> None:
        if self._batch_file is None:
            has_text = bool(text.strip())
            self._paste_btn.setText(tr("home.clear") if has_text else tr("home.paste_tip").split()[0])
            self._txt_btn.setVisible(not has_text)
            self.changed.emit()

    def _on_paste_or_clear(self) -> None:
        if self._batch_file is not None or self._input.text().strip():
            self.clear_all()
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            pasted = clipboard.text().strip()
            if pasted:
                maybe_path = Path(pasted)
                if maybe_path.suffix.lower() == ".txt" and maybe_path.is_file():
                    self.load_batch_file(maybe_path)
                else:
                    self._input.setText(pasted)
                    self._input.setCursorPosition(0)
                    self.activated.emit()

    def _pick_txt_file(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self, tr("home.txt_dialog"), "", tr("home.txt_filter")
        )
        if chosen:
            self.load_batch_file(Path(chosen))

    def _extract_txt_drop(self, event: QDragEnterEvent | QDropEvent) -> Path | None:
        mime = event.mimeData()
        if not mime or not mime.hasUrls():
            return None
        for url in mime.urls():
            if url.isLocalFile():
                p = Path(url.toLocalFile())
                if p.suffix.lower() == ".txt" and p.is_file():
                    return p
        return None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._extract_txt_drop(event) is not None:
            self._drag_active = True
            self.apply_theme(theme_manager.current)
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._drag_active = False
        self.apply_theme(theme_manager.current)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._drag_active = False
        self.apply_theme(theme_manager.current)
        txt = self._extract_txt_drop(event)
        if txt is not None:
            self.load_batch_file(txt)
            event.acceptProposedAction()
            return
        super().dropEvent(event)
