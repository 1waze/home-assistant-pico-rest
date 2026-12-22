"""ETA monitor signal metadata and decoding, without Home Assistant dependencies."""

SIGNALS = {
    'emergency_stop_ok': ('Not-Aus OK?', None,
        'CANDIDATE', 'UNKNOWN'),
    'water_level_ok': ('WassermangelOK?', None,
        'CANDIDATE', 'UNKNOWN'),
    'safety_temperature_limiter_ok': ('STB OK?', None,
        'CANDIDATE', 'UNKNOWN'),
    'ash_container': ('Aschekübel', None,
        'CANDIDATE', 'UNKNOWN'),
    'grate_closed': ('Rost Zu', None,
        'CANDIDATE', 'UNKNOWN'),
    'ember_bed': ('Glutbett', None,
        'CANDIDATE', 'UNKNOWN'),
    'container_full': ('Behälter-Voll', None,
        'CANDIDATE', 'UNKNOWN'),
    'external_demand': ('Fremdanforder.', None,
        'CANDIDATE', 'UNKNOWN'),
    'stoker_current': ('Stokerstrom', None,
        'CORRELATED', 'UNKNOWN'),
    'discharge_current': ('Austr.Strom', None,
        'CORRELATED', 'UNKNOWN'),
    'lambda_current': ('Lambdas. I', 'A',
        'CANDIDATE', 'CORRELATED'),
    'lambda_voltage': ('Lambdas. U', 'V',
        'CANDIDATE', 'CORRELATED'),
    'lambda_signal': ('Lambdasig.[mV]', 'mV',
        'CANDIDATE', 'CORRELATED'),
    'external_reference_voltage': ('Ref.Sp.Ext', 'V',
        'CANDIDATE', 'CANDIDATE'),
    'positive_supply_voltage': ('Vers.+12V', 'V',
        'CANDIDATE', 'CANDIDATE'),
    'negative_supply_voltage': ('Vers.-12V', 'V',
        'CANDIDATE', 'CANDIDATE'),
    'stepper_supply_voltage': ('Vers.Stmot', 'V',
        'CANDIDATE', 'CANDIDATE'),
    'air_slider_position': ('Luftschieber', '%',
        'CORRELATED', 'CORRELATED'),
    'flue_temperature': ('Abgastemperatur', '°C',
        'VERIFIED', 'VERIFIED'),
    'boiler_temperature': ('Kesseltemperatur', '°C',
        'VERIFIED', 'VERIFIED'),
    'hot_water_temperature': ('Warmwassertemperatur', '°C',
        'VERIFIED', 'VERIFIED'),
    'outside_temperature': ('Außentemperatur', '°C',
        'VERIFIED', 'VERIFIED'),
    'direct_flow_temperature': ('Vorlauf Direktkreis', '°C',
        'VERIFIED', 'VERIFIED'),
    'mixed_flow_temperature': ('Vorlauf Mischkreis', '°C',
        'VERIFIED', 'VERIFIED'),
    'direct_circuit_room_temperature': ('Raumwert Direktkreis', '°C',
        'CORRELATED', 'CORRELATED'),
    'circuit_0_room_temperature': ('Raum 0', '°C',
        'VERIFIED', 'VERIFIED'),
    'board_temperature': ('Boardtemp.', '°C',
        'VERIFIED', 'VERIFIED'),
    'fan_speed': ('Gebl.Drehzahl', 'U/min',
        'VERIFIED', 'VERIFIED'),
    'hot_water_pump': ('Boilerpumpe', '%',
        'VERIFIED', 'VERIFIED'),
    'direct_circuit_pump': ('Direktkreispumpe', '%',
        'VERIFIED', 'VERIFIED'),
    'heating_circuit_0_pump': ('Pumpe 0', '%',
        'VERIFIED', 'VERIFIED'),
    'discharge_auger': ('Austragschn.', None,
        'CORRELATED', 'CORRELATED'),
    'stoker_auger': ('Stokerschn.', None,
        'CORRELATED', 'CORRELATED'),
    'heating_circuit_0_mixer': ('Mischer 0', None,
        'VERIFIED', 'CORRELATED'),
    'ash_removal': ('Entaschung', None,
        'CORRELATED', 'CORRELATED'),
    'air_slider_output': ('Luftschieber', None,
        'CORRELATED', 'CORRELATED'),
    'ignition': ('Zündung', None,
        'CORRELATED', 'CORRELATED'),
    'transport_fan': ('Transportgebl.', None,
        'CORRELATED', 'CORRELATED'),
    'cleaning': ('Reinigung', None,
        'CANDIDATE', 'CORRELATED'),
    'fault_signal': ('Störungsmeld.', None,
        'VERIFIED', 'VERIFIED'),
    'direct_circuit_party': ('Party DK', None,
        'CORRELATED', 'CORRELATED'),
    'circuit_0_party': ('Party 0', None,
        'CORRELATED', 'CORRELATED'),
    'external_heat_temperature': ('Fremdwärme', None,
        'CANDIDATE', 'UNKNOWN'),
    'external_heat_valve_93': ('UV-Fremdwärme', None,
        'CANDIDATE', 'UNKNOWN'),
    'burner_interlock': ('Brennerverbl.', None,
        'CANDIDATE', 'UNKNOWN'),
    'thermostat_output': ('Thermostat', None,
        'CANDIDATE', 'UNKNOWN'),
    'thermostat_hot_temperature': ('ThermostatHeiss', None,
        'CANDIDATE', 'UNKNOWN'),
    'thermostat_cold_temperature': ('Thermostat Kalt', None,
        'CANDIDATE', 'UNKNOWN'),
    'external_0_1': ('Extern 0/1', None,
        'CANDIDATE', 'UNKNOWN'),
    'circulation_pump': ('Zirkulationspu', None,
        'CANDIDATE', 'UNKNOWN'),
    'external_heat_valve_108': ('UV-Fremdwärme', None,
        'CANDIDATE', 'UNKNOWN'),
    'smoke_detector_ok': ('RauchmelderOK?', None,
        'CANDIDATE', 'UNKNOWN'),
    'pressure_sensor': ('Drucksensor', None,
        'CANDIDATE', 'UNKNOWN'),
    'hot_water_bottom_temperature': ('Boiler unten', None,
        'CANDIDATE', 'UNKNOWN'),
    'cleaning_switch': ('Schalter Reinig.', None,
        'CANDIDATE', 'UNKNOWN'),
    'oil_gas_boiler': ('Öl/Gaskessel', None,
        'CANDIDATE', 'UNKNOWN'),
    'boost_input': ('Hochsetz', None,
        'CANDIDATE', 'UNKNOWN'),
    'boost_pump': ('Pumpe Hochsetz', None,
        'CANDIDATE', 'UNKNOWN'),
    'fan_output': ('Gebläse', '%',
        'CORRELATED', 'CORRELATED'),
    'free_temperature_1': ('Freie Temp.1', None,
        'CANDIDATE', 'UNKNOWN'),
    'free_temperature_2': ('Freie Temp.2', None,
        'CANDIDATE', 'UNKNOWN'),
    'free_temperature_3': ('Freie Temp.3', None,
        'CANDIDATE', 'UNKNOWN'),
    'free_temperature_4': ('Freie Temp.4', None,
        'CANDIDATE', 'UNKNOWN'),
    'free_temperature_5': ('Freie Temp.5', None,
        'CANDIDATE', 'UNKNOWN'),
    'position_input': ('Position', None,
        'CANDIDATE', 'UNKNOWN'),
    'zero_position': ('Nullpunkt', None,
        'CANDIDATE', 'UNKNOWN'),
    'revolver': ('Revolver', None,
        'CANDIDATE', 'UNKNOWN'),
    'circuit_0_led': ('LED MK 0', None,
        'CANDIDATE', 'UNKNOWN'),
}

DERIVED = {
    'mixer_command': ('heating_circuit_0_mixer', {-1: 'ZU (Kandidat)', 0: 'HALT', 1: 'AUF'}),
    'fault_state': ('fault_signal', {0: 'Störung', 1: 'Keine Störung'}),
    'direct_circuit_mode': (
        'direct_circuit_party', {0: 'Schaltuhr', 1: 'Dauertag', 2: 'Dauernacht'}
    ),
    'mixed_circuit_mode': ('circuit_0_party', {0: 'Schaltuhr', 1: 'Dauertag', 2: 'Dauernacht'}),
    'stoker_auger_state': ('stoker_auger', {0: 'AUS', 1: 'EIN'}),
    'discharge_auger_state': ('discharge_auger', {0: 'AUS', 1: 'EIN'}),
    'transport_fan_state': ('transport_fan', {0: 'AUS', 1: 'EIN'}),
    'ignition_state': ('ignition', {0: 'AUS', 1: 'EIN'}),
    'ash_removal_command': (
        'ash_removal', {-1: '-1 aktiv', 0: 'HALT', 1: '+1 aktiv', 65535: '-1 aktiv'}
    ),
    'air_slider_command': ('air_slider_output', {-1: 'ZU', 0: 'HALT', 1: 'AUF', 65535: 'ZU'}),
    'cleaning_state': ('cleaning', {0: 'AUS', 1: 'EIN'}),
}

def validate_status(data):
    """Check core response fields, without interpreting missing measurements."""
    return isinstance(data.get("values"), dict) and isinstance(data.get("eta_connected"), bool)


def live_value(data, key):
    """Never use a cached measurement when the serial connection is down."""
    if data.get("eta_connected") is not True:
        return None
    values = data.get("values", {})
    return values.get(key) if isinstance(values, dict) else None


def derived_value(data, key):
    """Decode a correlated monitor signal; unexpected values remain unknown."""
    source, mapping = DERIVED[key]
    value = live_value(data, source)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return mapping.get(value)
    return None


def fault_active(data):
    """ETA fault output is inverted; an unknown state is not a healthy state."""
    value = live_value(data, "fault_signal")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value in (0, 1):
        return value == 0
    return None


STATUS = ("uptime_s", "eta_age_ms", "version", "ip")
DIAGNOSTICS = (
    "mc_requests", "frames", "rx_bytes", "parser_errors", "bad_md",
    "eta_outages", "eta_recoveries", "free_mem", "reset_cause", "running",
    "network_outages", "network_recoveries", "network_restarts",
)
ERRORS = ("error_text", "error_count", "error_timestamp", "error_history")
BINARY_KEYS = ("ethernet_connected", "eta_connected", "fault_active", "watchdog", "listener")
SENSOR_KEYS = frozenset((*SIGNALS, *DERIVED, *STATUS, *DIAGNOSTICS, *ERRORS))
