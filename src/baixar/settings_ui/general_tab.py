"""General settings tab: destination folder, quality preference, and Turbo mode."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.settings_ui.widgets import FolderIconButton, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager

QUALITY_PRESETS: tuple[tuple[str, str], ...] = (
    ("best", "Melhor disponível"),
    ("2160p", "4K (2160p)"),
    ("1440p", "2K (1440p)"),
    ("1080p", "Full HD (1080p)"),
    ("720p", "HD (720p)"),
    ("480p", "SD (480p)"),
)


def default_downloads_dir() -> Path:
    """Resolve the user's Downloads directory dynamically across all OSes."""
    loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    return Path(loc) if loc else (Path.home() / "Downloads")


class GeneralSettingsTab(QWidget):
    """General preferences pane inside the Settings modal."""

    download_dir_changed = Signal(Path)
    quality_pref_changed = Signal(str)
    turbo_changed = Signal(bool)
    install_aria2_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._download_dir = default_downloads_dir()
        self._aria2_available = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self._labels: list[QLabel] = []
        self._dividers: list[QFrame] = []

        # 1. Salvar em
        save_block = QVBoxLayout()
        save_block.setSpacing(6)
        save_block.addWidget(self._make_label("Salvar em"))

        path_row = QHBoxLayout()
        path_row.setSpacing(8)

        self._path_edit = QLineEdit(str(self._download_dir), self)
        self._path_edit.setReadOnly(True)
        self._path_edit.setFixedHeight(32)
        self._path_edit.setToolTip(str(self._download_dir))
        self._path_edit.setStyleSheet(
            "QLineEdit {"
            "  background: #0F0F0F; color: #CFCFCF; border: 1px solid #222222;"
            "  border-radius: 7px; padding: 0 10px; font-size: 12px;"
            "}"
        )
        path_row.addWidget(self._path_edit, 1)

        self._folder_btn = FolderIconButton(self)
        self._folder_btn.clicked.connect(self._pick_folder)
        path_row.addWidget(self._folder_btn)

        save_block.addLayout(path_row)
        layout.addLayout(save_block)

        layout.addWidget(self._make_divider())

        # 2. Preferências de qualidade
        qual_block = QVBoxLayout()
        qual_block.setSpacing(6)
        qual_block.addWidget(self._make_label("Preferências de qualidade"))

        self._quality_combo = QComboBox(self)
        self._quality_combo.setFixedHeight(32)
        self._quality_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        for code, text in QUALITY_PRESETS:
            self._quality_combo.addItem(text, code)
        self._quality_combo.setCurrentIndex(3)  # Full HD (1080p)
        self._quality_combo.setStyleSheet(
            "QComboBox {"
            "  background: #0F0F0F; color: #E5E5E5; border: 1px solid #222222;"
            "  border-radius: 7px; padding: 0 10px; font-size: 12px;"
            "}"
            "QComboBox:hover { border-color: #363636; }"
            "QComboBox::drop-down { border: none; width: 24px; }"
            "QComboBox QAbstractItemView {"
            "  background: #111111; color: #E5E5E5; border: 1px solid #262626;"
            "  selection-background-color: #242424; selection-color: #FFFFFF;"
            "  outline: none;"
            "}"
        )
        self._quality_combo.currentIndexChanged.connect(self._on_quality_changed)
        qual_block.addWidget(self._quality_combo)
        layout.addLayout(qual_block)

        layout.addWidget(self._make_divider())

        # 3. Usar modo Turbo quando disponível
        turbo_row = QHBoxLayout()
        turbo_row.setSpacing(12)

        turbo_text = QVBoxLayout()
        turbo_text.setSpacing(2)
        turbo_text.addWidget(self._make_label("Usar modo Turbo quando disponível"))

        self._turbo_desc = QLabel("Acelera downloads com múltiplas conexões via aria2c.", self)
        turbo_text.addWidget(self._turbo_desc)

        turbo_row.addLayout(turbo_text, 1)

        self._turbo_toggle = ToggleSwitch(checked=True, parent=self)
        self._turbo_toggle.toggled.connect(self._on_turbo_toggled)
        turbo_row.addWidget(self._turbo_toggle, 0, Qt.AlignmentFlag.AlignVCenter)

        layout.addLayout(turbo_row)

        # Inline warning shown when Turbo is enabled without aria2c installed
        self._turbo_warn = QFrame(self)
        self._turbo_warn.setObjectName("TurboWarn")
        warn_layout = QHBoxLayout(self._turbo_warn)
        warn_layout.setContentsMargins(10, 7, 10, 7)
        warn_layout.setSpacing(8)

        self._turbo_warn_lbl = QLabel(
            "aria2 não instalado. Instale para usar o Modo Turbo.", self._turbo_warn
        )
        self._turbo_warn_lbl.setWordWrap(True)
        warn_layout.addWidget(self._turbo_warn_lbl, 1)

        self._install_aria_btn = QPushButton("Instalar aria2", self._turbo_warn)
        self._install_aria_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._install_aria_btn.setFixedHeight(24)
        self._install_aria_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._install_aria_btn.clicked.connect(self.install_aria2_requested.emit)
        warn_layout.addWidget(self._install_aria_btn)

        self._turbo_warn.hide()
        layout.addWidget(self._turbo_warn)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def apply_theme(self, pal: ThemePalette) -> None:
        for lbl in self._labels:
            lbl.setStyleSheet(
                f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
            )
        for div in self._dividers:
            div.setStyleSheet(f"background: {pal.divider}; border: none;")
        self._turbo_desc.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        self._turbo_warn.setStyleSheet(
            f"QFrame#TurboWarn {{ background: {pal.surface_alt}; border: 1px solid #F5A623;"
            "  border-radius: 8px; }"
        )
        self._turbo_warn_lbl.setStyleSheet(
            "color: #F5A623; font-size: 11px; background: transparent;"
        )
        self._install_aria_btn.setStyleSheet(
            f"QPushButton {{ background: #F5A623; color: #000000; border: none;"
            "  border-radius: 6px; padding: 0 10px; font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background: #FFB73B; }"
        )
        self._path_edit.setStyleSheet(
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
        )
        self._quality_combo.setStyleSheet(
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 24px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        )

    @property
    def download_dir(self) -> Path:
        return self._download_dir

    @property
    def quality_preference(self) -> str:
        return str(self._quality_combo.currentData())

    @property
    def turbo_enabled(self) -> bool:
        return self._turbo_toggle.isChecked()

    def apply_saved(self, download_dir: str, quality_pref: str, turbo_enabled: bool) -> None:
        if download_dir:
            self._download_dir = Path(download_dir)
            self._path_edit.setText(str(self._download_dir))
            self._path_edit.setToolTip(str(self._download_dir))

        idx = self._quality_combo.findData(quality_pref)
        if idx >= 0:
            self._quality_combo.blockSignals(True)
            self._quality_combo.setCurrentIndex(idx)
            self._quality_combo.blockSignals(False)

        self._turbo_toggle.blockSignals(True)
        self._turbo_toggle.setChecked(turbo_enabled)
        self._turbo_toggle.blockSignals(False)
        self._sync_turbo_warning()

    def set_aria2_available(self, available: bool) -> None:
        self._aria2_available = available
        self._sync_turbo_warning()

    def _on_turbo_toggled(self, checked: bool) -> None:
        self._sync_turbo_warning()
        self.turbo_changed.emit(checked)

    def _sync_turbo_warning(self) -> None:
        self._turbo_warn.setVisible(self._turbo_toggle.isChecked() and not self._aria2_available)

    def _make_label(self, text: str) -> QLabel:
        lbl = QLabel(text, self)
        self._labels.append(lbl)
        return lbl

    def _make_divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def _pick_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Escolher pasta de destino",
            str(self._download_dir),
        )
        if not chosen:
            return
        self._download_dir = Path(chosen)
        self._path_edit.setText(str(self._download_dir))
        self._path_edit.setToolTip(str(self._download_dir))
        self.download_dir_changed.emit(self._download_dir)

    def _on_quality_changed(self, _index: int) -> None:
        self.quality_pref_changed.emit(self.quality_preference)
