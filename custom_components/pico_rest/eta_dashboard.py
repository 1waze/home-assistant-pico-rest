"""Read-only entity mapping for the optional ETA dashboard installer."""

from .eta_data import BINARY_KEYS, SENSOR_KEYS

CONF_ETA_DASHBOARD = "offer_eta_dashboard"
INSTALLER_PATH = "pico-rest-eta-setup"


def entity_mapping(entries, device_id):
    """Use only the selected entry's exact registered, enabled entity IDs."""
    result = {}
    prefix = device_id + ":"
    for entry in entries:
        if entry.platform != "pico_rest" or entry.disabled_by is not None:
            continue
        if not entry.unique_id.startswith(prefix):
            continue
        key = entry.unique_id[len(prefix):]
        if (entry.domain == "sensor" and key in SENSOR_KEYS) or (
            entry.domain == "binary_sensor" and key in BINARY_KEYS
        ):
            result[key] = entry.entity_id
    return result
