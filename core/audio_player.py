"""Audio playback controller."""

import os
from pathlib import Path
from typing import Optional
import pygame.mixer
import sounddevice as sd


class AudioPlayer:
    """Audio player with device selection support."""

    def __init__(self, device_name: Optional[str] = None):
        """
        Initialize audio player.

        Args:
            device_name: Audio output device name (None for default)
        """
        self.device_name = device_name
        self.current_sound: Optional[pygame.mixer.Sound] = None
        self._initialize_mixer()

    def _initialize_mixer(self) -> None:
        """Initialize pygame mixer with specified device."""
        try:
            # Initialize mixer
            # If device_name is specified, we'll use sounddevice for playback
            # Otherwise, use pygame's default
            if self.device_name is None:
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            else:
                # pygame.mixer doesn't support device selection directly
                # We'll use sounddevice for device-specific playback
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

        except Exception as e:
            raise RuntimeError(f"Failed to initialize audio mixer: {str(e)}")

    def play(self, audio_path: str) -> None:
        """
        Play audio file through specified device.

        Args:
            audio_path: Path to audio file

        Raises:
            FileNotFoundError: If audio file doesn't exist
            RuntimeError: If playback fails
        """
        if not Path(audio_path).exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        try:
            # Stop current playback if any
            self.stop()

            if self.device_name is None:
                # Use pygame mixer for default device
                self.current_sound = pygame.mixer.Sound(audio_path)
                self.current_sound.play()
            else:
                # Use sounddevice for specific device
                self._play_with_sounddevice(audio_path)

        except Exception as e:
            raise RuntimeError(f"Audio playback failed: {str(e)}")

    def _play_with_sounddevice(self, audio_path: str) -> None:
        """
        Play audio using sounddevice (for device selection).

        Args:
            audio_path: Path to audio file
        """
        import soundfile as sf

        # Read audio file
        data, samplerate = sf.read(audio_path)

        # Get device index
        device_idx = self._get_device_index(self.device_name)

        # Play audio
        sd.play(data, samplerate, device=device_idx)

    def stop(self) -> None:
        """Stop current playback."""
        try:
            if self.current_sound:
                self.current_sound.stop()
                self.current_sound = None

            # Also stop sounddevice playback
            sd.stop()

        except Exception:
            pass

    def is_playing(self) -> bool:
        """
        Check if audio is currently playing.

        Returns:
            True if audio is playing
        """
        if self.current_sound:
            return pygame.mixer.get_busy()
        return False

    @staticmethod
    def list_devices() -> list[str]:
        """
        List available audio output devices.

        Returns:
            List of device names
        """
        try:
            devices = sd.query_devices()
            output_devices = []

            for idx, device in enumerate(devices):
                # Only include output devices
                if device['max_output_channels'] > 0:
                    output_devices.append(device['name'])

            return output_devices

        except Exception as e:
            print(f"Failed to list audio devices: {str(e)}")
            return []

    @staticmethod
    def _get_device_index(device_name: str) -> Optional[int]:
        """
        Get device index by name.

        Args:
            device_name: Device name

        Returns:
            Device index or None if not found
        """
        try:
            devices = sd.query_devices()

            for idx, device in enumerate(devices):
                if device['name'] == device_name:
                    return idx

            return None

        except Exception:
            return None

    def set_device(self, device_name: Optional[str]) -> None:
        """
        Change audio output device.

        Args:
            device_name: Device name (None for default)
        """
        self.stop()
        self.device_name = device_name
