"""Pure decoding regressions; no Home Assistant runtime needed."""
import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "custom_components/pico_rest/eta_data.py"
spec = importlib.util.spec_from_file_location("eta_data", path)
eta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eta)


class EtaDataTests(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(len(eta.SIGNALS), 68)
        self.assertTrue(all(source in eta.SIGNALS for source, _ in eta.DERIVED.values()))

    def test_connection_and_fault(self):
        self.assertIs(
            eta.fault_active({"eta_connected": True, "values": {"fault_signal": 0}}), True
        )
        self.assertIs(
            eta.fault_active({"eta_connected": True, "values": {"fault_signal": 1}}), False
        )
        for data in (
            {"eta_connected": False, "values": {"fault_signal": 1}},
            {"eta_connected": True, "values": {"fault_signal": None}},
            {"eta_connected": True, "values": {"fault_signal": 2}},
            {"eta_connected": True, "values": {"fault_signal": False}},
        ):
            self.assertIsNone(eta.fault_active(data))

    def test_signed_commands(self):
        data = {"eta_connected": True, "values": {"air_slider_output": -1}}
        self.assertEqual(eta.derived_value(data, "air_slider_command"), "ZU")
        data["values"]["air_slider_output"] = 0.0
        self.assertEqual(eta.derived_value(data, "air_slider_command"), "HALT")
        data["values"]["air_slider_output"] = 7
        self.assertIsNone(eta.derived_value(data, "air_slider_command"))

    def test_offline_never_uses_stored_live_values(self):
        data = {"eta_connected": False, "values": {"boiler_temperature": 65.3}}
        self.assertIsNone(eta.live_value(data, "boiler_temperature"))

    def test_status_validation(self):
        self.assertTrue(eta.validate_status({"eta_connected": False, "values": {}}))
        self.assertFalse(eta.validate_status({"eta_connected": "yes", "values": {}}))
        self.assertFalse(eta.validate_status({"eta_connected": True, "values": []}))
