"""In-window Settings modal overlay (no separate OS window)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRectF, Qt
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from baixar.settings_ui.general_tab import GeneralSettingsTab
from baixar.settings_ui.widgets import CloseIconButton

_NAV_BTN_STYLE = (
    "QPushButton {"
    "  background: transparent; color: #7E7E7E; border: none;"
    "  border-radius: 7px; padding: 7px 10px; text-align: left;"
    "  font-size: 12px; font-weight: 500;"
    "}"
    "QPushButton:hover { color: #DCDCDC; background: #121212; }"
    "QPushButton:checked { background: #1A1A1A; color: #F5F5F5; font-weight: 600; }"
)


class SettingsModal(QWidget):
    """Translucent backdrop + centered settings card rendered inside the main window."""

    BACKDROP_COLOR = QColor(0, 0, 0, 178)

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self._host = host
        self._host.installEventFilter(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)

        self._card = QFrame(self)
        self._card.setObjectName("SettingsCard")
        self._card.setStyleSheet(
            "QFrame#SettingsCard {"
            "  background: #0A0A0A; border: 1px solid #242424; border-radius: 12px;"
            "}"
        )
        card_layout = QHBoxLayout(self._card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # Left sidebar navigation
        sidebar = QFrame(self._card)
        sidebar.setObjectName("SettingsSidebar")
        sidebar.setFixedWidth(140)
        sidebar.setStyleSheet(
            "QFrame#SettingsSidebar {"
            "  background: #070707; border: none;"
            "  border-right: 1px solid #181818;"
            "  border-top-left-radius: 12px; border-bottom-left-radius: 12px;"
            "}"
        )
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 14, 10, 14)
        side_layout.setSpacing(4)

        side_title = QLabel("CONFIGURAÇÕES", sidebar)
        side_title.setStyleSheet(
            "color: #545454; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; padding: 2px 8px 8px 8px; background: transparent;"
        )
        side_layout.addWidget(side_title)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        # Right content area
        right = QWidget(self._card)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(22, 16, 18, 20)
        right_layout.setSpacing(14)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        self._section_title = QLabel("Geral", right)
        self._section_title.setStyleSheet(
            "color: #F2F2F2; font-size: 15px; font-weight: 600; background: transparent;"
        )
        top_bar.addWidget(self._section_title)
        top_bar.addStretch(1)

        close_btn = CloseIconButton(right)
        close_btn.clicked.connect(self.close_modal)
        top_bar.addWidget(close_btn)
        right_layout.addLayout(top_bar)

        self._pages = QStackedWidget(right)
        self.general_tab = GeneralSettingsTab(self._pages)
        self._pages.addWidget(self.general_tab)
        self._pages.addWidget(self._make_empty_page("Opções de tema em breve."))
        self._pages.addWidget(self._make_empty_page("Informações sobre o Hoard em breve."))
        right_layout.addWidget(self._pages, 1)

        for idx, label in enumerate(("Geral", "Tema", "Sobre")):
            btn = QPushButton(label, sidebar)
            btn.setCheckable(True)
            btn.setChecked(idx == 0)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setStyleSheet(_NAV_BTN_STYLE)
            btn.clicked.connect(lambda _=False, i=idx, t=label: self._select_tab(i, t))
            self._nav_group.addButton(btn, idx)
            side_layout.addWidget(btn)

        side_layout.addStretch(1)

        card_layout.addWidget(sidebar)
        card_layout.addWidget(right, 1)

        row.addWidget(self._card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

    def _make_empty_page(self, message: str) -> QWidget:
        page = QWidget(self._pages)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)
        lbl = QLabel(message, page)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #525252; font-size: 12px; background: transparent;")
        layout.addWidget(lbl)
        layout.addStretch(1)
        return page

    def _select_tab(self, index: int, title: str) -> None:
        self._pages.setCurrentIndex(index)
        self._section_title.setText(title)

    def _sync_size(self) -> None:
        rect = self._host.rect()
        self.setGeometry(rect)
        max_w = max(360, rect.width() - 48)
        max_h = max(320, rect.height() - 48)
        card_w = min(max_w, max(480, min(820, int(rect.width() * 0.80))))
        card_h = min(max_h, max(360, min(560, int(rect.height() * 0.72))))
        self._card.setFixedSize(card_w, card_h)

    def open_modal(self) -> None:
        self._sync_size()
        self.raise_()
        self.show()
        self.setFocus()

    def close_modal(self) -> None:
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
            self.close_modal()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_modal()
            event.accept()
            return
        super().keyPressEvent(event)
