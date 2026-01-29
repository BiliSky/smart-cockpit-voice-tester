"""Screen viewer widget with scrollable display and region selection."""

from PyQt6.QtWidgets import QScrollArea, QLabel
from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QPen, QBrush, QColor, QPaintEvent, QMouseEvent


class ScreenViewer(QScrollArea):
    """Scrollable screen viewer with mouse region selection."""

    region_selected = pyqtSignal(QRect)  # Emitted when user completes region selection

    def __init__(self, parent=None):
        """Initialize screen viewer."""
        super().__init__(parent)

        # Image display label
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background-color: #2b2b2b;")
        self.setWidget(self.image_label)

        # Enable scrollbars when image is larger than viewport
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        # Selection state
        self._selecting = False
        self._selection_start = QPoint()
        self._selection_end = QPoint()
        self._selection_rect = QRect()
        self._locked = False  # Lock state (manual lock or during selection)

        # Current pixmap - ALWAYS use original size (no scaling)
        self._current_pixmap: QPixmap = None

        # Enable mouse tracking
        self.image_label.setMouseTracking(True)
        self.setMouseTracking(True)

    def update_image(self, image_data: bytes) -> None:
        """
        Update displayed image from bytes (ALWAYS original size).

        Args:
            image_data: PNG image bytes
        """
        if self._locked:
            return

        # MEMORY OPTIMIZATION: Release old pixmap explicitly
        if self._current_pixmap is not None:
            del self._current_pixmap
            self._current_pixmap = None

        # Load pixmap at ORIGINAL SIZE (no scaling to prevent coordinate misalignment)
        pixmap = QPixmap()
        if pixmap.loadFromData(image_data):
            self._current_pixmap = pixmap
            self.image_label.setPixmap(pixmap)
            self.image_label.resize(pixmap.size())

    def get_current_pixmap(self) -> QPixmap:
        """
        Get current displayed pixmap.

        Returns:
            Current pixmap or None
        """
        return self._current_pixmap

    def clear_image(self) -> None:
        """Clear current image and free memory."""
        if self._current_pixmap is not None:
            del self._current_pixmap
            self._current_pixmap = None

        self.image_label.clear()

    def set_locked(self, locked: bool) -> None:
        """
        Set lock state (manual lock/unlock).

        Args:
            locked: True to lock, False to unlock
        """
        self._locked = locked

    def is_locked(self) -> bool:
        """
        Check if viewer is locked.

        Returns:
            True if locked
        """
        return self._locked

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Handle mouse press event to start region selection."""
        if event.button() == Qt.MouseButton.LeftButton:
            # Get position relative to image label
            pos = self.image_label.mapFrom(self, event.pos())

            # Check if click is within image bounds
            if self._current_pixmap and self.image_label.rect().contains(pos):
                self._selecting = True
                self._locked = True  # Auto-lock during selection
                self._selection_start = pos
                self._selection_end = pos
                self._update_selection_rect()

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Handle mouse move event to update selection rectangle."""
        if self._selecting:
            pos = self.image_label.mapFrom(self, event.pos())
            self._selection_end = pos
            self._update_selection_rect()
            self.image_label.update()  # Trigger repaint

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Handle mouse release event to complete region selection."""
        if event.button() == Qt.MouseButton.LeftButton and self._selecting:
            self._selecting = False
            self._locked = False  # Unlock after selection

            # Emit signal with selected region
            if not self._selection_rect.isNull():
                self.region_selected.emit(self._selection_rect)

            # Clear selection rectangle
            self._selection_rect = QRect()
            self.image_label.update()

        super().mouseReleaseEvent(event)

    def _update_selection_rect(self) -> None:
        """Update selection rectangle based on start and end points."""
        if self._current_pixmap:
            # Constrain points to image bounds
            image_rect = self._current_pixmap.rect()

            start_x = max(0, min(self._selection_start.x(), image_rect.width()))
            start_y = max(0, min(self._selection_start.y(), image_rect.height()))
            end_x = max(0, min(self._selection_end.x(), image_rect.width()))
            end_y = max(0, min(self._selection_end.y(), image_rect.height()))

            # Create rectangle from two points
            self._selection_rect = QRect(
                QPoint(min(start_x, end_x), min(start_y, end_y)),
                QPoint(max(start_x, end_x), max(start_y, end_y))
            )

    def paintEvent(self, event: QPaintEvent) -> None:
        """Custom paint event to draw selection rectangle."""
        super().paintEvent(event)

        # Draw selection rectangle on image label
        if self._selecting and not self._selection_rect.isNull():
            painter = QPainter(self.image_label)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            # Draw rectangle with red dashed border and semi-transparent fill
            pen = QPen(QColor(255, 0, 0), 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)

            brush = QBrush(QColor(255, 0, 0, 50))
            painter.setBrush(brush)

            painter.drawRect(self._selection_rect)
            painter.end()
