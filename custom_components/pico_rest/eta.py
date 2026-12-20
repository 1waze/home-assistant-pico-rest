"""Read-only ETA monitor entities for the Pico REST integration."""

from datetime import UTC, datetime, timedelta

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfInformation, UnitOfTemperature, UnitOfTime
from homeassistant.helpers.entity import EntityCategory

from .entity import PicoRestEntity
from .eta_data import DERIVED, SIGNALS, derived_value, fault_active, live_value

TEMPERATURES = {
    "boiler_temperature", "flue_temperature", "hot_water_temperature",
    "outside_temperature", "direct_flow_temperature", "mixed_flow_temperature",
    "circuit_0_room_temperature", "board_temperature", "direct_circuit_room_temperature",
}
STATUS = ("uptime_s", "eta_age_ms", "version", "ip")
DIAGNOSTICS = (
    "mc_requests", "frames", "rx_bytes", "parser_errors", "bad_md",
    "eta_outages", "eta_recoveries", "free_mem", "reset_cause", "running",
    "network_outages", "network_recoveries", "network_restarts",
)
ERRORS = ("error_text", "error_count", "error_timestamp", "error_history")


class ETASensor(PicoRestEntity, SensorEntity):
    """One ETA signal, decoded state, error, or diagnostic."""

    def __init__(self, coordinator, key, source):
        super().__init__(coordinator, key)
        self.key = key
        self.source = source
        self._attr_translation_key = "eta_" + key
        self._attr_suggested_object_id = "eta_" + key
        if key in TEMPERATURES:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision = 1
        elif source == "values":
            self._attr_native_unit_of_measurement = SIGNALS[key][1]
        elif source in ("status", "diagnostics"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            if key == "uptime_s":
                self._attr_device_class = SensorDeviceClass.DURATION
                self._attr_native_unit_of_measurement = UnitOfTime.SECONDS
            elif key == "eta_age_ms":
                self._attr_native_unit_of_measurement = UnitOfTime.MILLISECONDS
            elif key in ("free_mem", "rx_bytes"):
                self._attr_native_unit_of_measurement = UnitOfInformation.BYTES
        self._error_id = None
        self._error_time = None

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self.source == "values":
            return live_value(data, self.key)
        if self.source == "derived":
            return derived_value(data, self.key)
        if self.source == "diagnostics":
            diag = data.get("_eta_diagnostics") or {}
            if self.key.startswith("network_"):
                return (diag.get("network") or {}).get(self.key[8:])
            return diag.get(self.key)
        if self.source == "status":
            return data.get(self.key)
        if self.key == "error_history":
            history = data.get("_eta_history")
            return len(history.get("messages", [])) if isinstance(history, dict) else None
        errors = data.get("errors")
        if not isinstance(errors, dict):
            return None
        last = errors.get("last") or {}
        if self.key == "error_count":
            return errors.get("count")
        if self.key == "error_text":
            return str(last.get("message", "Keine empfangen"))[:255]
        if not last:
            return None
        age = errors.get("age_ms")
        if not isinstance(age, (int, float)) or age < 0:
            return None
        error_id = (last.get("id"), last.get("ticks_ms"), last.get("message"))
        if self._error_id != error_id:
            self._error_id = error_id
            self._error_time = (
                datetime.now(UTC) - timedelta(milliseconds=age)
            ).isoformat(timespec="seconds")
        return self._error_time

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self.source == "values":
            _, _, signal_status, decode_status = SIGNALS[self.key]
            return {
                "raw": (data.get("raw") or {}).get(self.key),
                "age_ms": (data.get("value_age_ms") or {}).get(self.key),
                "signal_status": signal_status,
                "decode_status": decode_status,
            }
        if self.key == "error_history":
            history = data.get("_eta_history") or {}
            return {"messages": history.get("messages", [])}
        if self.source == "errors":
            errors = data.get("errors") or {}
            return {"last": errors.get("last"), "persisted": errors.get("persisted")}
        return None


class ETABinarySensor(PicoRestEntity, BinarySensorEntity):
    """ETA connectivity and fault state."""

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self.key = key
        self._attr_translation_key = "eta_" + key
        self._attr_suggested_object_id = "eta_" + key
        self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if key == "fault_active":
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM
        elif key in ("ethernet_connected", "eta_connected", "listener"):
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def is_on(self):
        data = self.coordinator.data or {}
        if self.key == "fault_active":
            return fault_active(data)
        if self.key in ("watchdog", "listener"):
            diag = data.get("_eta_diagnostics") or {}
            value = (
                (diag.get("network") or {}).get("listener")
                if self.key == "listener" else diag.get("watchdog")
            )
        else:
            value = data.get(self.key)
        return value if isinstance(value, bool) else None

    @property
    def available(self):
        return super().available and self.is_on is not None


def eta_sensors(coordinator):
    """Build the ETA-specific sensor list without wireless or control entities."""
    return [
        *(ETASensor(coordinator, key, "values") for key in SIGNALS),
        *(ETASensor(coordinator, key, "derived") for key in DERIVED),
        *(ETASensor(coordinator, key, "status") for key in STATUS),
        *(ETASensor(coordinator, key, "diagnostics") for key in DIAGNOSTICS),
        *(ETASensor(coordinator, key, "errors") for key in ERRORS),
    ]


def eta_binary_sensors(coordinator):
    """Build the read-only fault and diagnostics sensors."""
    return [
        ETABinarySensor(coordinator, key)
        for key in ("ethernet_connected", "eta_connected", "fault_active", "watchdog", "listener")
    ]
