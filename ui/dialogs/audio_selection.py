"""Audio selection dialog for TTS vs database audio choice."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QListWidget, QListWidgetItem, QRadioButton, QButtonGroup
)
from PyQt6.QtCore import Qt, pyqtSignal
from database.models import AudioFile


class AudioSelectionDialog(QDialog):
    """Dialog for selecting audio output method (TTS or database audio)."""

    tts_selected = pyqtSignal(str, str)  # (text, language)
    audio_selected = pyqtSignal(AudioFile)  # Selected audio file

    def __init__(self, text: str, language: str, matching_audios: list[AudioFile], parent=None):
        """
        Initialize audio selection dialog.

        Args:
            text: Recognized text
            language: Selected language
            matching_audios: List of matching audio files from database
            parent: Parent widget
        """
        super().__init__(parent)

        self.text = text
        self.language = language
        self.matching_audios = matching_audios

        self._init_ui()

    def _init_ui(self) -> None:
        """Initialize UI components."""
        self.setWindowTitle("选择音频输出方式")
        self.setMinimumSize(600, 500)

        layout = QVBoxLayout(self)

        # Display recognized text
        text_label = QLabel(f"识别文本: {self.text}")
        text_label.setWordWrap(True)
        text_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                background-color: #e3f2fd;
                border-radius: 5px;
            }
        """)
        layout.addWidget(text_label)

        # Option selection
        self.option_group = QButtonGroup(self)

        # Option 1: TTS
        tts_group = QGroupBox("方式 1: 文本转语音 (TTS)")
        tts_layout = QVBoxLayout(tts_group)

        self.tts_radio = QRadioButton("使用 TTS 将文本转换为语音")
        self.option_group.addButton(self.tts_radio, 1)
        tts_layout.addWidget(self.tts_radio)

        tts_info = QLabel("将识别的文本通过TTS引擎转换为语音并播放")
        tts_info.setStyleSheet("color: #666; font-size: 12px;")
        tts_layout.addWidget(tts_info)

        self.tts_button = QPushButton("生成并播放 TTS")
        self.tts_button.setEnabled(False)
        self.tts_button.clicked.connect(self._on_tts_clicked)
        tts_layout.addWidget(self.tts_button)

        layout.addWidget(tts_group)

        # Option 2: Database audio
        db_group = QGroupBox("方式 2: 数据库音频匹配")
        db_layout = QVBoxLayout(db_group)

        self.db_radio = QRadioButton("从数据库选择匹配的音频文件")
        self.option_group.addButton(self.db_radio, 2)
        db_layout.addWidget(self.db_radio)

        if self.matching_audios:
            db_info = QLabel(f"找到 {len(self.matching_audios)} 个匹配的音频文件:")
            db_info.setStyleSheet("color: #666; font-size: 12px;")
            db_layout.addWidget(db_info)

            self.audio_list = QListWidget()
            for audio in self.matching_audios:
                desc = audio.description or audio.text_pattern
                item = QListWidgetItem(f"{desc} ({audio.file_path})")
                item.setData(Qt.ItemDataRole.UserRole, audio)
                self.audio_list.addItem(item)
            db_layout.addWidget(self.audio_list)

            self.play_db_button = QPushButton("播放选中的音频")
            self.play_db_button.setEnabled(False)
            self.play_db_button.clicked.connect(self._on_play_db_clicked)
            db_layout.addWidget(self.play_db_button)
        else:
            no_match_label = QLabel("未找到匹配的音频文件")
            no_match_label.setStyleSheet("color: #d32f2f; font-style: italic;")
            db_layout.addWidget(no_match_label)
            self.db_radio.setEnabled(False)

        layout.addWidget(db_group)

        # Connect radio button signals
        self.tts_radio.toggled.connect(lambda checked: self.tts_button.setEnabled(checked))
        self.db_radio.toggled.connect(lambda checked: self.play_db_button.setEnabled(checked) if self.matching_audios else None)

        # Default to TTS option
        self.tts_radio.setChecked(True)

        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.close)
        button_layout.addWidget(close_button)

        layout.addLayout(button_layout)

    def _on_tts_clicked(self) -> None:
        """Handle TTS button click."""
        self.tts_selected.emit(self.text, self.language)

    def _on_play_db_clicked(self) -> None:
        """Handle play database audio button click."""
        selected_item = self.audio_list.currentItem()
        if selected_item:
            audio_file = selected_item.data(Qt.ItemDataRole.UserRole)
            self.audio_selected.emit(audio_file)
