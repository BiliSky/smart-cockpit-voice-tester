"""Unit tests for Audio Player module.

TDD Tests for core/audio_player.py
Tests audio playback, device listing, device switching, stop functionality,
and error handling.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from core.audio_player import AudioPlayer


class TestAudioPlayerInitialization:
    """Tests for AudioPlayer initialization."""

    @patch('core.audio_player.pygame.mixer')
    def test_init_with_default_device(self, mock_mixer):
        """Test initialization with default audio device."""
        player = AudioPlayer()

        assert player.device_name is None
        assert player.current_sound is None
        mock_mixer.init.assert_called_once_with(
            frequency=22050,
            size=-16,
            channels=2,
            buffer=512
        )

    @patch('core.audio_player.pygame.mixer')
    def test_init_with_specific_device(self, mock_mixer):
        """Test initialization with specific audio device."""
        player = AudioPlayer(device_name="Speaker (USB Audio)")

        assert player.device_name == "Speaker (USB Audio)"
        mock_mixer.init.assert_called_once()

    @patch('core.audio_player.pygame.mixer')
    def test_init_raises_runtime_error_on_failure(self, mock_mixer):
        """Test RuntimeError on mixer initialization failure."""
        mock_mixer.init.side_effect = Exception("Audio init failed")

        with pytest.raises(RuntimeError) as exc_info:
            AudioPlayer()

        assert "Failed to initialize audio mixer" in str(exc_info.value)


class TestPlayAudio:
    """Tests for audio playback functionality."""

    @pytest.fixture
    def player(self):
        """Create AudioPlayer with mocked mixer."""
        with patch('core.audio_player.pygame.mixer') as mock_mixer:
            mock_mixer.Sound.return_value = Mock()
            return AudioPlayer()

    def test_play_raises_error_for_nonexistent_file(self, player):
        """Test FileNotFoundError for missing audio file."""
        with pytest.raises(FileNotFoundError) as exc_info:
            player.play("/nonexistent/audio.wav")

        assert "Audio file not found" in str(exc_info.value)

    @patch('core.audio_player.pygame.mixer')
    @patch('pathlib.Path.exists')
    def test_play_with_default_device(self, mock_exists, mock_mixer):
        """Test playback with default device uses pygame mixer."""
        mock_exists.return_value = True
        mock_sound = Mock()
        mock_mixer.Sound.return_value = mock_sound

        player = AudioPlayer()
        player.play("/fake/audio.wav")

        mock_mixer.Sound.assert_called_with("/fake/audio.wav")
        mock_sound.play.assert_called_once()
        assert player.current_sound == mock_sound

    @patch('core.audio_player.sf')
    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    @patch('pathlib.Path.exists')
    def test_play_with_specific_device_uses_sounddevice(
        self, mock_exists, mock_mixer, mock_sd, mock_sf
    ):
        """Test playback with specific device uses sounddevice."""
        mock_exists.return_value = True
        mock_sf.read.return_value = ([0.1, 0.2, 0.3], 44100)
        mock_sd.query_devices.return_value = [
            {"name": "Speaker (USB)", "max_output_channels": 2}
        ]

        player = AudioPlayer(device_name="Speaker (USB)")
        player.play("/fake/audio.wav")

        mock_sf.read.assert_called_with("/fake/audio.wav")
        mock_sd.play.assert_called_once()

    @patch('core.audio_player.pygame.mixer')
    @patch('pathlib.Path.exists')
    def test_play_stops_current_playback_first(self, mock_exists, mock_mixer):
        """Test that play stops any current playback before starting new."""
        mock_exists.return_value = True
        mock_sound = Mock()
        mock_mixer.Sound.return_value = mock_sound

        player = AudioPlayer()
        player.current_sound = Mock()  # Simulate existing playback

        player.play("/fake/audio.wav")

        player.current_sound is not None  # Should be replaced

    @patch('core.audio_player.pygame.mixer')
    @patch('pathlib.Path.exists')
    def test_play_raises_runtime_error_on_failure(self, mock_exists, mock_mixer):
        """Test RuntimeError on playback failure."""
        mock_exists.return_value = True
        mock_mixer.Sound.side_effect = Exception("Playback error")

        player = AudioPlayer()

        with pytest.raises(RuntimeError) as exc_info:
            player.play("/fake/audio.wav")

        assert "Audio playback failed" in str(exc_info.value)


class TestStopPlayback:
    """Tests for stopping audio playback."""

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_stop_stops_pygame_sound(self, mock_mixer, mock_sd):
        """Test stop stops pygame sound if playing."""
        player = AudioPlayer()
        mock_sound = Mock()
        player.current_sound = mock_sound

        player.stop()

        mock_sound.stop.assert_called_once()
        assert player.current_sound is None

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_stop_stops_sounddevice(self, mock_mixer, mock_sd):
        """Test stop also stops sounddevice playback."""
        player = AudioPlayer()

        player.stop()

        mock_sd.stop.assert_called_once()

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_stop_handles_no_current_sound(self, mock_mixer, mock_sd):
        """Test stop handles case when no sound is playing."""
        player = AudioPlayer()
        player.current_sound = None

        # Should not raise
        player.stop()

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_stop_handles_exceptions_silently(self, mock_mixer, mock_sd):
        """Test stop handles exceptions without raising."""
        player = AudioPlayer()
        mock_sound = Mock()
        mock_sound.stop.side_effect = Exception("Stop error")
        player.current_sound = mock_sound

        # Should not raise
        player.stop()


class TestIsPlaying:
    """Tests for playback status checking."""

    @patch('core.audio_player.pygame.mixer')
    def test_is_playing_returns_true_when_playing(self, mock_mixer):
        """Test is_playing returns True when audio is playing."""
        mock_mixer.get_busy.return_value = True

        player = AudioPlayer()
        player.current_sound = Mock()

        assert player.is_playing() is True

    @patch('core.audio_player.pygame.mixer')
    def test_is_playing_returns_false_when_not_playing(self, mock_mixer):
        """Test is_playing returns False when no audio playing."""
        mock_mixer.get_busy.return_value = False

        player = AudioPlayer()
        player.current_sound = Mock()

        assert player.is_playing() is False

    @patch('core.audio_player.pygame.mixer')
    def test_is_playing_returns_false_when_no_sound(self, mock_mixer):
        """Test is_playing returns False when no sound loaded."""
        player = AudioPlayer()
        player.current_sound = None

        assert player.is_playing() is False


class TestListDevices:
    """Tests for listing audio devices."""

    @patch('core.audio_player.sd')
    def test_list_devices_returns_output_devices(self, mock_sd):
        """Test list_devices returns only output devices."""
        mock_sd.query_devices.return_value = [
            {"name": "Microphone", "max_output_channels": 0},
            {"name": "Speaker", "max_output_channels": 2},
            {"name": "Headphones", "max_output_channels": 2},
            {"name": "Line In", "max_output_channels": 0},
        ]

        devices = AudioPlayer.list_devices()

        assert len(devices) == 2
        assert "Speaker" in devices
        assert "Headphones" in devices
        assert "Microphone" not in devices

    @patch('core.audio_player.sd')
    def test_list_devices_returns_empty_on_error(self, mock_sd):
        """Test list_devices returns empty list on error."""
        mock_sd.query_devices.side_effect = Exception("Device error")

        devices = AudioPlayer.list_devices()

        assert devices == []

    @patch('core.audio_player.sd')
    def test_list_devices_handles_no_devices(self, mock_sd):
        """Test list_devices handles no available devices."""
        mock_sd.query_devices.return_value = []

        devices = AudioPlayer.list_devices()

        assert devices == []


class TestGetDeviceIndex:
    """Tests for getting device index by name."""

    @patch('core.audio_player.sd')
    def test_get_device_index_finds_device(self, mock_sd):
        """Test _get_device_index returns correct index."""
        mock_sd.query_devices.return_value = [
            {"name": "Device A"},
            {"name": "Device B"},
            {"name": "Device C"},
        ]

        index = AudioPlayer._get_device_index("Device B")

        assert index == 1

    @patch('core.audio_player.sd')
    def test_get_device_index_returns_none_for_unknown(self, mock_sd):
        """Test _get_device_index returns None for unknown device."""
        mock_sd.query_devices.return_value = [
            {"name": "Device A"},
            {"name": "Device B"},
        ]

        index = AudioPlayer._get_device_index("Unknown Device")

        assert index is None

    @patch('core.audio_player.sd')
    def test_get_device_index_returns_none_on_error(self, mock_sd):
        """Test _get_device_index returns None on error."""
        mock_sd.query_devices.side_effect = Exception("Query error")

        index = AudioPlayer._get_device_index("Any Device")

        assert index is None


class TestSetDevice:
    """Tests for changing audio output device."""

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_set_device_updates_device_name(self, mock_mixer, mock_sd):
        """Test set_device updates the device name."""
        player = AudioPlayer()

        player.set_device("New Speaker")

        assert player.device_name == "New Speaker"

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_set_device_stops_current_playback(self, mock_mixer, mock_sd):
        """Test set_device stops any current playback."""
        player = AudioPlayer()
        mock_sound = Mock()
        player.current_sound = mock_sound

        player.set_device("New Speaker")

        mock_sound.stop.assert_called_once()

    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_set_device_to_none_for_default(self, mock_mixer, mock_sd):
        """Test set_device to None selects default device."""
        player = AudioPlayer(device_name="USB Speaker")

        player.set_device(None)

        assert player.device_name is None


class TestPlayWithSounddevice:
    """Tests for sounddevice-based playback."""

    @patch('core.audio_player.sf')
    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_play_with_sounddevice_reads_audio_file(self, mock_mixer, mock_sd, mock_sf):
        """Test _play_with_sounddevice reads audio file correctly."""
        mock_sf.read.return_value = ([0.1, 0.2], 44100)
        mock_sd.query_devices.return_value = [
            {"name": "USB Speaker", "max_output_channels": 2}
        ]

        player = AudioPlayer(device_name="USB Speaker")
        player._play_with_sounddevice("/fake/audio.wav")

        mock_sf.read.assert_called_with("/fake/audio.wav")

    @patch('core.audio_player.sf')
    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_play_with_sounddevice_uses_correct_device(self, mock_mixer, mock_sd, mock_sf):
        """Test _play_with_sounddevice uses correct device index."""
        mock_sf.read.return_value = ([0.1, 0.2], 44100)
        mock_sd.query_devices.return_value = [
            {"name": "Default", "max_output_channels": 2},
            {"name": "USB Speaker", "max_output_channels": 2}
        ]

        player = AudioPlayer(device_name="USB Speaker")
        player._play_with_sounddevice("/fake/audio.wav")

        call_args = mock_sd.play.call_args
        assert call_args[1]["device"] == 1  # Index of USB Speaker

    @patch('core.audio_player.sf')
    @patch('core.audio_player.sd')
    @patch('core.audio_player.pygame.mixer')
    def test_play_with_sounddevice_uses_correct_samplerate(self, mock_mixer, mock_sd, mock_sf):
        """Test _play_with_sounddevice uses audio file's sample rate."""
        mock_sf.read.return_value = ([0.1, 0.2], 48000)
        mock_sd.query_devices.return_value = []

        player = AudioPlayer(device_name="Any")
        player._play_with_sounddevice("/fake/audio.wav")

        call_args = mock_sd.play.call_args
        assert call_args[0][1] == 48000  # Sample rate
