"""Unit tests for ADB Controller module.

TDD Tests for core/adb_controller.py
Tests ADB availability, device listing, screen capture, network connection,
retry mechanism, and error handling.
"""

import subprocess
from unittest.mock import Mock, patch, MagicMock
import pytest

from core.adb_controller import ADBController, ADBError


class TestADBControllerInitialization:
    """Tests for ADBController initialization and ADB verification."""

    def test_init_with_valid_adb_path_succeeds(self):
        """Test successful initialization when ADB is available."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Android Debug Bridge version 1.0.41")

            controller = ADBController(adb_path="adb")

            assert controller.adb_path == "adb"
            mock_run.assert_called_once()

    def test_init_with_custom_adb_path(self):
        """Test initialization with custom ADB path."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Android Debug Bridge version 1.0.41")

            controller = ADBController(adb_path="/usr/local/bin/adb")

            assert controller.adb_path == "/usr/local/bin/adb"

    def test_init_raises_error_when_adb_not_found(self):
        """Test that ADBError is raised when ADB executable is not found."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError()

            with pytest.raises(ADBError) as exc_info:
                ADBController(adb_path="/invalid/path/adb")

            assert "ADB not found at path" in str(exc_info.value)

    def test_init_raises_error_when_adb_verification_fails(self):
        """Test that ADBError is raised when ADB verification fails."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=1, stderr="ADB error")

            with pytest.raises(ADBError) as exc_info:
                ADBController()

            assert "ADB verification failed" in str(exc_info.value)

    def test_init_raises_error_on_timeout(self):
        """Test that ADBError is raised when ADB command times out."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(cmd="adb", timeout=5)

            with pytest.raises(ADBError) as exc_info:
                ADBController()

            assert "timed out" in str(exc_info.value)


class TestListDevices:
    """Tests for listing connected ADB devices."""

    @pytest.fixture
    def controller(self):
        """Create ADBController with mocked verification."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Android Debug Bridge version 1.0.41")
            return ADBController()

    def test_list_devices_returns_empty_when_no_devices(self, controller):
        """Test that empty list is returned when no devices are connected."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="List of devices attached\n"
            )

            devices = controller.list_devices()

            assert devices == []

    def test_list_devices_returns_single_device(self, controller):
        """Test listing a single connected device."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="List of devices attached\nemulator-5554\tdevice\n"
            )

            devices = controller.list_devices()

            assert devices == ["emulator-5554"]

    def test_list_devices_returns_multiple_devices(self, controller):
        """Test listing multiple connected devices."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="List of devices attached\nemulator-5554\tdevice\n192.168.1.100:5555\tdevice\nRF8M12345\tdevice\n"
            )

            devices = controller.list_devices()

            assert len(devices) == 3
            assert "emulator-5554" in devices
            assert "192.168.1.100:5555" in devices
            assert "RF8M12345" in devices

    def test_list_devices_ignores_unauthorized_devices(self, controller):
        """Test that unauthorized devices are still listed (by serial)."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="List of devices attached\nemulator-5554\tunauthorized\n"
            )

            devices = controller.list_devices()

            assert devices == ["emulator-5554"]

    def test_list_devices_raises_error_on_failure(self, controller):
        """Test that ADBError is raised when command fails."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=1, stderr="adb: error")

            with pytest.raises(ADBError) as exc_info:
                controller.list_devices()

            assert "Failed to list devices" in str(exc_info.value)

    def test_list_devices_raises_error_on_timeout(self, controller):
        """Test that ADBError is raised on timeout."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(cmd="adb", timeout=10)

            with pytest.raises(ADBError) as exc_info:
                controller.list_devices()

            assert "timed out" in str(exc_info.value)


class TestCaptureScreen:
    """Tests for screen capture functionality."""

    @pytest.fixture
    def controller(self):
        """Create ADBController with mocked verification."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Android Debug Bridge version 1.0.41")
            return ADBController()

    def test_capture_screen_returns_png_bytes(self, controller):
        """Test successful screen capture returns PNG bytes."""
        fake_png_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100  # Fake PNG header

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout=fake_png_data)

            result = controller.capture_screen(serial="emulator-5554")

            assert result == fake_png_data

    def test_capture_screen_with_display_id(self, controller):
        """Test screen capture with specific display ID."""
        fake_png_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout=fake_png_data)

            result = controller.capture_screen(serial="emulator-5554", display_id=1)

            assert result == fake_png_data
            # Verify the command includes display_id
            call_args = mock_run.call_args[0][0]
            assert "screencap -p -d 1" in " ".join(call_args)

    def test_capture_screen_raises_error_on_empty_data(self, controller):
        """Test that ADBError is raised when capture returns empty data."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout=b'')

            with pytest.raises(ADBError) as exc_info:
                controller.capture_screen(serial="emulator-5554")

            assert "empty data" in str(exc_info.value)

    def test_capture_screen_raises_error_on_failure(self, controller):
        """Test that ADBError is raised when capture command fails."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stdout=b'',
                stderr=b'error: device not found'
            )

            with pytest.raises(ADBError) as exc_info:
                controller.capture_screen(serial="invalid-device")

            assert "Screen capture failed" in str(exc_info.value)

    def test_capture_screen_retries_on_timeout(self, controller):
        """Test that screen capture retries on timeout."""
        fake_png_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100

        with patch('subprocess.run') as mock_run:
            # First two calls timeout, third succeeds
            mock_run.side_effect = [
                subprocess.TimeoutExpired(cmd="adb", timeout=15),
                subprocess.TimeoutExpired(cmd="adb", timeout=15),
                Mock(returncode=0, stdout=fake_png_data)
            ]

            result = controller.capture_screen(serial="emulator-5554", retries=3)

            assert result == fake_png_data
            assert mock_run.call_count == 3

    def test_capture_screen_retries_on_exception(self, controller):
        """Test that screen capture retries on general exceptions."""
        fake_png_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 100

        with patch('subprocess.run') as mock_run:
            # First call fails, second succeeds
            mock_run.side_effect = [
                Exception("Temporary failure"),
                Mock(returncode=0, stdout=fake_png_data)
            ]

            result = controller.capture_screen(serial="emulator-5554", retries=2)

            assert result == fake_png_data
            assert mock_run.call_count == 2

    def test_capture_screen_fails_after_all_retries(self, controller):
        """Test that ADBError is raised after all retries exhausted."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(cmd="adb", timeout=15)

            with pytest.raises(ADBError) as exc_info:
                controller.capture_screen(serial="emulator-5554", retries=3)

            assert "timed out after 3 attempts" in str(exc_info.value)
            assert mock_run.call_count == 3

    def test_capture_screen_with_single_retry(self, controller):
        """Test screen capture with only one retry attempt."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stdout=b'',
                stderr=b'error'
            )

            with pytest.raises(ADBError):
                controller.capture_screen(serial="emulator-5554", retries=1)

            assert mock_run.call_count == 1


class TestNetworkConnection:
    """Tests for network connection and disconnection."""

    @pytest.fixture
    def controller(self):
        """Create ADBController with mocked verification."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="Android Debug Bridge version 1.0.41")
            return ADBController()

    def test_connect_returns_true_on_success(self, controller):
        """Test successful network connection."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="connected to 192.168.1.100:5555"
            )

            result = controller.connect(host="192.168.1.100")

            assert result is True

    def test_connect_with_custom_port(self, controller):
        """Test connection with custom port."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="connected to 192.168.1.100:5556"
            )

            result = controller.connect(host="192.168.1.100", port=5556)

            assert result is True
            call_args = mock_run.call_args[0][0]
            assert "192.168.1.100:5556" in call_args

    def test_connect_raises_error_on_failure(self, controller):
        """Test that ADBError is raised on connection failure."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="unable to connect to 192.168.1.100:5555"
            )

            with pytest.raises(ADBError) as exc_info:
                controller.connect(host="192.168.1.100")

            assert "Connection failed" in str(exc_info.value)

    def test_connect_raises_error_on_nonzero_return(self, controller):
        """Test that ADBError is raised on non-zero return code."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stderr="Connection refused"
            )

            with pytest.raises(ADBError) as exc_info:
                controller.connect(host="192.168.1.100")

            assert "Connection failed" in str(exc_info.value)

    def test_connect_raises_error_on_timeout(self, controller):
        """Test that ADBError is raised on connection timeout."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired(cmd="adb", timeout=30)

            with pytest.raises(ADBError) as exc_info:
                controller.connect(host="192.168.1.100")

            assert "timed out" in str(exc_info.value)

    def test_disconnect_returns_true_on_success(self, controller):
        """Test successful disconnection."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)

            result = controller.disconnect(serial="192.168.1.100:5555")

            assert result is True

    def test_disconnect_returns_false_on_failure(self, controller):
        """Test disconnection returns False on failure."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=1)

            result = controller.disconnect(serial="192.168.1.100:5555")

            assert result is False

    def test_disconnect_returns_false_on_exception(self, controller):
        """Test disconnection returns False on exception."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = Exception("Network error")

            result = controller.disconnect(serial="192.168.1.100:5555")

            assert result is False


class TestADBError:
    """Tests for ADBError exception class."""

    def test_adb_error_is_exception(self):
        """Test that ADBError is an Exception subclass."""
        assert issubclass(ADBError, Exception)

    def test_adb_error_with_message(self):
        """Test ADBError with custom message."""
        error = ADBError("Custom error message")
        assert str(error) == "Custom error message"

    def test_adb_error_can_be_raised_and_caught(self):
        """Test that ADBError can be raised and caught."""
        with pytest.raises(ADBError):
            raise ADBError("Test error")
