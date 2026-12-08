"""Tests for SocatTUI configuration and device target resolution."""

import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from socattui import __version__
from socattui.cli import cli
from socattui.config import Bridge, Config
from socattui.detector import USBDevice
from socattui.socat import start_bridge, _build_socat_cmd, is_socat_available


class TestBridgeTargetType(unittest.TestCase):
    def test_bridge_defaults(self):
        b = Bridge(name="Test", device="/dev/ttyUSB0", port=7777)
        self.assertEqual(b.target_type, "hwid")

    def test_bridge_to_from_dict(self):
        d = {
            "name": "ExtensionPort",
            "device": "/dev/ttyUSB1",
            "port": 7778,
            "baudrate": 115200,
            "hwid": "USB VID:PID=0403:6011",
            "target_type": "device",
        }
        b = Bridge.from_dict(d)
        self.assertEqual(b.target_type, "device")
        self.assertEqual(b.to_dict()["target_type"], "device")

    def test_from_dict_backward_compatibility(self):
        d = {
            "name": "Legacy",
            "device": "/dev/ttyUSB0",
            "port": 7777,
        }
        b = Bridge.from_dict(d)
        self.assertEqual(b.target_type, "hwid")

    @patch("socattui.socat.detect_devices")
    @patch("subprocess.Popen")
    def test_start_bridge_hwid_target(self, mock_popen, mock_detect):
        mock_detect.return_value = [
            USBDevice(path="/dev/ttyUSB5", hwid="MATCH_HWID"),
        ]
        b = Bridge(
            name="HWIDTarget",
            device="/dev/ttyUSB0",
            port=7777,
            hwid="MATCH_HWID",
            target_type="hwid",
        )
        success = start_bridge(b, detached=True)
        self.assertTrue(success)
        # Should resolve device to /dev/ttyUSB5
        self.assertEqual(b.device, "/dev/ttyUSB5")

    @patch("socattui.socat.detect_devices")
    @patch("subprocess.Popen")
    def test_start_bridge_device_target(self, mock_popen, mock_detect):
        # Even if detect_devices has a matching HWID on another port
        mock_detect.return_value = [
            USBDevice(path="/dev/ttyUSB5", hwid="SAME_HWID"),
        ]
        b = Bridge(
            name="DeviceTarget",
            device="/dev/ttyUSB1",
            port=7778,
            hwid="SAME_HWID",
            target_type="device",
        )
        success = start_bridge(b, detached=True)
        self.assertTrue(success)
        # Should NOT change device to /dev/ttyUSB5 because target_type is "device"
        self.assertEqual(b.device, "/dev/ttyUSB1")
        mock_detect.assert_not_called()


class TestVersionAndSocatAvailability(unittest.TestCase):
    def test_version_matches_pyproject(self):
        pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
        with pyproject_path.open("rb") as f:
            expected_version = tomllib.load(f)["project"]["version"]
        self.assertEqual(__version__, expected_version)

        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn(f"socattui, version {expected_version}", result.output)

    @patch("socattui.socat.shutil.which", return_value="/opt/homebrew/bin/socat")
    def test_is_socat_available_true(self, _mock_which):
        self.assertTrue(is_socat_available())

    @patch("socattui.socat.shutil.which", return_value=None)
    def test_is_socat_available_false(self, _mock_which):
        self.assertFalse(is_socat_available())

    @patch("socattui.socat.is_running", return_value=False)
    @patch("subprocess.Popen", side_effect=FileNotFoundError("socat"))
    def test_start_bridge_missing_socat_returns_false(self, _mock_popen, _mock_running):
        b = Bridge(
            name="MissingSocat",
            device="/dev/ttyUSB0",
            port=7779,
            target_type="device",
        )
        self.assertFalse(start_bridge(b, detached=True))


if __name__ == "__main__":
    unittest.main()
