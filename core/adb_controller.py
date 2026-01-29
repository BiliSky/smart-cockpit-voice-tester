"""ADB screen capture controller."""

import subprocess
from typing import Optional
from pathlib import Path


class ADBError(Exception):
    """ADB operation error."""
    pass


class ADBController:
    """Controller for ADB screen capture operations."""

    def __init__(self, adb_path: str = "adb"):
        """
        Initialize ADB controller.

        Args:
            adb_path: Path to ADB executable
        """
        self.adb_path = adb_path
        self._verify_adb()

    def _verify_adb(self) -> None:
        """Verify ADB is available and working."""
        try:
            result = subprocess.run(
                [self.adb_path, "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode != 0:
                raise ADBError(f"ADB verification failed: {result.stderr}")
        except FileNotFoundError:
            raise ADBError(f"ADB not found at path: {self.adb_path}")
        except subprocess.TimeoutExpired:
            raise ADBError("ADB command timed out")

    def list_devices(self) -> list[str]:
        """
        List connected ADB devices.

        Returns:
            List of device serial numbers

        Raises:
            ADBError: If command fails
        """
        try:
            result = subprocess.run(
                [self.adb_path, "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                raise ADBError(f"Failed to list devices: {result.stderr}")

            # Parse output (skip header line)
            lines = result.stdout.strip().split('\n')[1:]
            devices = []
            for line in lines:
                if '\t' in line:
                    serial = line.split('\t')[0]
                    devices.append(serial)

            return devices

        except subprocess.TimeoutExpired:
            raise ADBError("List devices command timed out")
        except Exception as e:
            raise ADBError(f"Failed to list devices: {str(e)}")

    def capture_screen(self, serial: str, display_id: int = 0, retries: int = 3) -> bytes:
        """
        Capture screen and return PNG bytes.

        Args:
            serial: Device serial number
            display_id: Display ID (0 for main, 1 for secondary, etc.)
            retries: Number of retry attempts

        Returns:
            PNG image bytes

        Raises:
            ADBError: If capture fails after all retries
        """
        for attempt in range(retries):
            try:
                cmd = [
                    self.adb_path,
                    "-s", serial,
                    "exec-out",
                    f"screencap -p -d {display_id}"
                ]

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    timeout=15
                )

                if result.returncode != 0:
                    error_msg = result.stderr.decode('utf-8', errors='ignore')
                    raise ADBError(f"Screen capture failed: {error_msg}")

                if len(result.stdout) == 0:
                    raise ADBError("Screen capture returned empty data")

                return result.stdout

            except subprocess.TimeoutExpired:
                if attempt < retries - 1:
                    continue
                raise ADBError(f"Screen capture timed out after {retries} attempts")
            except Exception as e:
                if attempt < retries - 1:
                    continue
                raise ADBError(f"Screen capture failed: {str(e)}")

        raise ADBError(f"Screen capture failed after {retries} attempts")

    def connect(self, host: str, port: int = 5555) -> bool:
        """
        Connect to ADB device over network.

        Args:
            host: Device IP address
            port: ADB port (default 5555)

        Returns:
            True if connected successfully

        Raises:
            ADBError: If connection fails
        """
        try:
            result = subprocess.run(
                [self.adb_path, "connect", f"{host}:{port}"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                raise ADBError(f"Connection failed: {result.stderr}")

            # Check if connection was successful
            if "connected" in result.stdout.lower():
                return True
            else:
                raise ADBError(f"Connection failed: {result.stdout}")

        except subprocess.TimeoutExpired:
            raise ADBError("Connection timed out")
        except Exception as e:
            raise ADBError(f"Connection failed: {str(e)}")

    def disconnect(self, serial: str) -> bool:
        """
        Disconnect from ADB device.

        Args:
            serial: Device serial number

        Returns:
            True if disconnected successfully
        """
        try:
            result = subprocess.run(
                [self.adb_path, "disconnect", serial],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False
