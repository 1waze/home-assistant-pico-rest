import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";

const source = await readFile(new URL(
  "../custom_components/pico_rest/frontend/pico-rest-eta-setup.js", import.meta.url
), "utf8");
const { buildDashboard, createDashboard } = await import(
  "data:text/javascript;base64," + Buffer.from(source).toString("base64")
);
const keys = [
  "outside_temperature", "flue_temperature", "boiler_temperature",
  "direct_flow_temperature", "mixed_flow_temperature", "hot_water_temperature",
  "stoker_auger_state", "discharge_auger_state", "transport_fan_state",
  "ignition_state", "ash_removal_command", "cleaning_state", "air_slider_position",
  "air_slider_command", "fan_speed", "fan_output", "direct_circuit_pump",
  "heating_circuit_0_pump", "hot_water_pump", "mixer_command", "error_text",
  "error_timestamp", "error_count", "error_history", "version", "ip", "uptime_s",
  "eta_age_ms", "running", "free_mem", "mc_requests", "frames", "rx_bytes",
  "parser_errors", "bad_md", "eta_outages", "eta_recoveries", "network_outages",
  "network_recoveries", "network_restarts",
];
const entities = Object.fromEntries([
  ...keys.map(k => [k, "sensor.renamed_" + k + "_2"]),
  ...["eta_connected", "ethernet_connected", "fault_active", "watchdog", "listener"]
    .map(k => [k, "binary_sensor.renamed_" + k + "_2"]),
]);

test("actual registry IDs, overview, history, archive and diagnostics", () => {
  const config = buildDashboard(entities);
  assert.equal(config.views.length, 4);
  assert.equal(config.views[0].cards[0].entities.fault_active, entities.fault_active);
  assert.equal(config.views[0].cards[0].entities.boiler_temperature, entities.boiler_temperature);
  assert.ok(config.views[2].cards[1].content.includes(entities.error_history));
});
test("missing entity prevents all writes", async () => {
  await assert.rejects(createDashboard(() => assert.fail(), {...entities, fault_active: null}), /fault_active/);
});
test("existing title or path prevents all writes", async () => {
  for (const existing of [{title:"ETA Heizung", url_path:"custom-eta"}, {url_path:"eta-heizung"}]) {
    const calls = [];
    await assert.rejects(createDashboard(async msg => {
      calls.push(msg.type);
      return [existing];
    }, entities), /existiert bereits/);
    assert.deepEqual(calls, ["lovelace/dashboards/list"]);
  }
});
test("native storage dashboard creation", async () => {
  const calls = [];
  await createDashboard(async msg => {
    calls.push(msg);
    return [];
  }, entities);
  assert.deepEqual(calls.map(x => x.type), [
    "lovelace/dashboards/list", "lovelace/dashboards/create", "lovelace/config/save",
  ]);
  assert.equal(calls[1].mode, "storage");
  assert.equal(calls[2].url_path, "eta-heizung");
});
test("save failure does not delete or retry", async () => {
  const calls = [];
  await assert.rejects(createDashboard(async msg => {
    calls.push(msg.type);
    if (msg.type.endsWith("/save")) throw new Error("offline");
    return [];
  }, entities), /nicht sicher gespeichert/);
  assert.equal(calls.length, 3);
});
