"""Settings dialog for application configuration."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QSpinBox,
    QComboBox, QPushButton, QDialogButtonBox, QGroupBox, QRadioButton,
    QButtonGroup, QLabel
)
from config.settings import AppSettings
from core.audio_player import AudioPlayer
from core.tts_engine import TTSEngineType


class SettingsDialog(QDialog):
    """Settings configuration dialog."""

    def __init__(self, settings: AppSettings, parent=None):
        """
        Initialize settings dialog.

        Args:
            settings: Current application settings
            parent: Parent widget
        """
        super().__init__(parent)

        self.settings = settings
        self._init_ui()

    def _init_ui(self) -> None:
        """Initialize UI components."""
        self.setWindowTitle("设置")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)

        # ADB settings group
        adb_group = QGroupBox("ADB 配置")
        adb_layout = QFormLayout(adb_group)

        self.adb_path_edit = QLineEdit(self.settings.adb_path)
        adb_layout.addRow("ADB 路径:", self.adb_path_edit)

        layout.addWidget(adb_group)

        # Display settings group
        display_group = QGroupBox("显示设置")
        display_layout = QFormLayout(display_group)

        self.refresh_spin = QSpinBox()
        self.refresh_spin.setRange(100, 5000)
        self.refresh_spin.setSingleStep(100)
        self.refresh_spin.setValue(self.settings.refresh_interval_ms)
        self.refresh_spin.setSuffix(" ms")
        display_layout.addRow("刷新间隔:", self.refresh_spin)

        layout.addWidget(display_group)

        # TTS engine selection group
        tts_group = QGroupBox("TTS 引擎选择")
        tts_layout = QVBoxLayout(tts_group)

        self.tts_button_group = QButtonGroup(self)

        # pyttsx3 option (default)
        self.pyttsx3_radio = QRadioButton("pyttsx3 (轻量级, 默认)")
        self.tts_button_group.addButton(self.pyttsx3_radio, 0)
        tts_layout.addWidget(self.pyttsx3_radio)

        pyttsx3_info = QLabel("• 轻量级系统TTS\n• 无需下载模型\n• 音质一般")
        pyttsx3_info.setStyleSheet("color: #666; font-size: 11px; margin-left: 20px;")
        tts_layout.addWidget(pyttsx3_info)

        # XTTS option (high quality)
        self.xtts_radio = QRadioButton("Coqui XTTS (高质量, 需下载约2GB)")
        self.tts_button_group.addButton(self.xtts_radio, 1)
        tts_layout.addWidget(self.xtts_radio)

        xtts_info = QLabel("• 神经网络TTS\n• 音质接近真人\n• 首次使用需下载约2GB模型\n• 建议使用GPU")
        xtts_info.setStyleSheet("color: #666; font-size: 11px; margin-left: 20px;")
        tts_layout.addWidget(xtts_info)

        # Set current selection
        if self.settings.tts_engine == TTSEngineType.XTTS:
            self.xtts_radio.setChecked(True)
        else:
            self.pyttsx3_radio.setChecked(True)

        layout.addWidget(tts_group)

        # Audio settings group
        audio_group = QGroupBox("音频设置")
        audio_layout = QFormLayout(audio_group)

        self.device_combo = QComboBox()
        devices = AudioPlayer.list_devices()
        self.device_combo.addItem("默认设备", None)
        for device in devices:
            self.device_combo.addItem(device, device)

        # Set current device
        if self.settings.audio_output_device:
            index = self.device_combo.findData(self.settings.audio_output_device)
            if index >= 0:
                self.device_combo.setCurrentIndex(index)

        audio_layout.addRow("输出设备:", self.device_combo)

        layout.addWidget(audio_group)

        # Dialog buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def get_updated_settings(self) -> AppSettings:
        """
        Get updated settings from dialog.

        Returns:
            Updated AppSettings object
        """
        # Determine selected TTS engine
        if self.xtts_radio.isChecked():
            tts_engine = TTSEngineType.XTTS
        else:
            tts_engine = TTSEngineType.PYTTSX3

        return AppSettings(
            adb_path=self.adb_path_edit.text(),
            refresh_interval_ms=self.refresh_spin.value(),
            tts_engine=tts_engine,
            audio_output_device=self.device_combo.currentData(),
            default_language=self.settings.default_language,
            supported_languages=self.settings.supported_languages,
            screenshot_save_path=self.settings.screenshot_save_path,
            temp_audio_path=self.settings.temp_audio_path,
            database_path=self.settings.database_path,
            window_width=self.settings.window_width,
            window_height=self.settings.window_height,
        )
