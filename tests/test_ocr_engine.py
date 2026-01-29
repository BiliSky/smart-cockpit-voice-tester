"""Unit tests for OCR Engine module.

TDD Tests for core/ocr_engine.py
Tests multi-language recognition, error handling, text extraction,
language mapping, and result parsing.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from core.ocr_engine import OCREngine, TextRegion


class TestTextRegionModel:
    """Tests for TextRegion Pydantic model."""

    def test_text_region_creation(self):
        """Test creating a TextRegion with valid data."""
        region = TextRegion(
            text="Hello World",
            confidence=0.95,
            bbox=(10, 20, 100, 50)
        )

        assert region.text == "Hello World"
        assert region.confidence == 0.95
        assert region.bbox == (10, 20, 100, 50)

    def test_text_region_is_immutable(self):
        """Test that TextRegion is frozen (immutable)."""
        region = TextRegion(
            text="Test",
            confidence=0.9,
            bbox=(0, 0, 100, 100)
        )

        with pytest.raises(Exception):  # ValidationError for frozen model
            region.text = "Modified"

    def test_text_region_with_unicode_text(self):
        """Test TextRegion with Chinese/Japanese/Korean characters."""
        region = TextRegion(
            text="你好世界",
            confidence=0.88,
            bbox=(0, 0, 200, 50)
        )

        assert region.text == "你好世界"

    def test_text_region_with_low_confidence(self):
        """Test TextRegion with low confidence value."""
        region = TextRegion(
            text="Blurry text",
            confidence=0.12,
            bbox=(50, 50, 150, 80)
        )

        assert region.confidence == 0.12


class TestOCREngineInitialization:
    """Tests for OCREngine initialization."""

    def test_init_creates_empty_engines_dict(self):
        """Test that initialization creates empty engines dictionary."""
        engine = OCREngine()

        assert engine._engines == {}
        assert engine._current_language is None

    def test_language_map_contains_required_languages(self):
        """Test that LANGUAGE_MAP contains all required languages."""
        expected_languages = ["Chinese", "English", "Japanese", "Korean", "German", "French"]

        for lang in expected_languages:
            assert lang in OCREngine.LANGUAGE_MAP

    def test_language_map_values_are_valid(self):
        """Test that language codes are valid PaddleOCR codes."""
        expected_codes = {
            "Chinese": "ch",
            "English": "en",
            "Japanese": "japan",
            "Korean": "korean",
        }

        for lang, code in expected_codes.items():
            assert OCREngine.LANGUAGE_MAP[lang] == code


class TestGetOrCreateEngine:
    """Tests for engine creation and caching."""

    @patch('core.ocr_engine.PaddleOCR')
    def test_creates_new_engine_for_unseen_language(self, mock_paddle):
        """Test that new PaddleOCR engine is created for first-time language."""
        mock_paddle.return_value = Mock()
        engine = OCREngine()

        result = engine._get_or_create_engine("Chinese")

        mock_paddle.assert_called_once_with(
            lang="ch",
            use_angle_cls=True,
            use_gpu=False,
            show_log=False
        )
        assert "ch" in engine._engines

    @patch('core.ocr_engine.PaddleOCR')
    def test_reuses_existing_engine_for_same_language(self, mock_paddle):
        """Test that cached engine is returned for repeated calls."""
        mock_paddle.return_value = Mock()
        engine = OCREngine()

        # First call creates engine
        engine._get_or_create_engine("Chinese")
        # Second call should reuse
        engine._get_or_create_engine("Chinese")

        assert mock_paddle.call_count == 1

    @patch('core.ocr_engine.PaddleOCR')
    def test_creates_separate_engines_for_different_languages(self, mock_paddle):
        """Test that different engines are created for different languages."""
        mock_paddle.return_value = Mock()
        engine = OCREngine()

        engine._get_or_create_engine("Chinese")
        engine._get_or_create_engine("English")
        engine._get_or_create_engine("Japanese")

        assert mock_paddle.call_count == 3
        assert len(engine._engines) == 3

    def test_raises_error_for_unsupported_language(self):
        """Test that ValueError is raised for unsupported language."""
        engine = OCREngine()

        with pytest.raises(ValueError) as exc_info:
            engine._get_or_create_engine("Spanish")

        assert "Unsupported language: Spanish" in str(exc_info.value)
        assert "Supported:" in str(exc_info.value)


class TestRecognize:
    """Tests for text recognition functionality."""

    @pytest.fixture
    def engine(self):
        """Create OCREngine instance."""
        return OCREngine()

    def test_raises_error_for_nonexistent_image(self, engine):
        """Test that FileNotFoundError is raised for missing image."""
        with pytest.raises(FileNotFoundError) as exc_info:
            engine.recognize("/nonexistent/path/image.png")

        assert "Image not found" in str(exc_info.value)

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_recognize_returns_text_regions(self, mock_exists, mock_paddle):
        """Test successful OCR returns list of TextRegion objects."""
        mock_exists.return_value = True

        # Mock OCR result format
        mock_ocr_result = [[
            [[[10, 20], [100, 20], [100, 50], [10, 50]], ("Hello", 0.95)],
            [[[10, 60], [100, 60], [100, 90], [10, 90]], ("World", 0.92)],
        ]]

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = mock_ocr_result
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.recognize("/fake/image.png", language="English")

        assert len(result) == 2
        assert result[0].text == "Hello"
        assert result[0].confidence == 0.95
        assert result[1].text == "World"

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_recognize_with_chinese_language(self, mock_exists, mock_paddle):
        """Test OCR with Chinese language."""
        mock_exists.return_value = True

        mock_ocr_result = [[
            [[[0, 0], [200, 0], [200, 50], [0, 50]], ("你好世界", 0.88)],
        ]]

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = mock_ocr_result
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.recognize("/fake/image.png", language="Chinese")

        assert len(result) == 1
        assert result[0].text == "你好世界"
        mock_paddle.assert_called_with(
            lang="ch",
            use_angle_cls=True,
            use_gpu=False,
            show_log=False
        )

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_recognize_returns_empty_for_blank_image(self, mock_exists, mock_paddle):
        """Test OCR returns empty list for blank/empty image."""
        mock_exists.return_value = True

        # Empty result (no text detected)
        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = [None]
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.recognize("/fake/blank.png")

        assert result == []

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_recognize_handles_empty_result_list(self, mock_exists, mock_paddle):
        """Test OCR handles completely empty result."""
        mock_exists.return_value = True

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = []
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.recognize("/fake/blank.png")

        assert result == []

    def test_recognize_raises_error_for_unsupported_language(self, engine):
        """Test that ValueError is raised for unsupported language."""
        with patch('pathlib.Path.exists', return_value=True):
            with pytest.raises(ValueError) as exc_info:
                engine.recognize("/fake/image.png", language="Esperanto")

            assert "Unsupported language" in str(exc_info.value)


class TestParseResults:
    """Tests for parsing PaddleOCR results."""

    @pytest.fixture
    def engine(self):
        """Create OCREngine instance."""
        return OCREngine()

    def test_parse_empty_result_returns_empty_list(self, engine):
        """Test parsing empty result returns empty list."""
        result = engine._parse_results([])
        assert result == []

    def test_parse_none_result_returns_empty_list(self, engine):
        """Test parsing None result returns empty list."""
        result = engine._parse_results(None)
        assert result == []

    def test_parse_result_with_none_first_element(self, engine):
        """Test parsing result where first element is None."""
        result = engine._parse_results([None])
        assert result == []

    def test_parse_single_text_region(self, engine):
        """Test parsing single detected text region."""
        ocr_result = [[
            [[[10, 20], [100, 20], [100, 50], [10, 50]], ("Test text", 0.95)]
        ]]

        result = engine._parse_results(ocr_result)

        assert len(result) == 1
        assert result[0].text == "Test text"
        assert result[0].confidence == 0.95
        assert result[0].bbox == (10, 20, 100, 50)

    def test_parse_multiple_text_regions(self, engine):
        """Test parsing multiple detected text regions."""
        ocr_result = [[
            [[[0, 0], [100, 0], [100, 30], [0, 30]], ("Line 1", 0.9)],
            [[[0, 40], [100, 40], [100, 70], [0, 70]], ("Line 2", 0.85)],
            [[[0, 80], [100, 80], [100, 110], [0, 110]], ("Line 3", 0.92)],
        ]]

        result = engine._parse_results(ocr_result)

        assert len(result) == 3
        assert result[0].text == "Line 1"
        assert result[1].text == "Line 2"
        assert result[2].text == "Line 3"

    def test_parse_handles_rotated_bbox(self, engine):
        """Test parsing handles rotated bounding boxes correctly."""
        # Rotated bbox (parallelogram shape)
        ocr_result = [[
            [[[20, 10], [120, 20], [115, 55], [15, 45]], ("Rotated", 0.88)]
        ]]

        result = engine._parse_results(ocr_result)

        assert len(result) == 1
        # Should compute min/max correctly
        assert result[0].bbox[0] == 15   # min x
        assert result[0].bbox[1] == 10   # min y
        assert result[0].bbox[2] == 120  # max x
        assert result[0].bbox[3] == 55   # max y

    def test_parse_converts_float_coords_to_int(self, engine):
        """Test that float coordinates are converted to integers."""
        ocr_result = [[
            [[[10.5, 20.7], [100.2, 20.3], [100.8, 50.1], [10.1, 50.9]], ("Float coords", 0.9)]
        ]]

        result = engine._parse_results(ocr_result)

        # All bbox values should be integers
        assert all(isinstance(v, int) for v in result[0].bbox)


class TestExtractText:
    """Tests for text extraction functionality."""

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_extract_text_returns_combined_string(self, mock_exists, mock_paddle):
        """Test that extract_text returns all text as single string."""
        mock_exists.return_value = True

        mock_ocr_result = [[
            [[[0, 0], [100, 0], [100, 30], [0, 30]], ("Hello", 0.95)],
            [[[0, 40], [100, 40], [100, 70], [0, 70]], ("World", 0.92)],
        ]]

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = mock_ocr_result
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.extract_text("/fake/image.png")

        assert result == "Hello World"

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_extract_text_returns_empty_for_blank_image(self, mock_exists, mock_paddle):
        """Test extract_text returns empty string for blank image."""
        mock_exists.return_value = True

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = [None]
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.extract_text("/fake/blank.png")

        assert result == ""

    @patch('core.ocr_engine.PaddleOCR')
    @patch('pathlib.Path.exists')
    def test_extract_text_with_specific_language(self, mock_exists, mock_paddle):
        """Test extract_text with specified language."""
        mock_exists.return_value = True

        mock_ocr_result = [[
            [[[0, 0], [200, 0], [200, 50], [0, 50]], ("こんにちは", 0.9)],
        ]]

        mock_engine_instance = Mock()
        mock_engine_instance.ocr.return_value = mock_ocr_result
        mock_paddle.return_value = mock_engine_instance

        engine = OCREngine()
        result = engine.extract_text("/fake/image.png", language="Japanese")

        assert result == "こんにちは"
        mock_paddle.assert_called_with(
            lang="japan",
            use_angle_cls=True,
            use_gpu=False,
            show_log=False
        )

    def test_extract_text_raises_error_for_missing_file(self):
        """Test that FileNotFoundError is raised for missing image."""
        engine = OCREngine()

        with pytest.raises(FileNotFoundError):
            engine.extract_text("/nonexistent/image.png")
