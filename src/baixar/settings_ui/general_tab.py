"""General settings tab: language, tray behavior, and OS integration."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from baixar.config import AppConfig
from baixar.i18n import i18n, tr
from baixar.installer import install_native_app, is_native_installed, uninstall_native_app
from baixar.settings_ui.general_helpers import apply_general_theme, make_combo, set_combo_value
from baixar.settings_ui.presets import language_presets
from baixar.settings_ui.widgets import ElidedLabel, SelectBox, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


class GeneralSettingsTab(QWidget):
    """Clean General preferences pane (Language, Tray, System integration)."""

    language_changed = Signal(str)
    minimize_to_tray_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._labels: list[QLabel] = []
        self._dividers: list[QFrame] = []
        self._combos: list[SelectBox] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(16)

        # Language selector (PT-BR / EN)
        lang_row = QHBoxLayout()
        lang_row.setSpacing(10)
        self._lang_lbl = self._make_label(tr("gen.language"))
        lang_row.addWidget(self._lang_lbl, 1)
        self._lang_combo = make_combo(language_presets(), self)
        self._lang_combo.setSizeAdjustPolicy(SelectBox.SizeAdjustPolicy.AdjustToContents)
        self._lang_combo.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._lang_combo.setMinimumWidth(185)
        self._lang_combo.currentIndexChanged.connect(self._on_lang_selected)
        self._combos.append(self._lang_combo)
        lang_row.addWidget(self._lang_combo)
        layout.addLayout(lang_row)

        layout.addWidget(self._make_divider())

        # Minimize to tray
        tray_row = QHBoxLayout()
        tray_row.setSpacing(10)
        self._tray_lbl = self._make_label(tr("gen.tray"))
        tray_row.addWidget(self._tray_lbl, 1)
        self._tray_toggle = ToggleSwitch(checked=True, parent=self)
        self._tray_toggle.toggled.connect(self.minimize_to_tray_changed.emit)
        tray_row.addWidget(self._tray_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(tray_row)

        layout.addWidget(self._make_divider())

        # System integration (menu icon + global shortcut)
        sys_row = QHBoxLayout()
        sys_row.setSpacing(8)
        self._sys_lbl = self._make_label(tr("gen.sys_integ"))
        sys_row.addWidget(self._sys_lbl, 1)
        self._reg_btn = QPushButton(tr("gen.sys_reg"), self)
        self._unreg_btn = QPushButton(tr("gen.sys_unreg"), self)
        for btn in (self._reg_btn, self._unreg_btn):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(26)
            btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._reg_btn.clicked.connect(self._on_register_native)
        self._unreg_btn.clicked.connect(self._on_unregister_native)
        sys_row.addWidget(self._reg_btn)
        sys_row.addWidget(self._unreg_btn)
        layout.addLayout(sys_row)

        self._sys_feedback = QLabel("", self)
        self._sys_feedback.setWordWrap(True)
        self._sys_feedback.hide()
        layout.addWidget(self._sys_feedback)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self._sync_native_buttons()
        self.apply_theme(theme_manager.current)

    def apply_saved(self, cfg: AppConfig) -> None:
        set_combo_value(self._lang_combo, cfg.language)
        self._tray_toggle.blockSignals(True)
        self._tray_toggle.setChecked(cfg.minimize_to_tray)
        self._tray_toggle.blockSignals(False)
        self._sync_native_buttons()

    def retranslate_ui(self) -> None:
        self._lang_lbl.setText(tr("gen.language"))
        self._tray_lbl.setText(tr("gen.tray"))
        self._sys_lbl.setText(tr("gen.sys_integ"))
        self._reg_btn.setText(tr("gen.sys_reg"))
        self._unreg_btn.setText(tr("gen.sys_unreg"))

    def apply_theme(self, pal: ThemePalette) -> None:
        apply_general_theme(
            pal, self._labels, [], self._dividers, self._combos,
            (), (self._reg_btn, self._unreg_btn), sys_feedback=self._sys_feedback,
        )

    def _make_label(self, text: str) -> QLabel:
        lbl = ElidedLabel(text, self)
        self._labels.append(lbl)
        return lbl

    def _make_divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def _on_lang_selected(self) -> None:
        lang = str(self._lang_combo.currentData())
        i18n.set_language(lang)
        self.language_changed.emit(lang)

    def _sync_native_buttons(self) -> None:
        installed = is_native_installed()
        self._reg_btn.setEnabled(not installed)
        self._unreg_btn.setEnabled(installed)

    def _on_register_native(self) -> None:
        if is_native_installed():
            self._sync_native_buttons()
            return
        items = install_native_app()
        self._sync_native_buttons()
        self._sys_feedback.setText(tr("gen.sys_reg_ok", count=len(items)) if items else tr("gen.sys_reg_fail"))
        self._sys_feedback.show()

    def _on_unregister_native(self) -> None:
        removed = uninstall_native_app()
        self._sync_native_buttons()
        self._sys_feedback.setText(tr("gen.sys_unreg_ok", count=len(removed)) if removed else tr("gen.sys_unreg_none"))
        self._sys_feedback.show()
