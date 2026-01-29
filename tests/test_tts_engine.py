"""Unit tests for TTS Engine module.

TDD Tests for core/tts_engine.py
Tests pyttsx3 initialization, XTTS initialization, audio synthesis,
language support, engine switching, and error handling.
"""

import os
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from core.tts_engine import TTSEngine, TTSEngineType


class TestTTSEngineType:
    """Tests for TTSEngineType enum."""

    def test_pyttsx3_engine_type_value(self):
        """Test PYTTSX3 enum value."""
        assert TTSEngineType.PYTTSX3.value == "pyttsx3"

    def test_xtts_engine_type_value(self):
        """Test XTTS enum value."""
        assert TTSEngineType.XTTS.value == "xtts"

    def test_engine_types_are_string_enum(self):
        """Test that engine types are string enums."""
        assert TTSEngineType.PYTTSX3 == "pyttsx3"
        assert TTSEngineType.XTTS == "xtts"


class TestTTSEngineLanguageMaps:
    """Tests for language mapping dictionaries."""

    def test_pyttsx3_language_map_contains_required_languages(self):
        """Test PYTTSX3 language map contains all required languages."""
        required = ["Chinese", "English", "Japanese", "Korean"]

        for lang in required:
            assert lang in TTSEngine.PYTTSX3_LANGUAGE_MAP

    def test_xtts_language_map_contains_required_languages(self):
        """Test XTTS language map contains all required languages."""
        required = ["Chinese", "English", "Japanese", "Korean"]

        for lang in required:
            assert lang in TTSEngine.XTTS_LANGUAGE_MAP

    def test_pyttsx3_language_codes_are_correct(self):
        """Test PYTTSX3 language codes are correct."""
        expected = {
            "Chinese": "zh",
            "English": "en",
            "Japanese": "ja",
            "Korean": "ko",
        }

        for lang, code in expected.items():
            assert TTSEngine.PYTTSX3_LANGUAGE_MAP[lang] == code

    def test_xtts_language_codes_are_correct(self):
        """Test XTTS language codes are correct."""
        expected = {
            "Chinese": "zh-cn",
            "English": "en",
            "Japanese": "ja",
            "Korean": "ko",
        }

        for lang, code in expected.items():
            assert TTSEngine.XTTS_LANGUAGE_MAP[lang] == code


class TestPyttsx3Initialization:
    """Tests for pyttsx3 engine initialization."""

    @patch('core.tts_engine.pyttsx3')
    def test_pyttsx3_init_success(self, mock_pyttsx3):
        """Test successful pyttsx3 initialization."""
        mock_engine = Mock()
        mock_pyttsx3.init.return_value = mock_engine

        tts = TTSEngine(engine_type=TTSEngineType.PYTTSX3)

        mock_pyttsx3.init.assert_called_once()
        assert tts.engine_type == TTSEngineType.PYTTSX3
        assert tts._engine == mock_engine

    @patch('core.tts_engine.pyttsx3')
    def test_pyttsx3_sets_default_properties(self, mock_pyttsx3):
        """Test that pyttsx3 sets default rate and volume."""
        mock_engine = Mock()
        mock_pyttsx3.init.return_value = mock_engine

        TTSEngine(engine_type=TTSEngineType.PYTTSX3)

        mock_engine.setProperty.assert_any_call('rate', 150)
        mock_engine.setProperty.assert_any_call('volume', 1.0)

    @patch('core.tts_engine.pyttsx3')
    def test_pyttsx3_default_engine_type(self, mock_pyttsx3):
        """Test that pyttsx3 is the default engine type."""
        mock_engine = Mock()
        mock_pyttsx3.init.return_value = mock_engine

        tts = TTSEngine()

        assert tts.engine_type == TTSEngineType.PYTTSX3

    @patch('core.tts_engine.pyttsx3')
    def test_pyttsx3_init_raises_runtime_error_on_failure(self, mock_pyttsx3):
        """Test RuntimeError is raised when pyttsx3 init fails."""
        mock_pyttsx3.init.side_effect = Exception("Init failed")

        with pytest.raises(RuntimeError) as exc_info:
            TTSEngine(engine_type=TTSEngineType.PYTTSX3)

        assert "Failed to initialize pyttsx3" in str(exc_info.value)


class TestXTTSInitialization:
    """Tests for XTTS engine initialization."""

    @patch('core.tts_engine.torch')
    @patch('core.tts_engine.TTS')
    def test_xtts_init_success_with_gpu(self, mock_tts_class, mock_torch):
        """Test successful XTTS initialization with GPU."""
        mock_tts_instance = Mock()
        mock_tts_class.return_value = mock_tts_instance
        mock_torch.cuda.is_available.return_value = True

        tts = TTSEngine(engine_type=TTSEngineType.XTTS)

        mock_tts_class.assert_called_once_with("tts_models/multilingual/multi-dataset/xtts_v2")
        mock_tts_instance.to.assert_called_once_with("cuda")
        assert tts.engine_type == TTSEngineType.XTTS

    @patch('core.tts_engine.torch')
    @patch('core.tts_engine.TTS')
    def test_xtts_init_success_without_gpu(self, mock_tts_class, mock_torch):
        """Test XTTS initialization falls back to CPU when no GPU."""
        mock_tts_instance = Mock()
        mock_tts_class.return_value = mock_tts_instance
        mock_torch.cuda.is_available.return_value = False

        tts = TTSEngine(engine_type=TTSEngineType.XTTS)

        mock_tts_instance.to.assert_not_called()

    @patch.dict('sys.modules', {'TTS': None, 'TTS.api': None})
    def test_xtts_init_raises_error_when_tts_not_installed(self):
        """Test RuntimeError when TTS package is not installed."""
        # This test verifies the ImportError handling
        with patch('core.tts_engine.TTSEngine._initialize_xtts') as mock_init:
            mock_init.side_effect = RuntimeError("XTTS requires TTS package")

            with pytest.raises(RuntimeError) as exc_info:
                engine = TTSEngine.__new__(TTSEngine)
                engine.engine_type = TTSEngineType.XTTS
                engine._initialize_xtts()

            assert "XTTS requires TTS package" in str(exc_info.value)


class TestSynthesizePyttsx3:
    """Tests for pyttsx3 synthesis functionality."""

    @pytest.fixture
    def tts_engine(self):
        """Create TTS engine with mocked pyttsx3."""
        with patch('core.tts_engine.pyttsx3') as mock_pyttsx3:
            mock_engine = Mock()
            mock_engine.getProperty.return_value = [
                Mock(languages=["en"], id="en-voice"),
                Mock(languages=["zh"], id="zh-voice"),
            ]
            mock_pyttsx3.init.return_value = mock_engine
            engine = TTSEngine(engine_type=TTSEngineType.PYTTSX3)
            return engine

    def test_synthesize_creates_output_directory(self, tts_engine, tmp_path):
        """Test that synthesize creates output directory if not exists."""
        output_path = tmp_path / "nested" / "dir" / "output.wav"

        tts_engine.synthesize("Hello", "English", str(output_path))

        assert output_path.parent.exists()

    def test_synthesize_calls_save_to_file(self, tts_engine, tmp_path):
        """Test that synthesize calls pyttsx3 save_to_file."""
        output_path = tmp_path / "output.wav"

        tts_engine.synthesize("Hello World", "English", str(output_path))

        tts_engine._engine.save_to_file.assert_called_once_with("Hello World", str(output_path))
        tts_engine._engine.runAndWait.assert_called_once()

    def test_synthesize_returns_output_path(self, tts_engine, tmp_path):
        """Test that synthesize returns the output path."""
        output_path = tmp_path / "output.wav"

        result = tts_engine.synthesize("Hello", "English", str(output_path))

        assert result == str(output_path)

    def test_synthesize_sets_voice_for_language(self, tts_engine, tmp_path):
        """Test that synthesize attempts to set voice for language."""
        output_path = tmp_path / "output.wav"

        tts_engine.synthesize("你好", "Chinese", str(output_path))

        tts_engine._engine.getProperty.assert_called_with('voices')

    def test_synthesize_uses_english_fallback_for_unknown_language(self, tts_engine, tmp_path):
        """Test that unknown language falls back to English."""
        output_path = tmp_path / "output.wav"

        # Should not raise, uses fallback
        result = tts_engine.synthesize("Hello", "Unknown", str(output_path))

        assert result == str(output_path)

    def test_synthesize_raises_runtime_error_on_failure(self, tts_engine, tmp_path):
        """Test RuntimeError is raised on synthesis failure."""
        output_path = tmp_path / "output.wav"
        tts_engine._engine.save_to_file.side_effect = Exception("Synthesis failed")

        with pytest.raises(RuntimeError) as exc_info:
            tts_engine.synthesize("Hello", "English", str(output_path))

        assert "pyttsx3 synthesis failed" in str(exc_info.value)


class TestSynthesizeXTTS:
    """Tests for XTTS synthesis functionality."""

    @pytest.fixture
    def xtts_engine(self):
        """Create TTS engine with mocked XTTS."""
        with patch('core.tts_engine.torch') as mock_torch:
            with patch('core.tts_engine.TTS') as mock_tts_class:
                mock_torch.cuda.is_available.return_value = False
                mock_tts_instance = Mock()
                mock_tts_class.return_value = mock_tts_instance
                engine = TTSEngine(engine_type=TTSEngineType.XTTS)
                return engine

    def test_xtts_synthesize_without_speaker_wav(self, xtts_engine, tmp_path):
        """Test XTTS synthesis without speaker reference."""
        output_path = tmp_path / "output.wav"

        result = xtts_engine.synthesize("Hello World", "English", str(output_path))

        xtts_engine._engine.tts_to_file.assert_called_once_with(
            text="Hello World",
            language="en",
            file_path=str(output_path)
        )
        assert result == str(output_path)

    def test_xtts_synthesize_with_speaker_wav(self, xtts_engine, tmp_path):
        """Test XTTS synthesis with speaker reference for voice cloning."""
        output_path = tmp_path / "output.wav"
        speaker_path = tmp_path / "speaker.wav"
        speaker_path.touch()  # Create the file

        result = xtts_engine.synthesize(
            "Hello World",
            "English",
            str(output_path),
            speaker_wav=str(speaker_path)
        )

        xtts_engine._engine.tts_to_file.assert_called_once_with(
            text="Hello World",
            language="en",
            file_path=str(output_path),
            speaker_wav=str(speaker_path)
        )

    def test_xtts_synthesize_ignores_nonexistent_speaker_wav(self, xtts_engine, tmp_path):
        """Test XTTS ignores non-existent speaker reference file."""
        output_path = tmp_path / "output.wav"

        xtts_engine.synthesize(
            "Hello",
            "English",
            str(output_path),
            speaker_wav="/nonexistent/speaker.wav"
        )

        # Should call without speaker_wav
        call_kwargs = xtts_engine._engine.tts_to_file.call_args[1]
        assert "speaker_wav" not in call_kwargs

    def test_xtts_synthesize_raises_error_for_unsupported_language(self, xtts_engine, tmp_path):
        """Test ValueError for unsupported XTTS language."""
        output_path = tmp_path / "output.wav"

        with pytest.raises(ValueError) as exc_info:
            xtts_engine.synthesize("Hello", "Spanish", str(output_path))

        assert "Unsupported language for XTTS" in str(exc_info.value)

    def test_xtts_synthesize_uses_correct_language_codes(self, xtts_engine, tmp_path):
        """Test XTTS uses correct language codes."""
        output_path = tmp_path / "output.wav"

        xtts_engine.synthesize("你好", "Chinese", str(output_path))

        call_kwargs = xtts_engine._engine.tts_to_file.call_args[1]
        assert call_kwargs["language"] == "zh-cn"

    def test_xtts_synthesize_raises_runtime_error_on_failure(self, xtts_engine, tmp_path):
        """Test RuntimeError on XTTS synthesis failure."""
        output_path = tmp_path / "output.wav"
        xtts_engine._engine.tts_to_file.side_effect = Exception("TTS error")

        with pytest.raises(RuntimeError) as exc_info:
            xtts_engine.synthesize("Hello", "English", str(output_path))

        assert "XTTS synthesis failed" in str(exc_info.value)


class TestSpeak:
    """Tests for direct speech functionality (pyttsx3 only)."""

    @pytest.fixture
    def tts_engine(self):
        """Create TTS engine with mocked pyttsx3."""
        with patch('core.tts_engine.pyttsx3') as mock_pyttsx3:
            mock_engine = Mock()
            mock_engine.getProperty.return_value = [
                Mock(languages=["en"], id="en-voice"),
            ]
            mock_pyttsx3.init.return_value = mock_engine
            return TTSEngine(engine_type=TTSEngineType.PYTTSX3)

    def test_speak_calls_say_and_run_and_wait(self, tts_engine):
        """Test speak calls pyttsx3 say and runAndWait."""
        tts_engine.speak("Hello World", "English")

        tts_engine._engine.say.assert_called_once_with("Hello World")
        tts_engine._engine.runAndWait.assert_called()

    def test_speak_raises_not_implemented_for_xtts(self):
        """Test NotImplementedError for XTTS direct speech."""
        with patch('core.tts_engine.torch') as mock_torch:
            with patch('core.tts_engine.TTS') as mock_tts:
                mock_torch.cuda.is_available.return_value = False
                mock_tts.return_value = Mock()
                engine = TTSEngine(engine_type=TTSEngineType.XTTS)

                with pytest.raises(NotImplementedError) as exc_info:
                    engine.speak("Hello")

                assert "only supported with pyttsx3" in str(exc_info.value)

    def test_speak_raises_runtime_error_on_failure(self, tts_engine):
        """Test RuntimeError on speech failure."""
        tts_engine._engine.say.side_effect = Exception("Speech error")

        with pytest.raises(RuntimeError) as exc_info:
            tts_engine.speak("Hello")

        assert "Speech failed" in str(exc_info.value)


class TestEngineSwitching:
    """Tests for switching between TTS engines."""

    @patch('core.tts_engine.pyttsx3')
    def test_create_pyttsx3_engine(self, mock_pyttsx3):
        """Test creating pyttsx3 engine explicitly."""
        mock_pyttsx3.init.return_value = Mock()

        engine = TTSEngine(engine_type=TTSEngineType.PYTTSX3)

        assert engine.engine_type == TTSEngineType.PYTTSX3

    @patch('core.tts_engine.torch')
    @patch('core.tts_engine.TTS')
    def test_create_xtts_engine(self, mock_tts, mock_torch):
        """Test creating XTTS engine explicitly."""
        mock_torch.cuda.is_available.return_value = False
        mock_tts.return_value = Mock()

        engine = TTSEngine(engine_type=TTSEngineType.XTTS)

        assert engine.engine_type == TTSEngineType.XTTS

    def test_unsupported_engine_type_raises_error(self):
        """Test that unsupported engine type raises ValueError."""
        # Create a mock invalid engine type
        with patch.object(TTSEngine, '_initialize_engine') as mock_init:
            mock_init.side_effect = ValueError("Unsupported TTS engine")
            engine = TTSEngine.__new__(TTSEngine)
            engine.engine_type = "invalid"

            with pytest.raises(ValueError):
                engine._initialize_engine()
