"""Registry mapping tests without a live Home Assistant instance."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1] / "custom_components/pico_rest"
PACKAGE = "eta_dashboard_test_package"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
spec = importlib.util.spec_from_file_location(
    f"{PACKAGE}.eta_dashboard", ROOT / "eta_dashboard.py"
)
dashboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dashboard)


def entity(key, entity_id, device="eta-a", platform="pico_rest", disabled=None):
    return SimpleNamespace(
        unique_id=f"{device}:{key}",
        entity_id=entity_id,
        domain=entity_id.split(".")[0],
        platform=platform,
        disabled_by=disabled,
    )


class EtaDashboardTests(unittest.TestCase):
    def test_exact_device_and_renamed_ids(self):
        entries = [
            entity("boiler_temperature", "sensor.my_renamed_boiler"),
            entity("fault_active", "binary_sensor.alarm_2"),
            entity("fan_speed", "sensor.other_fan", device="eta-b"),
            entity("error_text", "sensor.disabled_error", disabled="user"),
            entity("outside_temperature", "sensor.other_platform", platform="hsz_eta"),
            entity("fault_active", "sensor.wrong_domain"),
            entity("unknown", "sensor.unknown"),
        ]
        self.assertEqual(
            dashboard.entity_mapping(entries, "eta-a"),
            {
                "boiler_temperature": "sensor.my_renamed_boiler",
                "fault_active": "binary_sensor.alarm_2",
            },
        )

    def test_empty_entry(self):
        self.assertEqual(dashboard.entity_mapping([], "eta-a"), {})
