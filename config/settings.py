"""Application settings management."""

import json
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class AppSettings(BaseModel):
    """Application settings with validation."""

    # ADB settings
    adb_path: str = Field(default="adb", description="Path to ADB executable")

    # Display settings
    refresh_interval_ms: int = Field(default=1000, ge=100, le=5000, description="Screen refresh interval in milliseconds")

    # Language settings
    default_language: str = Field(default="Chinese", description="Default OCR/TTS language")
    supported_languages: list[str] = Field(
        default=["Chinese", "English", "Japanese", "Korean"],
        description="Supported languages for OCR/TTS"
    )

    # Audio settings
    audio_output_device: Optional[str] = Field(default=None, description="Audio output device name (None for default)")

    # TTS settings
    tts_engine: str = Field(
        default="pyttsx3",
        description="TTS engine to use: 'pyttsx3' (default, lightweight) or 'xtts' (high quality, requires GPU)"
    )

    # File paths
    screenshot_save_path: str = Field(default="./screenshots", description="Path to save screenshots")
    temp_audio_path: str = Field(default="./temp", description="Path to save temporary audio files")
    database_path: str = Field(default="./database/audio_files.db", description="SQLite database path")

    # UI settings
    window_width: int = Field(default=1400, ge=800)
    window_height: int = Field(default=900, ge=600)

    class Config:
        validate_assignment = True


def load_settings(config_path: str = "config/settings.json") -> AppSettings:
    """Load settings from JSON file, create default if not exists."""
    path = Path(config_path)

    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return AppSettings(**data)
    else:
        # Create default settings
        settings = AppSettings()
        save_settings(settings, config_path)
        return settings


def save_settings(settings: AppSettings, config_path: str = "config/settings.json") -> None:
    """Save settings to JSON file."""
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(settings.model_dump(), f, indent=2, ensure_ascii=False)
