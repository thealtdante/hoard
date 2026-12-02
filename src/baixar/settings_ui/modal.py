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

from baixar.deps import DepResult, DepStatus
from baixar.i18n import i18n, tr
from baixar.settings_ui.about_tab import AboutSettingsTab
from baixar.settings_ui.deps_tab import DepsSettingsTab
from baixar.settings_ui.downloads_tab import DownloadsSettingsTab
from baixar.settings_ui.general_tab import GeneralSettingsTab
from baixar.settings_ui.network_tab import NetworkSettingsTab
from baixar.settings_ui.theme_tab import ThemeSettingsTab
from baixar.settings_ui.widgets import CloseIconButton
from baixar.theme import ThemePalette, theme_manager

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
        self.setCursor(Qt.CursorShape.ArrowCursor)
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
        self._sidebar = QFrame(self._card)
        self._sidebar.setObjectName("SettingsSidebar")
        self._sidebar.setFixedWidth(132)
        sidebar = self._sidebar
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 14, 10, 14)
        side_layout.setSpacing(4)

        self._side_title = QLabel(tr("set.sidebar"), sidebar)
        side_layout.addWidget(self._side_title)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        # Right content area
        right = QWidget(self._card)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(22, 16, 18, 20)
        right_layout.setSpacing(14)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        self._section_title = QLabel(tr("set.tab.general"), right)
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
        self.downloads_tab = DownloadsSettingsTab(self._pages)
        self.network_tab = NetworkSettingsTab(self._pages)
        self.deps_tab = DepsSettingsTab(self._pages)
        self.theme_tab = ThemeSettingsTab(self._pages)
        self.about_tab = AboutSettingsTab(self._pages)
        self._pages.addWidget(self.general_tab)
        self._pages.addWidget(self.downloads_tab)
        self._pages.addWidget(self.network_tab)
        self._pages.addWidget(self.deps_tab)
        self._pages.addWidget(self.theme_tab)
        self._pages.addWidget(self.about_tab)
        right_layout.addWidget(self._pages, 1)

        self.deps_tab.deps_updated.connect(self._on_deps_updated)
        self.downloads_tab.install_aria2_requested.connect(self._open_deps_and_install_aria2)

        self._tab_keys = (
            "set.tab.general",
            "set.tab.downloads",
            "set.tab.network",
            "set.tab.deps",
            "set.tab.theme",
            "set.tab.about",
        )
        self._nav_buttons: list[QPushButton] = []
        for idx, key in enumerate(self._tab_keys):
            btn = QPushButton(tr(key), sidebar)
            btn.setCheckable(True)
            btn.setChecked(idx == 0)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(lambda _=False, i=idx, k=key: self._select_tab(i, tr(k)))
            self._nav_group.addButton(btn, idx)
            self._nav_buttons.append(btn)
            side_layout.addWidget(btn)

        side_layout.addStretch(1)

        card_layout.addWidget(sidebar)
        card_layout.addWidget(right, 1)

        row.addWidget(self._card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._side_title.setText(tr("set.sidebar"))
        for idx, key in enumerate(self._tab_keys):
            self._nav_buttons[idx].setText(tr(key))
        current_idx = self._pages.currentIndex()
        if 0 <= current_idx < len(self._tab_keys):
            self._section_title.setText(tr(self._tab_keys[current_idx]))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._backdrop_color = QColor(*pal.backdrop_rgba)
        top_border = pal.bevel_top if pal.is_3d else pal.border_strong
        self._card.setStyleSheet(
            f"QFrame#SettingsCard {{ background: {pal.surface}; border: 1px solid {pal.border};"
            f"  border-top-color: {top_border}; border-radius: 12px; }}"
        )
        self._sidebar.setStyleSheet(
            f"QFrame#SettingsSidebar {{ background: {pal.bg}; border: none;"
            f"  border-right: 1px solid {pal.divider};"
            "  border-top-left-radius: 12px; border-bottom-left-radius: 12px; }"
        )
        self._side_title.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; padding: 2px 8px 8px 8px; background: transparent;"
        )
        self._section_title.setStyleSheet(
            f"color: {pal.text}; font-size: 15px; font-weight: 600; background: transparent;"
        )
        nav_style = (
            f"QPushButton {{ background: transparent; color: {pal.text_muted}; border: none;"
            "  border-radius: 7px; padding: 7px 10px; text-align: left; font-size: 12px; font-weight: 500; }"
            f"QPushButton:hover {{ color: {pal.text}; background: {pal.surface_alt}; }}"
            f"QPushButton:checked {{ background: {pal.surface_hover}; color: {pal.text}; font-weight: 600; }}"
        )
        for btn in self._nav_buttons:
            btn.setStyleSheet(nav_style)
        self.update()

    def _make_empty_page(self, lbl: QLabel) -> QWidget:
        page = QWidget(self._pages)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addStretch(1)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)
        layout.addStretch(1)
        return page

    def sync_deps(self, results: dict[str, DepResult]) -> None:
        self.deps_tab.set_results(results)
        self._on_deps_updated(results)

    def _on_deps_updated(self, results: dict[str, DepResult]) -> None:
        aria = results.get("aria2")
        self.downloads_tab.set_aria2_available(aria is not None and aria.status == DepStatus.OK)

    def _open_deps_and_install_aria2(self) -> None:
        self._nav_buttons[3].setChecked(True)
        self._select_tab(3, tr("set.tab.deps"))
        self.deps_tab.install_dependency("aria2")

    def _select_tab(self, index: int, title: str) -> None:
        self._pages.setCurrentIndex(index)
        self._section_title.setText(title)

    def _sync_size(self) -> None:
        rect = self._host.rect()
        self.setGeometry(rect)
        max_w = max(360, rect.width() - 36)
        max_h = max(320, rect.height() - 36)
        card_w = min(max_w, max(480, min(780, int(rect.width() * 0.88))))
        card_h = min(max_h, max(400, min(580, int(rect.height() * 0.80))))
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
