"""Settings -> Dependências health-check and one-click installer tab."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from baixar.deps import (
    DEPENDENCY_SPECS,
    DepInstallWorker,
    DepResult,
    DepSpec,
    DepStatus,
    QuickCheckWorker,
    YtDlpUpdateWorker,
)
from baixar.deps.paths import managed_bin_dir
from baixar.i18n import i18n, tr
from baixar.settings_ui.widgets import ElidedLabel
from baixar.theme import ThemePalette, theme_manager


class _DepHealthRow(QWidget):
    """Compact themed health-check row for a single dependency inside Settings."""

    install_requested = Signal(str)

    def __init__(self, spec: DepSpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._last_result: DepResult | None = None
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(8)

        self._dot = QLabel("●", self)
        self._dot.setFixedWidth(10)
        layout.addWidget(self._dot)

        short_name = "aria2" if spec.key == "aria2" else spec.label
        self._name = QLabel(short_name, self)
        self._name.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        layout.addWidget(self._name)

        self._version = ElidedLabel("", self)
        layout.addWidget(self._version, 1)

        self._status_lbl = QLabel("...", self)
        self._status_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        layout.addWidget(self._status_lbl)

        self._btn = QPushButton(tr("deps.install_btn"), self)
        self._btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn.setFixedHeight(22)
        self._btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn.clicked.connect(lambda: self.install_requested.emit(self.spec.key))
        self._btn.hide()
        layout.addWidget(self._btn)

    def apply_result(self, result: DepResult) -> None:
        self._last_result = result
        self._refresh_visuals(theme_manager.current)

    def set_busy(self, busy: bool) -> None:
        if self._btn.isVisible():
            self._btn.setEnabled(not busy)

    def apply_theme(self, pal: ThemePalette) -> None:
        self._refresh_visuals(pal)

    def _refresh_visuals(self, pal: ThemePalette) -> None:
        self._name.setStyleSheet(
            f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
        )
        self._version.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        self._btn.setStyleSheet(
            f"QPushButton {{ background: {pal.surface_hover}; color: {pal.text};"
            f"  border: 1px solid {pal.border_strong}; border-radius: 6px;"
            "  padding: 0 9px; font-size: 10px; font-weight: 500; }"
            f"QPushButton:hover {{ background: {pal.accent}; color: {pal.accent_text};"
            f"  border-color: {pal.accent}; }}"
            f"QPushButton:disabled {{ color: {pal.text_subtle}; background: {pal.surface_alt}; }}"
        )

        res = self._last_result
        if res is None:
            self._dot.setStyleSheet(f"color: {pal.text_subtle}; font-size: 9px; background: transparent;")
            self._version.setText("")
            self._status_lbl.setText("...")
            self._status_lbl.setStyleSheet(f"color: {pal.text_subtle}; font-size: 11px; background: transparent;")
            self._btn.hide()
            return

        color_map = {
            DepStatus.OK: "#28C840",
            DepStatus.MISSING: "#F5A623",
            DepStatus.INSTALLING: "#F5A623",
            DepStatus.OPTIONAL_MISSING: pal.text_subtle,
            DepStatus.ERROR: "#FF5F56",
            DepStatus.CHECKING: pal.text_muted,
            DepStatus.PENDING: pal.text_subtle,
        }
        status_color = color_map.get(res.status, pal.text_muted)
        self._dot.setStyleSheet(f"color: {status_color}; font-size: 9px; background: transparent;")

        self._version.setText(res.version if res.status == DepStatus.OK else "")
        self.setToolTip(res.detail or "")

        if res.status == DepStatus.OK:
            status_text = tr("deps.ready")
        elif res.status == DepStatus.INSTALLING:
            status_text = f"{res.progress}%" if res.progress is not None else tr("deps.installing_lbl")
        elif res.status == DepStatus.MISSING:
            status_text = tr("deps.missing")
        elif res.status == DepStatus.OPTIONAL_MISSING:
            status_text = tr("deps.optional")
        elif res.status == DepStatus.ERROR:
            status_text = tr("deps.error")
        else:
            status_text = "..."

        self._status_lbl.setText(status_text)
        self._status_lbl.setStyleSheet(
            f"color: {status_color}; font-size: 11px; font-weight: 500; background: transparent;"
        )

        if res.status in (DepStatus.MISSING, DepStatus.OPTIONAL_MISSING):
            self._btn.setText(tr("deps.install_btn"))
            self._btn.show()
        elif res.status == DepStatus.ERROR:
            self._btn.setText(tr("deps.retry"))
            self._btn.show()
        else:
            self._btn.hide()


class DepsSettingsTab(QWidget):
    """Health-check and portable installer pane inside Settings -> Dependências."""

    deps_updated = Signal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._rows: dict[str, _DepHealthRow] = {}
        self._results: dict[str, DepResult] = {}
        self._check_worker: QuickCheckWorker | None = None
        self._install_worker: DepInstallWorker | None = None
        self._update_worker: YtDlpUpdateWorker | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._summary = QLabel(tr("deps.summary_idle"), self)
        self._summary.setWordWrap(True)
        layout.addWidget(self._summary)

        actions = QHBoxLayout()
        actions.setSpacing(6)

        self._update_yt_btn = QPushButton(tr("deps.update_btn"), self)
        self._update_yt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_yt_btn.setFixedHeight(26)
        self._update_yt_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._update_yt_btn.clicked.connect(self.update_yt_dlp_now)
        actions.addWidget(self._update_yt_btn)

        self._bin_btn = QPushButton(tr("deps.open_bin"), self)
        self._bin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._bin_btn.setFixedHeight(26)
        self._bin_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._bin_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(managed_bin_dir()))))
        actions.addWidget(self._bin_btn)

        self._recheck_btn = QPushButton(tr("deps.recheck"), self)
        self._recheck_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._recheck_btn.setFixedHeight(26)
        self._recheck_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._recheck_btn.clicked.connect(self.run_health_check)
        actions.addWidget(self._recheck_btn)
        actions.addStretch(1)
        layout.addLayout(actions)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        scroll_body = QWidget(scroll)
        scroll_body.setStyleSheet("background: transparent;")
        body_layout = QVBoxLayout(scroll_body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self._list_frame = QFrame(scroll_body)
        self._list_frame.setObjectName("SettingsDepsList")
        list_layout = QVBoxLayout(self._list_frame)
        list_layout.setContentsMargins(0, 4, 0, 4)
        list_layout.setSpacing(0)

        for spec in DEPENDENCY_SPECS:
            row = _DepHealthRow(spec, self._list_frame)
            row.install_requested.connect(self.install_dependency)
            self._rows[spec.key] = row
            list_layout.addWidget(row)

        body_layout.addWidget(self._list_frame)
        body_layout.addStretch(1)
        scroll.setWidget(scroll_body)
        layout.addWidget(scroll, 1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._update_yt_btn.setText(tr("deps.update_btn"))
        self._bin_btn.setText(tr("deps.open_bin"))
        self._recheck_btn.setText(tr("deps.recheck"))
        for row in self._rows.values():
            row.apply_theme(theme_manager.current)
        if self._results and not self._is_busy():
            self._update_summary()
        elif not self._is_busy():
            self._summary.setText(tr("deps.summary_idle"))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._summary.setStyleSheet(
            f"color: {pal.text_muted}; font-size: 11px; background: transparent;"
        )
        btn_style = (
            f"QPushButton {{ background: transparent; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px;"
            "  padding: 0 9px; font-size: 11px; }"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong};"
            f"  background: {pal.surface_hover}; }}"
            f"QPushButton:disabled {{ color: {pal.text_subtle}; }}"
        )
        self._update_yt_btn.setStyleSheet(btn_style)
        self._bin_btn.setStyleSheet(btn_style)
        self._recheck_btn.setStyleSheet(btn_style)
        self._list_frame.setStyleSheet(
            f"QFrame#SettingsDepsList {{ background: {pal.surface_alt};"
            f"  border: 1px solid {pal.border}; border-radius: 9px; }}"
        )
        for row in self._rows.values():
            row.apply_theme(pal)

    def set_results(self, results: dict[str, DepResult]) -> None:
        self._results = dict(results)
        for key, res in self._results.items():
            if key in self._rows:
                self._rows[key].apply_result(res)
        self._update_summary()

    def run_health_check(self) -> None:
        if self._is_busy():
            return
        self._set_busy(True)
        self._summary.setText(tr("deps.checking"))
        self._check_worker = QuickCheckWorker(min_duration=0.25, parent=self)
        self._check_worker.completed.connect(self._on_check_done)
        self._check_worker.start()

    def install_dependency(self, key: str) -> None:
        if self._is_busy():
            return
        self._set_busy(True)
        self._summary.setText(tr("deps.installing_key", key=key))
        self._install_worker = DepInstallWorker([key], self)
        self._install_worker.item_updated.connect(self._on_install_item)
        self._install_worker.completed.connect(self._on_install_done)
        self._install_worker.start()

    def update_yt_dlp_now(self) -> None:
        if self._is_busy():
            return
        self._set_busy(True)
        self._summary.setText(tr("deps.updating"))
        self._update_worker = YtDlpUpdateWorker(self._results.get("yt-dlp"), self)
        self._update_worker.progress_changed.connect(
            lambda pct: self._summary.setText(tr("deps.updating_pct", pct=pct))
        )
        self._update_worker.completed.connect(self._on_ytdlp_updated)
        self._update_worker.start()

    def _on_ytdlp_updated(self, result: DepResult | None, error: str) -> None:
        self._update_worker = None
        self._set_busy(False)
        if result is not None:
            self._results[result.key] = result
            if result.key in self._rows:
                self._rows[result.key].apply_result(result)
            self._update_summary()
            self.deps_updated.emit(dict(self._results))
        elif error:
            self._summary.setText(tr("deps.update_err", error=error))

    def _is_busy(self) -> bool:
        c = self._check_worker is not None and self._check_worker.isRunning()
        i = self._install_worker is not None and self._install_worker.isRunning()
        u = self._update_worker is not None and self._update_worker.isRunning()
        return c or i or u

    def _set_busy(self, busy: bool) -> None:
        self._recheck_btn.setEnabled(not busy)
        self._update_yt_btn.setEnabled(not busy)
        for row in self._rows.values():
            row.set_busy(busy)

    def _on_check_done(self, results: dict[str, DepResult]) -> None:
        self._check_worker = None
        self.set_results(results)
        self._set_busy(False)
        self.deps_updated.emit(dict(self._results))

    def _on_install_item(self, res: DepResult) -> None:
        self._results[res.key] = res
        if res.key in self._rows:
            self._rows[res.key].apply_result(res)

    def _on_install_done(self, results: list[DepResult]) -> None:
        for res in results:
            self._results[res.key] = res
            if res.key in self._rows:
                self._rows[res.key].apply_result(res)
        self._install_worker = None
        self._set_busy(False)
        self._update_summary()
        self.deps_updated.emit(dict(self._results))

    def _update_summary(self) -> None:
        ok_count = sum(1 for r in self._results.values() if r.status == DepStatus.OK)
        self._summary.setText(tr("deps.summary_count", ok=ok_count, total=len(DEPENDENCY_SPECS)))
