"""Control panel widget for user selections and controls."""

import json
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QGroupBox
)
from PyQt6.QtCore import pyqtSignal


class ControlPanel(QWidget):
    """Right-side control panel for user selections."""

    # Signals
    screen_changed = pyqtSignal(str)     # Screen type changed
    vehicle_changed = pyqtSignal(str)    # Vehicle changed
    language_changed = pyqtSignal(str)   # Language changed
    lock_toggled = pyqtSignal(bool)      # Lock button toggled
    settings_clicked = pyqtSignal()      # Settings button clicked

    def __init__(self, parent=None):
        """Initialize control panel."""
        super().__init__(parent)

        self.vehicles_data = []
        self._init_ui()
        self._load_vehicles()

    def _init_ui(self) -> None:
        """Initialize UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # Screen selection group
        screen_group = QGroupBox("屏幕选择")
        screen_layout = QVBoxLayout(screen_group)

        self.screen_combo = QComboBox()
        self.screen_combo.addItems(["中控屏幕", "副驾屏幕"])
        self.screen_combo.currentTextChanged.connect(self.screen_changed.emit)
        screen_layout.addWidget(self.screen_combo)

        layout.addWidget(screen_group)

        # Vehicle selection group
        vehicle_group = QGroupBox("车型项目")
        vehicle_layout = QVBoxLayout(vehicle_group)

        self.vehicle_combo = QComboBox()
        self.vehicle_combo.currentTextChanged.connect(self.vehicle_changed.emit)
        vehicle_layout.addWidget(self.vehicle_combo)

        layout.addWidget(vehicle_group)

        # Language selection group (top-right as specified)
        language_group = QGroupBox("测试语言")
        language_layout = QVBoxLayout(language_group)

        self.language_combo = QComboBox()
        self.language_combo.addItems(["Chinese", "English", "Japanese", "Korean"])
        self.language_combo.currentTextChanged.connect(self.language_changed.emit)
        language_layout.addWidget(self.language_combo)

        layout.addWidget(language_group)

        # Control buttons group
        buttons_group = QGroupBox("控制操作")
        buttons_layout = QVBoxLayout(buttons_group)

        # Lock/Unlock button
        self.lock_button = QPushButton("锁定投屏")
        self.lock_button.setCheckable(True)
        self.lock_button.setStyleSheet("""
            QPushButton {
                padding: 8px;
                font-size: 14px;
            }
            QPushButton:checked {
                background-color: #d32f2f;
                color: white;
            }
        """)
        self.lock_button.toggled.connect(self._on_lock_toggled)
        buttons_layout.addWidget(self.lock_button)

        # Settings button
        self.settings_button = QPushButton("设置")
        self.settings_button.setStyleSheet("""
            QPushButton {
                padding: 8px;
                font-size: 14px;
            }
        """)
        self.settings_button.clicked.connect(self.settings_clicked.emit)
        buttons_layout.addWidget(self.settings_button)

        layout.addWidget(buttons_group)

        # Add stretch to push everything to top
        layout.addStretch()

    def _load_vehicles(self) -> None:
        """Load vehicles from configuration file."""
        vehicles_path = Path("config/vehicles.json")

        if not vehicles_path.exists():
            # Create default configuration
            default_config = {
                "vehicles": [
                    {
                        "id": "vehicle_a",
                        "name": "车型 A",
                        "screens": {
                            "center": {
                                "adb_serial": "192.168.1.10:5555",
                                "display_id": 0,
                                "description": "中控屏幕"
                            },
                            "passenger": {
                                "adb_serial": "192.168.1.10:5555",
                                "display_id": 1,
                                "description": "副驾屏幕"
                            }
                        }
                    }
                ]
            }

            vehicles_path.parent.mkdir(parents=True, exist_ok=True)
            with open(vehicles_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=2, ensure_ascii=False)

            self.vehicles_data = default_config["vehicles"]
        else:
            with open(vehicles_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.vehicles_data = config.get("vehicles", [])

        # Populate vehicle combo box
        self.vehicle_combo.clear()
        for vehicle in self.vehicles_data:
            self.vehicle_combo.addItem(vehicle["name"], vehicle)

    def _on_lock_toggled(self, checked: bool) -> None:
        """Handle lock button toggle."""
        if checked:
            self.lock_button.setText("解除锁定")
        else:
            self.lock_button.setText("锁定投屏")

        self.lock_toggled.emit(checked)

    def get_selected_screen_type(self) -> str:
        """
        Get selected screen type.

        Returns:
            'center' or 'passenger'
        """
        screen_text = self.screen_combo.currentText()
        return "center" if "中控" in screen_text else "passenger"

    def get_selected_vehicle(self) -> dict:
        """
        Get selected vehicle data.

        Returns:
            Vehicle dictionary
        """
        return self.vehicle_combo.currentData()

    def get_selected_language(self) -> str:
        """
        Get selected language.

        Returns:
            Language name (e.g., "Chinese", "English")
        """
        return self.language_combo.currentText()

    def set_language(self, language: str) -> None:
        """
        Set selected language.

        Args:
            language: Language name
        """
        index = self.language_combo.findText(language)
        if index >= 0:
            self.language_combo.setCurrentIndex(index)
