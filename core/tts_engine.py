"""TTS engine with multiple backend support."""

import os
from pathlib import Path
from enum import Enum
from typing import Optional


class TTSEngineType(str, Enum):
    """TTS engine types."""
    PYTTSX3 = "pyttsx3"  # Default: lightweight, no download needed
    XTTS = "xtts"        # Optional: high quality, requires ~2GB download


class TTSEngine:
    """
    Text-to-Speech engine with multiple backends.

    Supports:
    - pyttsx3: Lightweight, offline, system TTS (default)
    - XTTS: High quality neural TTS (optional, requires GPU for best performance)
    """

    # Language mapping for different TTS engines
    PYTTSX3_LANGUAGE_MAP = {
        "Chinese": "zh",
        "English": "en",
        "Japanese": "ja",
        "Korean": "ko",
    }

    XTTS_LANGUAGE_MAP = {
        "Chinese": "zh-cn",
        "English": "en",
        "Japanese": "ja",
        "Korean": "ko",
    }

    def __init__(self, engine_type: TTSEngineType = TTSEngineType.PYTTSX3):
        """
        Initialize TTS engine.

        Args:
            engine_type: TTS engine to use (default: pyttsx3)
        """
        self.engine_type = engine_type
        self._engine = None
        self._initialize_engine()

    def _initialize_engine(self) -> None:
        """Initialize the selected TTS engine."""
        if self.engine_type == TTSEngineType.PYTTSX3:
            self._initialize_pyttsx3()
        elif self.engine_type == TTSEngineType.XTTS:
            self._initialize_xtts()
        else:
            raise ValueError(f"Unsupported TTS engine: {self.engine_type}")

    def _initialize_pyttsx3(self) -> None:
        """Initialize pyttsx3 TTS engine (default)."""
        try:
            import pyttsx3
            self._engine = pyttsx3.init()

            # Configure default properties
            self._engine.setProperty('rate', 150)    # Speech rate
            self._engine.setProperty('volume', 1.0)  # Volume (0.0 to 1.0)

        except Exception as e:
            raise RuntimeError(f"Failed to initialize pyttsx3: {str(e)}")

    def _initialize_xtts(self) -> None:
        """
        Initialize Coqui XTTS TTS engine (optional, high quality).

        Note: This requires TTS package to be installed:
            pip install TTS

        The model (~2GB) will be downloaded on first use.
        """
        try:
            from TTS.api import TTS

            # Use XTTS v2 multilingual model
            model_name = "tts_models/multilingual/multi-dataset/xtts_v2"
            self._engine = TTS(model_name)

            # Check if GPU is available
            import torch
            if torch.cuda.is_available():
                self._engine.to("cuda")
            else:
                print("Warning: GPU not available, XTTS will run on CPU (slower)")

        except ImportError:
            raise RuntimeError(
                "XTTS requires TTS package. Install with: pip install TTS\n"
                "Note: This will download ~2GB model on first use."
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize XTTS: {str(e)}")

    def synthesize(
        self,
        text: str,
        language: str,
        output_path: str,
        speaker_wav: Optional[str] = None
    ) -> str:
        """
        Generate speech audio file from text.

        Args:
            text: Text to synthesize
            language: Language (e.g., "Chinese", "English")
            output_path: Path to save audio file
            speaker_wav: (XTTS only) Reference speaker audio for voice cloning

        Returns:
            Path to generated audio file

        Raises:
            ValueError: If language is not supported
            RuntimeError: If synthesis fails
        """
        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        if self.engine_type == TTSEngineType.PYTTSX3:
            return self._synthesize_pyttsx3(text, language, output_path)
        elif self.engine_type == TTSEngineType.XTTS:
            return self._synthesize_xtts(text, language, output_path, speaker_wav)
        else:
            raise ValueError(f"Unsupported engine type: {self.engine_type}")

    def _synthesize_pyttsx3(self, text: str, language: str, output_path: str) -> str:
        """
        Synthesize speech using pyttsx3.

        Args:
            text: Text to synthesize
            language: Language
            output_path: Output file path

        Returns:
            Path to generated audio file
        """
        try:
            # Get available voices
            voices = self._engine.getProperty('voices')

            # Try to find a voice matching the language
            lang_code = self.PYTTSX3_LANGUAGE_MAP.get(language, "en")

            # Set voice based on language (if available)
            for voice in voices:
                if lang_code in voice.languages or lang_code in voice.id.lower():
                    self._engine.setProperty('voice', voice.id)
                    break

            # Save to file
            self._engine.save_to_file(text, output_path)
            self._engine.runAndWait()

            return output_path

        except Exception as e:
            raise RuntimeError(f"pyttsx3 synthesis failed: {str(e)}")

    def _synthesize_xtts(
        self,
        text: str,
        language: str,
        output_path: str,
        speaker_wav: Optional[str] = None
    ) -> str:
        """
        Synthesize speech using Coqui XTTS (high quality).

        Args:
            text: Text to synthesize
            language: Language
            output_path: Output file path
            speaker_wav: Reference speaker audio for voice cloning (optional)

        Returns:
            Path to generated audio file
        """
        if language not in self.XTTS_LANGUAGE_MAP:
            raise ValueError(
                f"Unsupported language for XTTS: {language}. "
                f"Supported: {list(self.XTTS_LANGUAGE_MAP.keys())}"
            )

        lang_code = self.XTTS_LANGUAGE_MAP[language]

        try:
            if speaker_wav and os.path.exists(speaker_wav):
                # Use speaker reference for voice cloning
                self._engine.tts_to_file(
                    text=text,
                    language=lang_code,
                    file_path=output_path,
                    speaker_wav=speaker_wav
                )
            else:
                # Use default speaker
                self._engine.tts_to_file(
                    text=text,
                    language=lang_code,
                    file_path=output_path
                )

            return output_path

        except Exception as e:
            raise RuntimeError(f"XTTS synthesis failed: {str(e)}")

    def speak(self, text: str, language: str = "Chinese") -> None:
        """
        Speak text directly (only works with pyttsx3).

        Args:
            text: Text to speak
            language: Language

        Note:
            This method only works with pyttsx3 engine.
            For XTTS, use synthesize() and play the audio file.
        """
        if self.engine_type != TTSEngineType.PYTTSX3:
            raise NotImplementedError("Direct speech only supported with pyttsx3")

        try:
            # Set language-appropriate voice
            voices = self._engine.getProperty('voices')
            lang_code = self.PYTTSX3_LANGUAGE_MAP.get(language, "en")

            for voice in voices:
                if lang_code in voice.languages or lang_code in voice.id.lower():
                    self._engine.setProperty('voice', voice.id)
                    break

            self._engine.say(text)
            self._engine.runAndWait()

        except Exception as e:
            raise RuntimeError(f"Speech failed: {str(e)}")
