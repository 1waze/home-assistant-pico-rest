/* Read-only ETA plant overview. Values are bound to configured HA entity IDs. */
const ETA_SVG = "http://www.w3.org/2000/svg";
const ETA_LAYOUT = new URL("./eta-layout.svg", import.meta.url).href;
const ETA_POINTS = {
  outside_temperature: [237, 205, "°C"],
  flue_temperature: [657, 205, "°C"],
  boiler_temperature: [285, 835, "°C"],
  direct_flow_temperature: [1262, 245, "°C"],
  mixed_flow_temperature: [1262, 525, "°C"],
  hot_water_temperature: [1262, 805, "°C"],
  stoker_auger_state: [440, 491],
  discharge_auger_state: [440, 527],
  transport_fan_state: [440, 563],
  ignition_state: [440, 599],
  ash_removal_command: [440, 635],
  cleaning_state: [440, 671],
  air_slider_position: [440, 707, "%"],
  air_slider_command: [440, 743],
  fan_speed: [630, 405, "U/min"],
  fan_output: [630, 435, "%", "Soll: "],
  direct_circuit_pump: [980, 267, "%"],
  heating_circuit_0_pump: [980, 542, "%"],
  hot_water_pump: [980, 827, "%"],
  mixer_command: [795, 598],
};
const ETA_COLORS = {on: "#42d681", off: "#758899", unknown: "#b4c3ce"};

class PicoRestEtaCard extends HTMLElement {
  setConfig(config) {
    if (!config.entities || typeof config.entities !== "object") {
      throw new Error("Provide an entities mapping (ETA signal name → entity ID).");
    }
    this.config = config;
    if (!this.shadowRoot) this.attachShadow({mode: "open"});
    this.render();
  }

  getCardSize() { return 7; }

  set hass(hass) {
    this._hass = hass;
    if (this.config) this.render();
  }

  state(key) {
    return this._hass?.states?.[this.config.entities[key]];
  }

  value(key) {
    const value = this.state(key)?.state;
    return value == null || ["unknown", "unavailable", ""].includes(value) ? null : value;
  }

  number(key) {
    const value = this.value(key);
    if (value === null) return null;
    const number = Number(value);
    return Number.isFinite(number) ? number : null;
  }

  svg(tag, attrs, parent) {
    const el = document.createElementNS(ETA_SVG, tag);
    for (const [k,v] of Object.entries(attrs)) el.setAttribute(k, v);
    parent.append(el);
    return el;
  }

  label(svg, x, y, text, size = 25) {
    const el = this.svg("text", {
      x, y, fill: "#fff", "font-size": size, "text-anchor": "middle",
      "dominant-baseline": "middle", "font-weight": "bold",
    }, svg);
    el.textContent = text;
    return el;
  }

  symbol(svg, x, y, state, kind) {
    const color = ETA_COLORS[state];
    this.svg("circle", {cx:x,cy:y,r:29,fill:"#1c2933",stroke:color,"stroke-width":3}, svg);
    if (kind === "pump") {
      this.svg("path",{d:`M${x-13} ${y-17} L${x+17} ${y} L${x-13} ${y+17} Z`,fill:color},svg);
    } else if (kind === "mixer") {
      this.svg("path",{d:`M${x-20} ${y-16} L${x+20} ${y+16} V${y-16} L${x-20} ${y+16} Z M${x-13} ${y+23} L${x} ${y} L${x+13} ${y+23} Z`,fill:color},svg);
    } else {
      for (let i=0;i<4;i++) {
        const a=i*Math.PI/2;
        this.svg("ellipse",{cx:x+Math.cos(a)*13,cy:y+Math.sin(a)*13,rx:11,ry:8,fill:color,transform:`rotate(${i*90+30} ${x+Math.cos(a)*13} ${y+Math.sin(a)*13})`},svg);
      }
    }
  }

  render() {
    if (!this.shadowRoot) return;
    if (!this._card) {
      const style = document.createElement("style");
      style.textContent = `
        :host {display:block}
        ha-card {overflow:hidden; background:#1c2933}
        .banner {background:#a51b26;color:white;padding:12px 16px;
          font-weight:700;white-space:pre-wrap;overflow-wrap:anywhere}
        .connection {background:#665020;color:white;padding:10px 16px;}
        svg {display:block;width:100%;height:auto;font-family:Arial,sans-serif}
        [hidden] {display:none!important}
      `;
      this._card = document.createElement("ha-card");
      this._banner = document.createElement("div");
      this._banner.className = "banner";
      this._banner.setAttribute("role", "alert");
      this._connection = document.createElement("div");
      this._connection.className = "connection";
      this._connection.setAttribute("role", "status");
      this._card.append(this._banner, this._connection);
      this._view = this.svg("svg",{viewBox:"0 0 1500 1000",role:"img","aria-label":"ETA Anlagenübersicht"},this._card);
      this.svg("image",{href:ETA_LAYOUT,width:1500,height:1000},this._view);
      this._overlay = this.svg("g",{},this._view);
      this.shadowRoot.append(style,this._card);
    }
    const fault = this.value("fault_active");
    const error = this.state("error_text");
    const message = error && this.value("error_text") !== null
      ? (error.attributes?.last?.message || error.state) : "";
    this._banner.hidden = fault !== "on";
    this._banner.textContent = fault === "on"
      ? "STÖRUNG — Letzte Meldung: " + (message || "Fehlertext noch nicht verfügbar") : "";
    const connected = this.value("eta_connected");
    this._connection.hidden = connected === "on" && fault !== null;
    this._connection.textContent = connected !== "on"
      ? "ETA-Verbindung nicht bestätigt — Messwerte unbekannt."
      : "Störungsstatus unbekannt.";
    this._overlay.replaceChildren();
    const svg = this._overlay;
    for (const [key,[x,y,unit,prefix]] of Object.entries(ETA_POINTS)) {
      let value = connected === "on" ? this.value(key) : null;
      if (value !== null && unit) {
        const n = this.number(key);
        value = n === null ? null : new Intl.NumberFormat("de-DE",{
          maximumFractionDigits: unit === "U/min" ? 0 : 1,
          minimumFractionDigits: unit === "°C" ? 1 : 0,
        }).format(n) + " " + unit;
      }
      this.label(svg,x,y,(prefix || "") + (value ?? "—"), x === 440 ? 21 : 25);
    }
    for (const [key,x,y] of [
      ["direct_circuit_pump",980,225],["heating_circuit_0_pump",980,500],
      ["hot_water_pump",980,785],["fan_speed",630,300],
    ]) {
      const n = connected === "on" ? this.number(key) : null;
      const isFan = key === "fan_speed";
      const state = n === null || n < 0 || (!isFan && n > 100)
        ? "unknown" : n > 0 ? "on" : "off";
      this.symbol(svg,x,y,state,isFan?"fan":"pump");
    }
    const mixer = connected === "on" ? this.value("mixer_command") : null;
    this.symbol(svg,795,500,mixer === "HALT" ? "off" :
      ["AUF","ZU","ZU (Kandidat)"].includes(mixer) ? "on" : "unknown","mixer");
  }
}

if (!customElements.get("pico-rest-eta-card")) {
  customElements.define("pico-rest-eta-card", PicoRestEtaCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type:"pico-rest-eta-card", name:"Pico REST ETA – Anlagenübersicht",
    description:"Read-only ETA heating monitor with fault banner.", preview:false,
  });
}
