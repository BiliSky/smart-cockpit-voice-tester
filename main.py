#!/usr/bin/env python3
"""
Smart Cockpit Voice Visibility and Speakability Testing Tool

This application helps test voice visibility and speakability features
in smart cockpit displays by:
1. Capturing screen content via ADB
2. Performing OCR on user-selected regions
3. Playing back recognized text via TTS or matched audio files
"""

import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox

from config import AppSettings, load_settings
from core import ADBController, OCREngine, TTSEngine, AudioPlayer, ADBError, TTSEngineType
from database import AudioRepository
from ui import MainWindow


def main():
    """Main application entry point."""
    # Create QApplication
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Cockpit Voice Tester")
    app.setOrganizationName("SmartCockpit")

    try:
        # Load configuration
        settings = load_settings()

        # Ensure directories exist
        Path(settings.screenshot_save_path).mkdir(parents=True, exist_ok=True)
        Path(settings.temp_audio_path).mkdir(parents=True, exist_ok=True)

        # Initialize components
        print("Initializing ADB controller...")
        adb = ADBController(settings.adb_path)

        print("Initializing OCR engine...")
        ocr = OCREngine()

        print(f"Initializing TTS engine ({settings.tts_engine})...")
        tts = TTSEngine(TTSEngineType(settings.tts_engine))

        print("Initializing audio player...")
        audio = AudioPlayer(settings.audio_output_device)

        print("Initializing database...")
        repo = AudioRepository(settings.database_path)

        # Create main window
        window = MainWindow(
            adb_controller=adb,
            ocr_engine=ocr,
            tts_engine=tts,
            audio_player=audio,
            audio_repository=repo,
            settings=settings
        )

        window.show()

        print("Application started successfully!")

        # Run application
        sys.exit(app.exec())

    except ADBError as e:
        QMessageBox.critical(
            None,
            "ADB 错误",
            f"ADB 初始化失败:\n{str(e)}\n\n请确保:\n1. ADB 已安装\n2. ADB 在系统路径中\n3. 设备已连接"
        )
        sys.exit(1)

    except Exception as e:
        QMessageBox.critical(
            None,
            "启动错误",
            f"应用启动失败:\n{str(e)}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
