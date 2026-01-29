"""OCR engine wrapper for PaddleOCR."""

from typing import Optional
from pathlib import Path
from pydantic import BaseModel
from paddleocr import PaddleOCR


class TextRegion(BaseModel):
    """Recognized text region."""

    text: str
    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2

    class Config:
        frozen = True


class OCREngine:
    """PaddleOCR wrapper with multi-language support."""

    # Language mapping: UI name -> PaddleOCR language code
    LANGUAGE_MAP = {
        "Chinese": "ch",
        "English": "en",
        "Japanese": "japan",
        "Korean": "korean",
        "German": "german",
        "French": "french",
    }

    def __init__(self):
        """Initialize OCR engine."""
        self._engines: dict[str, PaddleOCR] = {}
        self._current_language: Optional[str] = None

    def _get_or_create_engine(self, language: str) -> PaddleOCR:
        """
        Get or create PaddleOCR engine for specified language.

        Args:
            language: Language name (e.g., "Chinese", "English")

        Returns:
            PaddleOCR instance

        Raises:
            ValueError: If language is not supported
        """
        if language not in self.LANGUAGE_MAP:
            raise ValueError(
                f"Unsupported language: {language}. "
                f"Supported: {list(self.LANGUAGE_MAP.keys())}"
            )

        lang_code = self.LANGUAGE_MAP[language]

        if lang_code not in self._engines:
            # Create new engine for this language
            # use_angle_cls=True enables text orientation detection
            # use_gpu=False ensures CPU compatibility (set to True if GPU available)
            self._engines[lang_code] = PaddleOCR(
                lang=lang_code,
                use_angle_cls=True,
                use_gpu=False,
                show_log=False
            )

        return self._engines[lang_code]

    def recognize(self, image_path: str, language: str = "Chinese") -> list[TextRegion]:
        """
        Recognize text in image.

        Args:
            image_path: Path to image file
            language: Language for OCR (default: "Chinese")

        Returns:
            List of recognized text regions

        Raises:
            FileNotFoundError: If image file doesn't exist
            ValueError: If language is not supported
        """
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        engine = self._get_or_create_engine(language)

        # Perform OCR
        result = engine.ocr(image_path, cls=True)

        # Parse results
        return self._parse_results(result)

    def _parse_results(self, result: list) -> list[TextRegion]:
        """
        Parse PaddleOCR results into TextRegion objects.

        Args:
            result: Raw PaddleOCR result

        Returns:
            List of TextRegion objects
        """
        regions = []

        if not result or result[0] is None:
            return regions

        for line in result[0]:
            # line format: [bbox_points, (text, confidence)]
            bbox_points = line[0]
            text, confidence = line[1]

            # Convert bbox points to x1, y1, x2, y2
            x_coords = [point[0] for point in bbox_points]
            y_coords = [point[1] for point in bbox_points]

            x1 = int(min(x_coords))
            y1 = int(min(y_coords))
            x2 = int(max(x_coords))
            y2 = int(max(y_coords))

            regions.append(TextRegion(
                text=text,
                confidence=confidence,
                bbox=(x1, y1, x2, y2)
            ))

        return regions

    def extract_text(self, image_path: str, language: str = "Chinese") -> str:
        """
        Extract all text from image as a single string.

        Args:
            image_path: Path to image file
            language: Language for OCR

        Returns:
            Combined text string
        """
        regions = self.recognize(image_path, language)
        return " ".join([region.text for region in regions])
