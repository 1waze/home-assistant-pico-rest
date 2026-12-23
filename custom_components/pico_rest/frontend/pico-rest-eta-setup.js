/* Admin-only installer: native Lovelace websocket API, no .storage manipulation. */
export const DASHBOARD_PATH = "eta-heizung";
export const DASHBOARD_TITLE = "ETA Heizung";

const POINTS = [
  "outside_temperature", "flue_temperature", "boiler_temperature",
  "direct_flow_temperature", "mixed_flow_temperature", "hot_water_temperature",
  "stoker_auger_state", "discharge_auger_state", "transport_fan_state",
  "ignition_state", "ash_removal_command", "cleaning_state", "air_slider_position",
  "air_slider_command", "fan_speed", "fan_output", "direct_circuit_pump",
  "heating_circuit_0_pump", "hot_water_pump", "mixer_command",
  "error_text", "eta_connected", "fault_active",
];
const TEMPERATURES = POINTS.slice(0, 6);
const FAULTS = ["fault_active", "error_text", "error_timestamp", "error_count", "error_history"];
const DIAGNOSTICS = [
  "eta_connected", "ethernet_connected", "version", "ip", "uptime_s", "eta_age_ms",
  "watchdog", "listener", "running", "free_mem", "mc_requests", "frames",
  "rx_bytes", "parser_errors", "bad_md", "eta_outages", "eta_recoveries",
  "network_outages", "network_recoveries", "network_restarts",
];
const ACTORS = POINTS.slice(6, 20);
const REQUIRED = [...POINTS, ...FAULTS, ...DIAGNOSTICS];
const validID = id => typeof id === "string" && /^(sensor|binary_sensor)\.[a-z0-9_]+$/.test(id);

export function buildDashboard(entities) {
  const absent = [...new Set(REQUIRED)].filter(key => !validID(entities[key]));
  if (absent.length) throw new Error("Fehlende oder deaktivierte Entitäten / Missing entities: " + absent.join(", "));
  const refs = keys => keys.map(key => entities[key]);
  const list = (title, keys) => ({
    type: "entities", title, entities: refs(keys), show_header_toggle: false,
  });
  const graph = (title, keys) => ({
    type: "history-graph", title, hours_to_show: 24, entities: refs(keys),
  });
  const history = entities.error_history;
  return {
    title: DASHBOARD_TITLE,
    views: [
      {title: "Anlagenübersicht", path: "heizung", icon: "mdi:fire", type: "panel",
        cards: [{type: "custom:pico-rest-eta-card",
          entities: Object.fromEntries(POINTS.map(key => [key, entities[key]]))}]},
      {title: "Betriebsanalyse", path: "betriebsanalyse", icon: "mdi:chart-line", cards: [
        graph("Temperaturen", TEMPERATURES),
        graph("Gebläse und Pumpen", ["fan_output", "direct_circuit_pump",
          "heating_circuit_0_pump", "hot_water_pump"]),
        list("Aktor-Ansteuerungen", ACTORS),
      ]},
      {title: "Störungen", path: "stoerungen", icon: "mdi:alert-circle-outline", cards: [
        list("Aktueller Status und letzte Meldung", FAULTS),
        {type: "markdown", title: "Fehlerarchiv", entity_id: history,
          content: "{% set messages = state_attr('" + history + "', 'messages') %}\n"
            + "{% if messages %}{% for m in messages | reverse %}\n"
            + "---\n<pre>{{ m.message | e }}</pre>\n{% endfor %}"
            + "{% else %}Keine archivierten Meldungen verfügbar.{% endif %}"},
      ]},
      {title: "Diagnose", path: "diagnose", icon: "mdi:stethoscope", cards: [
        list("Gateway und Kommunikation", DIAGNOSTICS),
      ]},
    ],
  };
}

export async function createDashboard(callWS, entities) {
  const config = buildDashboard(entities);
  const existing = await callWS({type: "lovelace/dashboards/list"});
  if (existing.some(d => d.url_path === DASHBOARD_PATH ||
      d.title?.trim().toLowerCase() === DASHBOARD_TITLE.toLowerCase())) {
    throw new Error("ETA Heizung existiert bereits. Es wird nichts überschrieben.");
  }
  // The native create API also checks path collisions (including other panels).
  await callWS({type: "lovelace/dashboards/create", url_path: DASHBOARD_PATH,
    title: DASHBOARD_TITLE, icon: "mdi:fire", show_in_sidebar: true,
    require_admin: false, mode: "storage"});
  try {
    await callWS({type: "lovelace/config/save", url_path: DASHBOARD_PATH, config});
  } catch (error) {
    // Never delete/overwrite a dashboard automatically, even after a save error.
    throw new Error("Dashboard-Eintrag angelegt, Inhalt konnte nicht sicher gespeichert werden. "
      + "Bitte unter Einstellungen → Dashboards prüfen. " + (error.message || ""));
  }
}

if (typeof customElements !== "undefined" && !customElements.get("pico-rest-eta-setup")) {
  class EtaSetup extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode: "open"});
      this.loading = false;
      this.loaded = false;
    }

    connectedCallback() {
      if (this._hass && !this.loaded && !this.loading) this.load();
    }

    set hass(hass) {
      this._hass = hass;
      if (this.isConnected && !this.loaded && !this.loading) this.load();
    }

    async load() {
      this.loading = true;
      this.shadowRoot.innerHTML = `
        <style>
          :host{display:block;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,sans-serif)}
          main{max-width:660px;margin:32px auto;padding:24px;border:1px solid var(--divider-color);
          border-radius:12px;background:var(--card-background-color)}
          label,select,button{display:block;margin:16px 0}
          select,button{font:inherit;padding:12px;border-radius:6px;color:var(--primary-text-color);
          background:var(--card-background-color);border:1px solid var(--divider-color)}
          button{background:var(--primary-color);color:var(--text-primary-color);cursor:pointer}
          button:disabled{opacity:.5;cursor:default}
          a{color:var(--primary-color)} p{line-height:1.55}
        </style>
        <main><h1>ETA Heizung</h1>
          <p>Ein eigenes, bearbeitbares Dashboard für das ausgewählte ETA-Gateway erstellen.
          Bestehende Dashboards werden nicht überschrieben.</p>
          <label for="gateway">ETA-Gateway</label><select id="gateway" disabled></select>
          <button disabled>Dashboard erstellen</button>
          <p role="status" aria-live="polite">Gateway wird gesucht …</p>
          <a hidden href="/eta-heizung">ETA Heizung öffnen</a>
        </main>`;
      const root = this.shadowRoot;
      const status = root.querySelector("[role=status]");
      const select = root.querySelector("select");
      const button = root.querySelector("button");
      try {
        if (!this._hass.user?.is_admin) throw new Error("Administrator erforderlich.");
        const devices = await this._hass.callWS({type: "pico_rest/eta_dashboard_devices"});
        if (!devices.length) throw new Error("Kein eingerichtetes ETA-Gateway gefunden. Bitte neu laden.");
        for (const device of devices) {
          const option = document.createElement("option");
          option.value = device.entry_id;
          option.textContent = device.name;
          select.append(option);
        }
        select.disabled = false;
        button.disabled = false;
        status.textContent = "";
        button.addEventListener("click", async () => {
          button.disabled = true;
          select.disabled = true;
          status.textContent = "Dashboard wird erstellt …";
          try {
            // Refresh IDs immediately before creation, in case the user renamed them.
            const current = await this._hass.callWS({type: "pico_rest/eta_dashboard_devices"});
            const device = current.find(d => d.entry_id === select.value);
            if (!device) throw new Error("Gateway nicht mehr verfügbar.");
            await createDashboard(msg => this._hass.callWS(msg), device.entities);
            status.textContent = "Dashboard wurde erstellt. Es kann in Home Assistant bearbeitet werden.";
            root.querySelector("a").hidden = false;
          } catch (error) {
            status.textContent = error.message || String(error);
            button.disabled = false;
            select.disabled = false;
          }
        });
      } catch (error) {
        status.textContent = error.message || String(error);
      } finally {
        this.loading = false;
        this.loaded = true;
      }
    }
  }
  customElements.define("pico-rest-eta-setup", EtaSetup);
}
