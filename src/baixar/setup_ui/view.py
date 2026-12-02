"""Interactive initial setup view for verifying and installing dependencies."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.deps import (
    DEPENDENCY_SPECS,
    DepCheckWorker,
    DepInstallWorker,
    DepResult,
    DepStatus,
)
from baixar.i18n import i18n, tr
from baixar.installer import install_native_app, is_native_installed
from baixar.settings_ui import ToggleSwitch
from baixar.setup_ui.row import DepRowWidget


class SetupView(QWidget):
    """Centered interactive dependency setup view on a pure black canvas."""

    setup_completed = Signal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._rows: dict[str, DepRowWidget] = {}
        self._results: dict[str, DepResult] = {}
        self._check_worker: DepCheckWorker | None = None
        self._install_worker: DepInstallWorker | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 24)
        outer.addStretch(1)

        center_row = QHBoxLayout()
        center_row.addStretch(1)

        self._panel = QWidget(panel_parent := self)
        self._panel.setFixedWidth(560)
        panel = self._panel
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.setSpacing(14)

        self._title = QLabel("Verificando dependências...", panel)
        self._title.setStyleSheet(
            "color: #F5F5F5; font-size: 18px; font-weight: 600; background: transparent;"
        )
        panel_layout.addWidget(self._title)

        self._subtitle = QLabel(tr("setup.subtitle"), panel)
        self._subtitle.setStyleSheet(
            "color: #787878; font-size: 12px; background: transparent;"
        )
        panel_layout.addWidget(self._subtitle)

        self._progress = QProgressBar(panel)
        self._progress.setRange(0, 1000)
        self._progress.setValue(0)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        self._progress.setStyleSheet(
            "QProgressBar { background: #161616; border: none; border-radius: 2px; }"
            "QProgressBar::chunk { background: #EDEDED; border-radius: 2px; }"
        )
        self._progress_anim = QPropertyAnimation(self._progress, b"value", self)
        self._progress_anim.setDuration(220)
        self._progress_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        panel_layout.addWidget(self._progress)

        req_specs = [s for s in DEPENDENCY_SPECS if s.required]
        opt_specs = [s for s in DEPENDENCY_SPECS if not s.required]

        self._req_sec_lbl = self._build_section_label(tr("setup.required"), panel)
        panel_layout.addWidget(self._req_sec_lbl)
        panel_layout.addWidget(self._build_group_frame(req_specs, panel))

        self._opt_sec_lbl = self._build_section_label(tr("setup.optional"), panel)
        panel_layout.addWidget(self._opt_sec_lbl)
        panel_layout.addWidget(self._build_group_frame(opt_specs, panel))

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 4, 0, 0)
        actions.setSpacing(8)

        self._recheck_btn = QPushButton(tr("deps.recheck"), panel)
        self._recheck_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._recheck_btn.setFixedHeight(32)
        self._recheck_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._recheck_btn.setStyleSheet(
            "QPushButton {"
            "  background: transparent; color: #9A9A9A; border: 1px solid #222222;"
            "  border-radius: 8px; padding: 0 14px; font-size: 12px;"
            "}"
            "QPushButton:hover { color: #F0F0F0; border-color: #363636; background: #111111; }"
            "QPushButton:disabled { color: #444444; border-color: #161616; }"
        )
        self._recheck_btn.clicked.connect(self.start_check)
        actions.addWidget(self._recheck_btn)

        self._shortcut_row = QWidget(panel)
        self._shortcut_row.setStyleSheet("background: transparent;")
        shortcut_layout = QHBoxLayout(self._shortcut_row)
        shortcut_layout.setContentsMargins(2, 2, 2, 0)
        shortcut_layout.setSpacing(10)
        self._shortcut_lbl = QLabel(tr("setup.create_shortcut"), self._shortcut_row)
        self._shortcut_lbl.setStyleSheet("color: #9A9A9A; font-size: 12px; background: transparent;")
        self._shortcut_toggle = ToggleSwitch(checked=True, parent=self._shortcut_row)
        shortcut_layout.addWidget(self._shortcut_lbl, 1)
        shortcut_layout.addWidget(self._shortcut_toggle)
        self._shortcut_row.setVisible(not is_native_installed())
        panel_layout.addWidget(self._shortcut_row)

        actions.addStretch(1)

        self._install_all_btn = QPushButton(tr("setup.install_essentials"), panel)
        self._install_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._install_all_btn.setFixedHeight(32)
        self._install_all_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._install_all_btn.setStyleSheet(
            "QPushButton {"
            "  background: #1A1A1A; color: #F5F5F5; border: 1px solid #303030;"
            "  border-radius: 8px; padding: 0 14px; font-size: 12px; font-weight: 500;"
            "}"
            "QPushButton:hover { background: #242424; border-color: #444444; }"
            "QPushButton:disabled { color: #555555; background: #101010; }"
        )
        self._install_all_btn.clicked.connect(self._install_missing)
        self._install_all_btn.hide()
        actions.addWidget(self._install_all_btn)

        self._continue_btn = QPushButton(tr("setup.continue"), panel)
        self._continue_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._continue_btn.setFixedHeight(32)
        self._continue_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._continue_btn.setEnabled(False)
        self._continue_btn.setStyleSheet(
            "QPushButton {"
            "  background: #F2F2F2; color: #000000; border: none;"
            "  border-radius: 8px; padding: 0 18px; font-size: 12px; font-weight: 600;"
            "}"
            "QPushButton:hover { background: #FFFFFF; }"
            "QPushButton:pressed { background: #DCDCDC; }"
            "QPushButton:disabled { background: #1A1A1A; color: #525252; }"
        )
        self._continue_btn.clicked.connect(self._on_continue)
        actions.addWidget(self._continue_btn)

        panel_layout.addLayout(actions)
        center_row.addWidget(panel)
        center_row.addStretch(1)

        outer.addLayout(center_row)
        outer.addStretch(1)
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self) -> None:
        self._req_sec_lbl.setText(tr("setup.required"))
        self._opt_sec_lbl.setText(tr("setup.optional"))
        self._recheck_btn.setText(tr("deps.recheck"))
        self._shortcut_lbl.setText(tr("setup.create_shortcut"))
        self._install_all_btn.setText(tr("setup.install_essentials"))
        self._continue_btn.setText(tr("setup.continue"))
        if self._results:
            self._refresh_summary()

    def _on_continue(self) -> None:
        if self._shortcut_row.isVisible() and self._shortcut_toggle.isChecked():
            try:
                install_native_app()
            except OSError:
                pass
        self.setup_completed.emit(dict(self._results))

    def _build_section_label(self, text: str, parent: QWidget) -> QLabel:
        label = QLabel(text, parent)
        label.setStyleSheet(
            "color: #5C5C5C; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; padding-top: 2px; background: transparent;"
        )
        return label

    def _build_group_frame(self, specs: list, parent: QWidget) -> QFrame:
        frame = QFrame(parent)
        frame.setObjectName("DepListFrame")
        frame.setStyleSheet(
            "QFrame#DepListFrame {"
            "  background: #070707; border: 1px solid #1A1A1A; border-radius: 10px;"
            "}"
        )
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(0)

        total = len(specs)
        for idx, spec in enumerate(specs):
            row = DepRowWidget(spec, show_divider=(idx < total - 1), parent=frame)
            row.install_requested.connect(self._install_single)
            self._rows[spec.key] = row
            layout.addWidget(row)
        return frame

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        max_avail = max(360, self.width() - 64)
        self._panel.setFixedWidth(min(max_avail, max(480, min(760, int(self.width() * 0.78)))))

    def start_check(self) -> None:
        if self._is_busy():
            return

        self._results.clear()
        self._title.setText("Verificando dependências...")
        self._subtitle.setText("Analisando ferramentas do sistema e do ambiente local do Hoard.")
        self._set_progress(0, animate=False)
        self._set_busy(True)

        for spec in DEPENDENCY_SPECS:
            self._rows[spec.key].apply_result(
                DepResult(spec.key, spec.label, DepStatus.PENDING, spec.required, detail="aguardando")
            )

        self._check_worker = DepCheckWorker(self)
        self._check_worker.item_updated.connect(self._on_item_updated)
        self._check_worker.progress_changed.connect(self._on_check_progress)
        self._check_worker.completed.connect(self._on_check_completed)
        self._check_worker.start()

    def _is_busy(self) -> bool:
        checking = self._check_worker is not None and self._check_worker.isRunning()
        installing = self._install_worker is not None and self._install_worker.isRunning()
        return checking or installing

    def _set_busy(self, busy: bool) -> None:
        self._recheck_btn.setEnabled(not busy)
        self._install_all_btn.setEnabled(not busy)
        if busy:
            self._continue_btn.setEnabled(False)
        for row in self._rows.values():
            row.set_busy(busy)

    def _set_progress(self, value: int, animate: bool = True) -> None:
        clamped = max(0, min(1000, value))
        self._progress_anim.stop()
        if not animate:
            self._progress.setValue(clamped)
            return
        self._progress_anim.setStartValue(self._progress.value())
        self._progress_anim.setEndValue(clamped)
        self._progress_anim.start()

    def _on_item_updated(self, result: DepResult) -> None:
        self._results[result.key] = result
        row = self._rows.get(result.key)
        if row is not None:
            row.apply_result(result)
        if result.status == DepStatus.INSTALLING and result.progress is not None:
            self._set_progress(result.progress * 10)

    def _on_check_progress(self, current: int, total: int) -> None:
        if total > 0:
            self._set_progress(int((current / total) * 1000))

    def _on_check_completed(self, results: list[DepResult]) -> None:
        for res in results:
            self._results[res.key] = res
        self._check_worker = None
        self._set_busy(False)
        self._refresh_summary()

    def _install_single(self, key: str) -> None:
        self._start_install([key])

    def _install_missing(self) -> None:
        missing = [
            spec.key
            for spec in DEPENDENCY_SPECS
            if spec.required and self._results.get(spec.key) and self._results[spec.key].status != DepStatus.OK
        ]
        # Avoid downloading ffmpeg twice if both ffmpeg and ffprobe are missing
        if "ffmpeg" in missing and "ffprobe" in missing:
            missing.remove("ffprobe")
        if missing:
            self._start_install(missing)

    def _start_install(self, keys: list[str]) -> None:
        if self._is_busy():
            return

        self._title.setText("Instalando dependências...")
        self._subtitle.setText("Baixando binários portáveis para o diretório local do Hoard.")
        self._set_progress(0, animate=False)
        self._set_busy(True)

        self._install_worker = DepInstallWorker(keys, self)
        self._install_worker.item_updated.connect(self._on_item_updated)
        self._install_worker.completed.connect(self._on_install_completed)
        self._install_worker.start()

    def _on_install_completed(self, results: list[DepResult]) -> None:
        for res in results:
            self._results[res.key] = res
        self._install_worker = None
        self._set_busy(False)
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        ok_count = sum(1 for r in self._results.values() if r.status == DepStatus.OK)
        total = len(DEPENDENCY_SPECS)
        missing_req = [
            r for r in self._results.values() if r.required and r.status != DepStatus.OK
        ]
        missing_opt = [
            r for r in self._results.values() if not r.required and r.status != DepStatus.OK
        ]

        target = 1000 if not missing_req else int((ok_count / max(1, total)) * 1000)
        self._set_progress(target)

        if not missing_req:
            self._title.setText(tr("setup.all_ready"))
            if missing_opt:
                key = "setup.ready_with_optional" if len(missing_opt) == 1 else "setup.ready_with_optionals"
                self._subtitle.setText(tr(key, missing=len(missing_opt)))
            else:
                self._subtitle.setText(tr("setup.all_ready"))
            self._install_all_btn.hide()
            self._continue_btn.setEnabled(True)
        else:
            count = len(missing_req)
            key = "setup.missing_required" if count == 1 else "setup.missing_required_plural"
            self._title.setText(tr(key, missing=count))
            self._subtitle.setText(tr("setup.subtitle"))
            self._install_all_btn.show()
            self._continue_btn.setEnabled(False)
