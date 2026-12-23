"""Pico REST integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    PicoRestClient,
    PicoRestConnectionError,
    PicoRestInvalidResponse,
)
from .const import CONF_API_TOKEN, DEFAULT_PORT, DOMAIN, PLATFORMS, SUPPORTED_DEVICE_TYPES
from .coordinator import PicoRestCoordinator
from .eta_dashboard import CONF_ETA_DASHBOARD, INSTALLER_PATH
from .eta_migration import (
    CONF_ETA_MIGRATE_FROM,
    ETA_MIGRATION_DONE,
    EtaMigrationError,
    migrate_eta_registry,
)
from .frontend import async_register_frontend
from .migration import (
    apply_v041_entity_cleanup,
    apply_v042_color_entity_cleanup,
    migrate_entry_identity,
)

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

@dataclass
class PicoRestRuntimeData:
    """Runtime data for a Pico REST config entry."""

    client: PicoRestClient
    coordinator: PicoRestCoordinator


type PicoRestConfigEntry = ConfigEntry[PicoRestRuntimeData]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up Pico REST frontend support."""
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PicoRestConfigEntry) -> bool:
    """Set up Pico REST from a config entry."""
    session = async_get_clientsession(hass)
    client = PicoRestClient(
        session,
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
        entry.data.get(CONF_API_TOKEN),
    )

    try:
        info = await client.async_get_info()
    except PicoRestConnectionError as err:
        raise ConfigEntryNotReady(f"Cannot reach Pico REST device: {err}") from err
    except PicoRestInvalidResponse as err:
        raise ConfigEntryError(f"Invalid Pico REST device: {err}") from err

    device_type = str(info.get("device_type", ""))
    if device_type not in SUPPORTED_DEVICE_TYPES:
        raise ConfigEntryError(f"Unsupported Pico REST device type: {device_type}")

    device_id = str(info["device_id"])
    if device_type == "eta_gateway" and entry.unique_id != device_id:
        raise ConfigEntryError("ETA hardware identity changed; migration refused")
    migrate_entry_identity(hass, entry, device_type, device_id)
    if device_type != "eta_gateway":
        apply_v041_entity_cleanup(hass, entry, device_type, device_id)
        apply_v042_color_entity_cleanup(hass, entry, device_type, device_id)

    coordinator = PicoRestCoordinator(hass, entry, client, info)
    await coordinator.async_config_entry_first_refresh()

    if (
        device_type == "eta_gateway"
        and entry.data.get(CONF_ETA_MIGRATE_FROM)
        and not entry.options.get(ETA_MIGRATION_DONE)
    ):
        if coordinator.data.get("eta_connected") is not True:
            raise ConfigEntryNotReady("ETA serial connection not ready for registry migration")
        try:
            migrate_eta_registry(hass, entry, device_id)
        except EtaMigrationError as err:
            raise ConfigEntryError(str(err)) from err

    entry.runtime_data = PicoRestRuntimeData(client=client, coordinator=coordinator)
    platforms = ["sensor", "binary_sensor"] if device_type == "eta_gateway" else PLATFORMS
    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    if device_type == "eta_gateway" and entry.data.get(CONF_ETA_DASHBOARD):
        # The admin completes the native Lovelace operation in their browser.
        # Consume this one-time offer; never recreate a deleted dashboard on boot.
        try:
            persistent_notification.async_create(
                hass,
                f"[ETA Dashboard einrichten / Set up ETA dashboard](/{INSTALLER_PATH})",
                title="ETA Heizung",
                notification_id=f"pico_rest_eta_dashboard_{entry.entry_id}",
            )
            data = dict(entry.data)
            data.pop(CONF_ETA_DASHBOARD, None)
            hass.config_entries.async_update_entry(entry, data=data)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Could not display optional ETA dashboard setup link")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PicoRestConfigEntry) -> bool:
    """Unload a Pico REST config entry."""
    device_type = entry.runtime_data.coordinator.info.get("device_type")
    platforms = ["sensor", "binary_sensor"] if device_type == "eta_gateway" else PLATFORMS
    return await hass.config_entries.async_unload_platforms(entry, platforms)
