"""Main application window."""

import os
import gc
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QMessageBox
)
from PyQt6.QtCore import QTimer, QRect
from PyQt6.QtGui import QPixmap

from config.settings import AppSettings, save_settings
from core import ADBController, OCREngine, TTSEngine, AudioPlayer, TTSEngineType
from database import AudioRepository
from .screen_viewer import ScreenViewer
from .control_panel import ControlPanel
from .status_bar import StatusDisplay
from .dialogs import AudioSelectionDialog, SettingsDialog


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(
        self,
        adb_controller: ADBController,
        ocr_engine: OCREngine,
        tts_engine: TTSEngine,
        audio_player: AudioPlayer,
        audio_repository: AudioRepository,
        settings: AppSettings
    ):
        """
        Initialize main window.

        Args:
            adb_controller: ADB controller instance
            ocr_engine: OCR engine instance
            tts_engine: TTS engine instance
            audio_player: Audio player instance
            audio_repository: Audio repository instance
            settings: Application settings
        """
        super().__init__()

        # Store components
        self.adb = adb_controller
        self.ocr = ocr_engine
        self.tts = tts_engine
        self.audio = audio_player
        self.db = audio_repository
        self.settings = settings

        # Memory management
        self._gc_counter = 0  # Counter for garbage collection
        self._gc_interval = 30  # Run GC every 30 refresh cycles (~30 seconds)

        # Initialize UI
        self._init_ui()

        # Setup refresh timer
        self._setup_refresh_timer()

        # Setup garbage collection timer
        self._setup_gc_timer()

        # Initialize status
        self._update_status_selections()

        # Clean old screenshots on startup
        self._cleanup_old_screenshots()

    def _init_ui(self) -> None:
        """Initialize UI components."""
        self.setWindowTitle("智能座舱语音可见可说测试工具")
        self.resize(self.settings.window_width, self.settings.window_height)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Main layout (horizontal)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left side: Screen viewer with status bar at bottom
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.screen_viewer = ScreenViewer()
        self.screen_viewer.region_selected.connect(self._on_region_selected)
        left_layout.addWidget(self.screen_viewer, stretch=1)

        # Status display at bottom-left
        self.status_display = StatusDisplay()
        left_layout.addWidget(self.status_display)

        main_layout.addWidget(left_widget, stretch=3)

        # Right side: Control panel
        self.control_panel = ControlPanel()
        self.control_panel.screen_changed.connect(self._on_screen_changed)
        self.control_panel.vehicle_changed.connect(self._on_vehicle_changed)
        self.control_panel.language_changed.connect(self._on_language_changed)
        self.control_panel.lock_toggled.connect(self._on_lock_toggled)
        self.control_panel.settings_clicked.connect(self._on_settings_clicked)

        main_layout.addWidget(self.control_panel, stretch=1)

        # Initialize status
        self.status_display.update_status("应用已启动", "success")

    def _setup_refresh_timer(self) -> None:
        """Setup auto-refresh timer."""
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._on_refresh_tick)
        self.refresh_timer.start(self.settings.refresh_interval_ms)

    def _setup_gc_timer(self) -> None:
        """Setup garbage collection timer to prevent memory leak."""
        self.gc_timer = QTimer(self)
        self.gc_timer.timeout.connect(self._on_gc_tick)
        self.gc_timer.start(10000)  # Run every 10 seconds

    def _on_refresh_tick(self) -> None:
        """Handle refresh timer tick."""
        if not self.screen_viewer.is_locked():
            self._capture_and_update()

            # Increment GC counter
            self._gc_counter += 1

    def _on_gc_tick(self) -> None:
        """Handle garbage collection timer tick."""
        # Force garbage collection periodically
        collected = gc.collect()

        # Log GC stats occasionally
        if self._gc_counter % 60 == 0:  # Every ~60 seconds
            self.status_display.add_progress(f"内存回收: 清理了 {collected} 个对象")

    def _capture_and_update(self) -> None:
        """Capture screen and update display with memory optimization."""
        try:
            vehicle = self.control_panel.get_selected_vehicle()
            if not vehicle:
                return

            screen_type = self.control_panel.get_selected_screen_type()
            screen_config = vehicle["screens"].get(screen_type)

            if not screen_config:
                return

            # Capture screen via ADB
            image_data = self.adb.capture_screen(
                serial=screen_config["adb_serial"],
                display_id=screen_config["display_id"]
            )

            # Update display (screen_viewer will handle memory optimization)
            self.screen_viewer.update_image(image_data)

            # MEMORY OPTIMIZATION: Don't keep image_data in memory
            # It's now stored in screen_viewer if needed
            del image_data

        except Exception as e:
            self.status_display.update_status(f"屏幕捕获失败: {str(e)}", "error")

    def _on_region_selected(self, rect: QRect) -> None:
        """
        Handle region selection completion.

        Args:
            rect: Selected rectangle
        """
        self.status_display.add_progress("区域已选择，正在截图...")

        try:
            # Get current pixmap
            pixmap = self.screen_viewer.get_current_pixmap()
            if pixmap is None:
                self.status_display.update_status("无法获取当前图像", "error")
                return

            # Crop to selected region
            cropped = pixmap.copy(rect)

            # Save screenshot
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_dir = Path(self.settings.screenshot_save_path)
            save_dir.mkdir(parents=True, exist_ok=True)

            save_path = save_dir / f"selection_{timestamp}.png"
            cropped.save(str(save_path))

            self.status_display.add_progress(f"截图已保存: {save_path}")

            # Clean old screenshots (keep latest 30)
            self._cleanup_old_screenshots(max_files=30)

            # Perform OCR
            self._perform_ocr(str(save_path))

            # MEMORY OPTIMIZATION: Release pixmap after use
            del pixmap
            del cropped
            gc.collect()

        except Exception as e:
            self.status_display.update_status(f"截图失败: {str(e)}", "error")

    def _perform_ocr(self, image_path: str) -> None:
        """
        Perform OCR on image.

        Args:
            image_path: Path to image file
        """
        self.status_display.update_status("正在进行 OCR 识别...", "info")

        try:
            language = self.control_panel.get_selected_language()

            # Perform OCR
            text = self.ocr.extract_text(image_path, language)

            if not text.strip():
                self.status_display.update_status("未检测到文本", "warning")
                return

            self.status_display.update_status(f"OCR 完成: {text[:50]}...", "success")
            self.status_display.add_progress(f"识别文本: {text}")

            # Show audio selection dialog
            self._show_audio_dialog(text, language)

        except Exception as e:
            self.status_display.update_status(f"OCR 失败: {str(e)}", "error")

    def _show_audio_dialog(self, text: str, language: str) -> None:
        """
        Show audio selection dialog.

        Args:
            text: Recognized text
            language: Selected language
        """
        try:
            # Find matching audio in database
            matching = self.db.find_by_text(text, language)

            dialog = AudioSelectionDialog(text, language, matching, self)
            dialog.tts_selected.connect(self._play_tts)
            dialog.audio_selected.connect(self._play_db_audio)
            dialog.exec()

        except Exception as e:
            self.status_display.update_status(f"显示对话框失败: {str(e)}", "error")

    def _play_tts(self, text: str, language: str) -> None:
        """
        Generate and play TTS audio.

        Args:
            text: Text to synthesize
            language: Language
        """
        self.status_display.update_status("正在生成 TTS 音频...", "info")
        self.status_display.add_progress(f"TTS 文本: {text}")

        try:
            # Generate audio file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            temp_dir = Path(self.settings.temp_audio_path)
            temp_dir.mkdir(parents=True, exist_ok=True)

            output_path = temp_dir / f"tts_{timestamp}.wav"

            self.tts.synthesize(text, language, str(output_path))

            self.status_display.add_progress(f"TTS 音频已生成: {output_path}")

            # Clean old temp audio files (keep latest 20)
            self._cleanup_old_temp_audio(max_files=20)

            # Play audio
            self.audio.play(str(output_path))

            self.status_display.update_status("正在播放 TTS 音频...", "success")

        except Exception as e:
            self.status_display.update_status(f"TTS 失败: {str(e)}", "error")
            QMessageBox.critical(self, "TTS 错误", f"TTS 生成失败:\n{str(e)}")

    def _play_db_audio(self, audio_file) -> None:
        """
        Play database audio.

        Args:
            audio_file: AudioFile object
        """
        self.status_display.add_progress(f"播放音频: {audio_file.description}")

        try:
            if not Path(audio_file.file_path).exists():
                raise FileNotFoundError(f"音频文件不存在: {audio_file.file_path}")

            self.audio.play(audio_file.file_path)

            self.status_display.update_status(f"正在播放: {audio_file.description}", "success")

        except Exception as e:
            self.status_display.update_status(f"播放失败: {str(e)}", "error")
            QMessageBox.critical(self, "播放错误", f"音频播放失败:\n{str(e)}")

    def _on_screen_changed(self, screen: str) -> None:
        """Handle screen selection change."""
        self._update_status_selections()
        self.status_display.add_progress(f"切换屏幕: {screen}")

    def _on_vehicle_changed(self, vehicle: str) -> None:
        """Handle vehicle selection change."""
        self._update_status_selections()
        self.status_display.add_progress(f"切换车型: {vehicle}")

    def _on_language_changed(self, language: str) -> None:
        """Handle language selection change."""
        self._update_status_selections()
        self.status_display.add_progress(f"切换语言: {language}")

    def _on_lock_toggled(self, locked: bool) -> None:
        """Handle lock button toggle."""
        self.screen_viewer.set_locked(locked)

        status = "已锁定" if locked else "已解锁"
        self.status_display.update_status(f"投屏{status}", "info")
        self.status_display.add_progress(f"投屏刷新{status}")

    def _on_settings_clicked(self) -> None:
        """Handle settings button click."""
        dialog = SettingsDialog(self.settings, self)

        if dialog.exec():
            # Apply new settings
            new_settings = dialog.get_updated_settings()

            # Update refresh interval
            if new_settings.refresh_interval_ms != self.settings.refresh_interval_ms:
                self.refresh_timer.setInterval(new_settings.refresh_interval_ms)

            # Update audio device
            if new_settings.audio_output_device != self.settings.audio_output_device:
                self.audio.set_device(new_settings.audio_output_device)

            # Update TTS engine if changed
            if new_settings.tts_engine != self.settings.tts_engine:
                try:
                    self.tts = TTSEngine(TTSEngineType(new_settings.tts_engine))
                    self.status_display.add_progress(f"TTS 引擎已切换: {new_settings.tts_engine}")
                except Exception as e:
                    QMessageBox.warning(self, "TTS 引擎", f"切换 TTS 引擎失败:\n{str(e)}")
                    new_settings.tts_engine = self.settings.tts_engine

            # Save settings
            self.settings = new_settings
            save_settings(self.settings)

            self.status_display.update_status("设置已保存", "success")

    def _update_status_selections(self) -> None:
        """Update status display with current selections."""
        screen = self.control_panel.get_selected_screen_type()
        vehicle = self.control_panel.get_selected_vehicle()
        vehicle_name = vehicle["name"] if vehicle else "未选择"
        language = self.control_panel.get_selected_language()

        screen_text = "中控" if screen == "center" else "副驾"

        self.status_display.update_selections(screen_text, vehicle_name, language)

    def closeEvent(self, event) -> None:
        """Handle window close event."""
        # Stop audio playback
        self.audio.stop()

        # Stop refresh timer
        self.refresh_timer.stop()

        # Stop GC timer
        self.gc_timer.stop()

        # Clear image to free memory
        self.screen_viewer.clear_image()

        # Final garbage collection
        gc.collect()

        event.accept()

    def _cleanup_old_screenshots(self, max_files: int = 30) -> None:
        """
        Clean up old screenshot files (keep latest 30 files).

        Args:
            max_files: Maximum number of screenshot files to keep (default: 30)
        """
        try:
            screenshot_dir = Path(self.settings.screenshot_save_path)
            if not screenshot_dir.exists():
                return

            # Get all screenshot files sorted by modification time (newest first)
            screenshot_files = sorted(
                screenshot_dir.glob("selection_*.png"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )

            # Delete old files beyond max_files
            deleted_count = 0
            for old_file in screenshot_files[max_files:]:
                old_file.unlink()
                deleted_count += 1

            if deleted_count > 0:
                self.status_display.add_progress(f"清理了 {deleted_count} 个旧截图文件")

        except Exception as e:
            print(f"清理截图文件失败: {str(e)}")

    def _cleanup_old_temp_audio(self, max_files: int = 20) -> None:
        """
        Clean up old temporary audio files (keep latest 20 files).

        Args:
            max_files: Maximum number of temp audio files to keep (default: 20)
        """
        try:
            temp_dir = Path(self.settings.temp_audio_path)
            if not temp_dir.exists():
                return

            # Get all temp audio files sorted by modification time (newest first)
            temp_files = sorted(
                temp_dir.glob("tts_*.wav"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )

            # Delete old files beyond max_files
            deleted_count = 0
            for old_file in temp_files[max_files:]:
                old_file.unlink()
                deleted_count += 1

            if deleted_count > 0:
                self.status_display.add_progress(f"清理了 {deleted_count} 个临时音频文件")

        except Exception as e:
            print(f"清理临时音频文件失败: {str(e)}")
