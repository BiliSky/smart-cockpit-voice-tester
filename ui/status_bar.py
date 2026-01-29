"""Status display widget for bottom-left corner."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit
from PyQt6.QtCore import Qt
from datetime import datetime


class StatusDisplay(QWidget):
    """Status display for bottom-left corner showing user selections and progress."""

    def __init__(self, parent=None):
        """Initialize status display."""
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        """Initialize UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(5)

        # Current selections label
        self.selection_label = QLabel("选择: 未设置")
        self.selection_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #666;
                padding: 3px;
            }
        """)
        layout.addWidget(self.selection_label)

        # Status message label
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                font-weight: bold;
                color: green;
                padding: 5px;
            }
        """)
        layout.addWidget(self.status_label)

        # Progress/log text area
        self.progress_text = QTextEdit()
        self.progress_text.setReadOnly(True)
        self.progress_text.setMaximumHeight(150)
        self.progress_text.setStyleSheet("""
            QTextEdit {
                font-size: 11px;
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                padding: 5px;
            }
        """)
        layout.addWidget(self.progress_text)

    def update_status(self, message: str, level: str = "info") -> None:
        """
        Update status message with color coding.

        Args:
            message: Status message
            level: Message level ('info', 'success', 'error', 'warning')
        """
        colors = {
            "info": "#1976d2",
            "success": "#388e3c",
            "error": "#d32f2f",
            "warning": "#f57c00"
        }

        color = colors.get(level, "#000")
        self.status_label.setText(message)
        self.status_label.setStyleSheet(f"""
            QLabel {{
                font-size: 13px;
                font-weight: bold;
                color: {color};
                padding: 5px;
            }}
        """)

        # Also add to progress log
        self.add_progress(f"[{level.upper()}] {message}")

    def update_selections(self, screen: str, vehicle: str, language: str) -> None:
        """
        Display current user selections.

        Args:
            screen: Screen type
            vehicle: Vehicle name
            language: Language
        """
        self.selection_label.setText(
            f"选择: 屏幕={screen} | 车型={vehicle} | 语言={language}"
        )

    def add_progress(self, message: str) -> None:
        """
        Add progress message to log.

        Args:
            message: Progress message
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.progress_text.append(f"[{timestamp}] {message}")

        # Auto-scroll to bottom
        scrollbar = self.progress_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def clear_progress(self) -> None:
        """Clear progress log."""
        self.progress_text.clear()
