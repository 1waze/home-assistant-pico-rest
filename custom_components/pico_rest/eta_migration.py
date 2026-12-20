"""Opt-in registry migration from standalone hsz_eta 0.3.5 (HA >= 2026.8).

Only registry ownership and integration identifiers change. No entity is
removed, renamed or recreated, and the recorder database is never touched.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import entity_sources

from .const import CONF_HOST, CONF_PORT, DEFAULT_PORT, DOMAIN
from .eta_data import BINARY_KEYS, SENSOR_KEYS

_LOGGER = logging.getLogger(__name__)

LEGACY_DOMAIN = "hsz_eta"
CONF_ETA_MIGRATE_FROM = "eta_migrate_from"
ETA_MIGRATION_DONE = "eta_migration_done"
SUPPORTED_KEYS = {"sensor": SENSOR_KEYS, "binary_sensor": BINARY_KEYS}


class EtaMigrationError(ValueError):
    """Stop migration before a conflict can cause duplicate or lost entities."""


@dataclass(frozen=True)
class EntityMove:
    entity_id: str
    old_unique_id: str
    new_unique_id: str
    device_id: str | None


def matching_legacy_entries(hass, host, port):
    """Legacy hsz_eta supports a literal IPv4 host on HTTP port 80."""
    if port != DEFAULT_PORT:
        return []
    return [
        entry for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        if entry.data.get(CONF_HOST) == host
    ]


def legacy_is_disabled(entry):
    """Require the user to explicitly disable and unload the source."""
    return entry.disabled_by is not None and entry.state is ConfigEntryState.NOT_LOADED


def build_plan(entities, source_id, hardware_id, target_lookup, loaded, device_id):
    """Validate all source identifiers and all target identities before mutation."""
    prefix = f"{source_id}_"
    plan = []
    seen = set()
    for item in entities:
        if item.platform != LEGACY_DOMAIN or item.config_entry_id != source_id:
            raise EtaMigrationError("Unexpected source registry ownership")
        if item.config_subentry_id is not None:
            raise EtaMigrationError("Legacy subentries are not supported")
        if item.entity_id in loaded:
            raise EtaMigrationError(f"Entity is still loaded: {item.entity_id}")
        if item.device_id not in (None, device_id):
            raise EtaMigrationError(f"Unexpected device: {item.entity_id}")
        if not item.unique_id.startswith(prefix):
            raise EtaMigrationError(f"Unknown legacy identifier: {item.entity_id}")
        key = item.unique_id[len(prefix):]
        if key not in SUPPORTED_KEYS.get(item.domain, ()):
            raise EtaMigrationError(f"Unsupported legacy signal: {item.entity_id}")
        uid = f"{hardware_id}:{key}"
        target = (item.domain, uid)
        if target in seen or target_lookup(item.domain, DOMAIN, uid) is not None:
            raise EtaMigrationError(f"Target entity collision: {item.entity_id}")
        seen.add(target)
        plan.append(EntityMove(item.entity_id, item.unique_id, uid, item.device_id))
    if not plan:
        raise EtaMigrationError("No legacy entities found")
    return plan


def migrate_eta_registry(hass, entry, hardware_id):
    """Transfer unloaded legacy registry records before adding new entities.

    This function is synchronous on the HA event loop: registry events cannot
    interleave with the transfer. Any exception during the write phase triggers
    best-effort reversal; a full backup is still mandatory.
    """
    source_id = entry.data.get(CONF_ETA_MIGRATE_FROM)
    if not source_id or entry.options.get(ETA_MIGRATION_DONE):
        return
    matches = matching_legacy_entries(
        hass, entry.data[CONF_HOST], entry.data.get(CONF_PORT, DEFAULT_PORT)
    )
    if len(matches) != 1 or matches[0].entry_id != source_id:
        raise EtaMigrationError("Legacy entry no longer uniquely matches host/port")
    source = matches[0]
    if not legacy_is_disabled(source):
        raise EtaMigrationError("Disable the old hsz_eta entry before migration")

    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    if er.async_entries_for_config_entry(registry, entry.entry_id):
        raise EtaMigrationError("Target already has entities; restore backup or use fresh entry")
    if dr.async_entries_for_config_entry(devices, entry.entry_id):
        raise EtaMigrationError("Target already has a device")
    old_devices = dr.async_entries_for_config_entry(devices, source_id)
    if len(old_devices) != 1:
        raise EtaMigrationError("Expected exactly one legacy ETA device")
    device = old_devices[0]
    if (
        device.identifiers != {(LEGACY_DOMAIN, source_id)}
        or device.config_subentry_id is not None
        or device.has_composite_identifiers
    ):
        raise EtaMigrationError("Unexpected legacy device identity")
    if device.disabled_by not in (None, dr.DeviceEntryDisabler.CONFIG_ENTRY):
        raise EtaMigrationError("Legacy device is individually disabled")
    source_entities = er.async_entries_for_config_entry(registry, source_id)
    source_ids = {item.entity_id for item in source_entities}
    attached = er.async_entries_for_device(registry, device.id, include_disabled_entities=True)
    if any(item.entity_id not in source_ids for item in attached):
        raise EtaMigrationError("Other integration entities are attached to the legacy device")
    plan = build_plan(
        source_entities, source_id, hardware_id, registry.async_get_entity_id,
        entity_sources(hass), device.id,
    )

    try:
        # Keep the existing device UUID so device-based automations and area stay valid.
        devices.async_update_device(
            device.id, new_config_entry_id=entry.entry_id,
            new_identifiers={(DOMAIN, hardware_id)},
        )
        for move in plan:
            registry.async_update_entity_platform(
                move.entity_id, DOMAIN, new_config_entry_id=entry.entry_id,
                new_unique_id=move.new_unique_id, new_device_id=move.device_id,
            )
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, ETA_MIGRATION_DONE: True}
        )
    except Exception as err:
        try:
            current_device = devices.async_get(device.id)
            if current_device is None:
                raise EtaMigrationError("Device no longer present")
            if current_device.config_entry_id == entry.entry_id:
                devices.async_update_device(
                    device.id, new_config_entry_id=source_id,
                    new_identifiers=device.identifiers,
                )
            for move in reversed(plan):
                current = registry.async_get(move.entity_id)
                if current is None:
                    raise EtaMigrationError(f"Entity no longer present: {move.entity_id}")
                if current.config_entry_id == entry.entry_id:
                    registry.async_update_entity_platform(
                        move.entity_id, LEGACY_DOMAIN, new_config_entry_id=source_id,
                        new_unique_id=move.old_unique_id, new_device_id=move.device_id,
                    )
                elif current.config_entry_id != source_id:
                    raise EtaMigrationError(f"Unexpected ownership: {move.entity_id}")
        except Exception as rollback_err:
            _LOGGER.exception("ETA registry reversal failed; restore the pre-migration backup")
            raise EtaMigrationError(
                "Migration reversal failed; restore HA backup"
            ) from rollback_err
        raise EtaMigrationError("ETA migration failed; registry changes reversed") from err
    _LOGGER.info("Migrated ETA device and %d existing entities without renaming", len(plan))
