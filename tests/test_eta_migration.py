"""Registry migration contract tests (mocked HA interfaces, not an HA runtime)."""

import importlib.util
import sys
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/pico_rest"


def load_migration():
    """Load real migration code without importing the HA integration package."""
    modules = {}
    for name in (
        "homeassistant", "homeassistant.config_entries", "homeassistant.helpers",
        "homeassistant.helpers.device_registry", "homeassistant.helpers.entity_registry",
        "homeassistant.helpers.entity", "_eta_test",
    ):
        modules[name] = ModuleType(name)
    modules["_eta_test"].__path__ = [str(ROOT)]
    modules["homeassistant.config_entries"].ConfigEntryState = SimpleNamespace(
        NOT_LOADED="not_loaded"
    )
    dr = modules["homeassistant.helpers.device_registry"]
    er = modules["homeassistant.helpers.entity_registry"]
    dr.DeviceEntryDisabler = SimpleNamespace(CONFIG_ENTRY="config_entry")
    dr.async_get = lambda hass: hass.devices
    er.async_get = lambda hass: hass.registry
    dr.async_entries_for_config_entry = lambda reg, entry_id: [
        obj for obj in reg.items.values() if obj.config_entry_id == entry_id
    ]
    er.async_entries_for_config_entry = dr.async_entries_for_config_entry
    er.async_entries_for_device = lambda reg, device_id, **kwargs: [
        obj for obj in reg.items.values() if obj.device_id == device_id
    ]
    modules["homeassistant.helpers.entity"].entity_sources = lambda hass: hass.loaded
    with patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location(
            "_eta_test.eta_migration", ROOT / "eta_migration.py"
        )
        migration = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = migration
        spec.loader.exec_module(migration)
    return migration


m = load_migration()


class RegistryItem:
    def __init__(self, domain, key, *, device_id="device-uuid"):
        self.domain = domain
        self.entity_id = f"{domain}.custom_{key}"
        self.id = f"uuid-{key}"
        self.platform = "hsz_eta"
        self.config_entry_id = "old-entry"
        self.config_subentry_id = None
        self.unique_id = f"old-entry_{key}"
        self.device_id = device_id
        self.name = f"Custom {key}"
        self.area_id = "boiler_room"


class Registry:
    def __init__(self, items):
        self.items = {item.entity_id: item for item in items}
        self.calls = []
        self.deleted_entities = {}
        self.restored = []
        self.fail_at = None

    def async_get(self, entity_id):
        return self.items.get(entity_id)

    def async_get_entity_id(self, domain, platform, unique_id):
        return next((
            asset.entity_id for asset in self.items.values()
            if (asset.domain, asset.platform, asset.unique_id) == (domain, platform, unique_id)
        ), None)

    def mark_deleted(self, entity_id):
        item = self.items.pop(entity_id)
        deleted = SimpleNamespace(**vars(item))
        del deleted.device_id
        self.deleted_entities[(item.domain, item.platform, item.unique_id)] = deleted

    def async_get_or_create(self, domain, platform, unique_id, **kwargs):
        item = self.deleted_entities.pop((domain, platform, unique_id))
        item.device_id = kwargs["device_id"]
        self.items[item.entity_id] = item
        self.restored.append(item.entity_id)
        return item

    def async_update_entity(self, entity_id, **kwargs):
        self.items[entity_id].device_id = kwargs["device_id"]

    def async_update_entity_platform(self, entity_id, platform, **kwargs):
        self.calls.append(entity_id)
        if self.fail_at == len(self.calls):
            raise ValueError("simulated registry failure")
        item = self.items[entity_id]
        item.platform = platform
        item.config_entry_id = kwargs["new_config_entry_id"]
        item.unique_id = kwargs["new_unique_id"]
        item.device_id = kwargs["new_device_id"]


class Devices:
    def __init__(self, registry):
        self.registry = registry
        self.items = {"device-uuid": SimpleNamespace(
            id="device-uuid", identifiers={("hsz_eta", "old-entry")},
            config_entry_id="old-entry", config_subentry_id=None,
            has_composite_identifiers=False, disabled_by="config_entry",
            area_id="boiler_room", name_by_user="My boiler",
        )}
        self.calls = []

    def async_get(self, device_id):
        return self.items.get(device_id)

    def async_update_device(self, device_id, **kwargs):
        self.calls.append(device_id)
        old = self.items[device_id]
        # HA 2026.12 synchronously deletes old-owner entities still attached
        # when a device is moved to another config entry.
        if old.config_entry_id != kwargs["new_config_entry_id"]:
            for entity in list(self.registry.items.values()):
                if entity.device_id == device_id and entity.config_entry_id == old.config_entry_id:
                    self.registry.mark_deleted(entity.entity_id)
        self.items[device_id] = SimpleNamespace(**{
            **vars(old), "config_entry_id": kwargs["new_config_entry_id"],
            "identifiers": kwargs["new_identifiers"],
            "disabled_by": None if kwargs["new_config_entry_id"] == "new-entry" else "config_entry",
        })


class ConfigEntries:
    def __init__(self, old):
        self.old = old

    def async_entries(self, domain):
        return [self.old] if domain == "hsz_eta" else []

    def async_update_entry(self, entry, **kwargs):
        entry.options = kwargs["options"]


class EtaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.old = SimpleNamespace(
            entry_id="old-entry", data={"host": "192.0.2.1"},
            disabled_by="user", state="not_loaded",
        )
        self.new = SimpleNamespace(
            entry_id="new-entry",
            data={"host": "192.0.2.1", "port": 80, m.CONF_ETA_MIGRATE_FROM: "old-entry"},
            options={},
        )
        self.temp = RegistryItem("sensor", "boiler_temperature")
        self.fault = RegistryItem("binary_sensor", "fault_active")
        self.history = RegistryItem("sensor", "error_history", device_id=None)
        items = [self.temp, self.fault, self.history]
        represented = {(item.domain, item.unique_id.removeprefix("old-entry_")) for item in items}
        items.extend(RegistryItem(domain, key) for domain, key in sorted(
            m.EXPECTED_SIGNALS - represented
        ))
        registry = Registry(items)
        self.hass = SimpleNamespace(
            devices=Devices(registry), registry=registry,
            loaded={}, config_entries=ConfigEntries(self.old),
            states=SimpleNamespace(async_available=lambda _: True),
        )

    def migrate(self):
        m.migrate_eta_registry(self.hass, self.new, "eta-serial")

    def test_move_preserves_ids_and_metadata_and_is_idempotent(self):
        self.migrate()
        for item in (self.temp, self.fault, self.history):
            self.assertEqual(item.config_entry_id, "new-entry")
            self.assertEqual(item.platform, "pico_rest")
            self.assertTrue(item.unique_id.startswith("eta-serial:"))
            key = item.unique_id.split(":")[1]
            self.assertEqual(item.id, f"uuid-{key}")
            self.assertEqual(item.entity_id, f"{item.domain}.custom_{key}")
            self.assertEqual(item.name, f"Custom {key}")
            self.assertEqual(item.area_id, "boiler_room")
        device = self.hass.devices.async_get("device-uuid")
        self.assertEqual(device.config_entry_id, "new-entry")
        self.assertEqual(device.identifiers, {("pico_rest", "eta-serial")})
        self.assertEqual(device.name_by_user, "My boiler")
        self.assertTrue(self.new.options[m.ETA_MIGRATION_DONE])
        self.assertEqual(self.old.disabled_by, "user")
        count = len(self.hass.registry.calls)
        self.migrate()
        self.assertEqual(len(self.hass.registry.calls), count)

    def test_all_105_deleted_recovered_without_id_changes(self):
        registry = self.hass.registry
        original = {key: (value.id, value.name, value.area_id)
                    for key, value in registry.items.items()}
        for key in list(registry.items):
            registry.mark_deleted(key)
        self.migrate()
        self.assertEqual(len(registry.restored), 105)
        self.assertEqual(set(registry.items), set(original))
        self.assertEqual(registry.deleted_entities, {})
        for key, value in registry.items.items():
            self.assertEqual((value.id, value.name, value.area_id), original[key])
            self.assertEqual(value.config_entry_id, "new-entry")
            self.assertEqual(value.device_id, "device-uuid")
        self.assertTrue(self.new.options[m.ETA_MIGRATION_DONE])

    def test_mixed_active_and_deleted(self):
        registry = self.hass.registry
        registry.mark_deleted(self.temp.entity_id)
        self.migrate()
        self.assertEqual(registry.restored, [self.temp.entity_id])
        self.assertEqual(len(registry.items), 105)

    def test_missing_deleted_record_stops_before_writes(self):
        registry = self.hass.registry
        registry.mark_deleted(self.temp.entity_id)
        registry.deleted_entities.clear()
        with self.assertRaisesRegex(m.EtaMigrationError, "104/105"):
            self.migrate()
        self.assertEqual(registry.restored, [])
        self.assertEqual(self.hass.devices.calls, [])

    def test_deleted_id_collision_stops_before_writes(self):
        registry = self.hass.registry
        registry.mark_deleted(self.temp.entity_id)
        self.hass.states.async_available = lambda _: False
        with self.assertRaisesRegex(m.EtaMigrationError, "collision"):
            self.migrate()
        self.assertEqual(registry.restored, [])
        self.assertEqual(self.hass.devices.calls, [])

    def test_deleted_foreign_owner_is_not_restored(self):
        registry = self.hass.registry
        registry.mark_deleted(self.temp.entity_id)
        for record in registry.deleted_entities.values():
            record.config_entry_id = "another-entry"
        with self.assertRaisesRegex(m.EtaMigrationError, "104/105"):
            self.migrate()
        self.assertEqual(registry.restored, [])

    def test_failure_after_recovery_leaves_restored_legacy_records(self):
        registry = self.hass.registry
        for key in list(registry.items):
            registry.mark_deleted(key)
        registry.fail_at = 2
        with self.assertRaisesRegex(m.EtaMigrationError, "reversed"):
            self.migrate()
        self.assertEqual(len(registry.items), 105)
        self.assertTrue(all(i.config_entry_id == "old-entry" for i in registry.items.values()))
        self.assertNotIn(m.ETA_MIGRATION_DONE, self.new.options)

    def test_conflict_detected_without_any_mutation(self):
        other = RegistryItem("sensor", "outside_temperature", device_id=None)
        other.entity_id = "sensor.some_other_entity"
        other.platform = "pico_rest"
        other.unique_id = "eta-serial:boiler_temperature"
        other.config_entry_id = "another-entry"
        self.hass.registry.items[other.entity_id] = other
        with self.assertRaisesRegex(m.EtaMigrationError, "collision"):
            self.migrate()
        self.assertEqual(self.hass.registry.calls, [])
        self.assertEqual(self.hass.devices.calls, [])

    def test_source_must_be_disabled_and_unloaded(self):
        self.old.disabled_by = None
        with self.assertRaisesRegex(m.EtaMigrationError, "Disable"):
            self.migrate()
        self.assertEqual(self.hass.devices.calls, [])
        self.old.disabled_by = "user"
        self.hass.loaded[self.temp.entity_id] = {}
        with self.assertRaisesRegex(m.EtaMigrationError, "still loaded"):
            self.migrate()
        self.assertEqual(self.hass.devices.calls, [])

    def test_unknown_signal_aborts_entire_migration(self):
        self.temp.unique_id = "old-entry_raw_999"
        with self.assertRaisesRegex(m.EtaMigrationError, "Unsupported"):
            self.migrate()
        self.assertEqual(self.hass.devices.calls, [])

    def test_injected_failure_restores_old_ownership(self):
        original = {key: value.unique_id for key, value in self.hass.registry.items.items()}
        self.hass.registry.fail_at = 2
        with self.assertRaisesRegex(m.EtaMigrationError, "reversed"):
            self.migrate()
        for key, value in self.hass.registry.items.items():
            self.assertEqual(value.config_entry_id, "old-entry")
            self.assertEqual(value.unique_id, original[key])
        self.assertEqual(self.hass.devices.async_get("device-uuid").config_entry_id, "old-entry")
        self.assertNotIn(m.ETA_MIGRATION_DONE, self.new.options)

    def test_wrong_host_aborts(self):
        self.new.data["host"] = "192.0.2.2"
        with self.assertRaisesRegex(m.EtaMigrationError, "uniquely"):
            self.migrate()
        self.assertEqual(self.hass.devices.calls, [])

    def test_already_existing_target_aborts(self):
        other = RegistryItem("sensor", "outside_temperature", device_id=None)
        other.config_entry_id = "new-entry"
        other.platform = "pico_rest"
        self.hass.registry.items[other.entity_id] = other
        with self.assertRaisesRegex(m.EtaMigrationError, "already has entities"):
            self.migrate()
        self.assertEqual(self.hass.registry.calls, [])
