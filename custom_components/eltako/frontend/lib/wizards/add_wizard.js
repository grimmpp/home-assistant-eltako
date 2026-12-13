/**
 * The Add flow (spec §5): one "What do you want to add?" dialog that routes to a wizard.
 *
 * The controller lives in the shell (eltako-panel.js), not in a page: the dialog can be opened
 * from every page (ctx.openAdd) and must survive the page's periodic re-render. It renders
 * into its own outlet (#wizard-outlet) and wires everything through event delegation:
 *   data-wz-action  click → handler of the current view
 *   data-wz-field   input/change → stored in the view state without re-rendering
 * While it is open the shell does not refresh the page (isOpen), so nothing typed is lost.
 *
 * Part 1 (this file + import_wizard.js + actuator_wizard.js) contains every path the existing
 * backend supports: G1 (start the search), G2 (gateway wizard), G3 import, G4 restore,
 * B wireless actuator incl. B2 travel time and the Finish step. A push button / sensor (A),
 * series 14 (C) and "Not sure" open the existing descriptor form until part 2.
 */
import { WS } from "../api.js";
import { escapeHtml, icon } from "../utils.js";
import { FORM_STYLES, readFields, renderFields } from "../form.js";
import { gatewayOption } from "../sender_gateway.js";
import { WIZARD_STYLES as SHELL_STYLES, renderWizardFrame } from "./wizard_shell.js";
import { ACTUATOR_PLATFORMS, SENSOR_PLATFORMS, flattenCatalog, routeOf, searchCatalog } from "./catalog.js";
import { IMPORT_VIEW } from "./import_wizard.js";
import { ACTUATOR_VIEW } from "./actuator_wizard.js";

// The manual wizard uses the same backend-delivered field descriptors and styles as the
// legacy editor. Keeping this here prevents the wizard from developing a second schema.
export const WIZARD_STYLES = SHELL_STYLES + FORM_STYLES;

const STRINGS = {
  title: "What do you want to add?",
  searchLabel: "Search a product – the right steps follow automatically",
  searchPlaceholder: "e.g. FAM14, FSR61NP, FT55, FSB61, PCT14 …",
  categories: "Show:",
  wholeInstallation: "A whole installation",
  wholeInstallationHint: "everything at once – usually the first step",
  singleDevices: "Single devices",
  singleDevicesHint: "one at a time, e.g. a new push button",
  g1: "Read the FAM14 via USB",
  g1Hint: "Home Assistant reads all bus actuators and every button taught into them. ≈ 3 min.",
  g3: "Import a PCT14 export",
  g3Hint: "From your electrician – PCT14 .xml, EnOcean Device Manager .eodm or YAML, several files at once.",
  g4: "Restore a backup",
  g4Hint: "An export of this integration – extend the current state or replace it.",
  a: "Push button or sensor",
  aHint: "Opens the device form with the sensor profiles.",
  b: "Wireless actuator",
  bHint: "Learn mode on, Home Assistant does the rest.",
  c: "New series 14 actuator",
  cHint: "Added to the rail – opens the device form for a bus position.",
  notSure: "Not sure what it is?",
  notSureHint: "Opens the device form; the newly discovered addresses on My devices show what was heard.",
  g2: "Another gateway",
  g2Hint: "FGW14-USB, USB300, LAN",
  manual: "Expert: create manually (address, EEP, sender ID)",
  manualTitle: "Add a device manually",
  cancel: "Cancel",
  needGateway: "Connect a gateway first",
  noHits: "No product matches – try the type name printed on the device, or create it manually.",
  routes: { wireless_actuator: "wireless actuator wizard", series14: "device form · series 14",
            sensor: "device form · sensor", other: "device form" },
  g1Title: "Read the FAM14 via USB",
  g1Steps: ["Prepare", "Search"],
  g1Prepare: "Turn the rotary switch of the FAM14 to position 2 and connect it to this computer with "
    + "the USB cable. Home Assistant then finds the gateway, reads every bus and adds the devices it "
    + "recognises. That takes a few minutes, and it also writes the sender addresses of Home Assistant "
    + "into the actuators – without them an actuator does not react to a command.",
  g1Progress: "The progress is shown in the banner on top of every page; you can cancel it there.",
  g1Start: "Search devices & teach in",
  g1Note: "Uses the same search as step 2 of the Initial Setup.",
  g1Started: "The search is running.",
  loading: "Loading the catalog …",
};

const CATEGORY_CHIPS = [
  { id: "all", label: "All" },
  { id: "light", label: "Light", platforms: ["light"] },
  { id: "switch", label: "Switch", platforms: ["switch"] },
  { id: "cover", label: "Cover", platforms: ["cover"] },
  { id: "climate", label: "Heating", platforms: ["climate"] },
  { id: "sensors", label: "Sensors & push buttons", platforms: SENSOR_PLATFORMS },
];

/** Re-render a wizard result list from state without making the search field unusable. */
function rerenderSearch(w, selector) {
  const input = w.outlet().querySelector(`input[data-wz-field="query"]`);
  const caret = input && typeof input.selectionStart === "number" ? input.selectionStart : null;
  w.render();
  const next = w.outlet().querySelector(selector);
  const nextInput = w.outlet().querySelector(`input[data-wz-field="query"]`);
  if (next && nextInput && typeof nextInput.focus === "function") {
    nextInput.focus();
    if (caret !== null && typeof nextInput.setSelectionRange === "function") {
      const position = Math.min(caret, String(nextInput.value || "").length);
      nextInput.setSelectionRange(position, position);
    }
  }
}

/* ======================================================================= menu */

const MENU_VIEW = {
  render(w) {
    const s = w.s;
    const hasGateway = w.gateways().length > 0;
    const disabled = hasGateway ? "" : `disabled title="${escapeHtml(STRINGS.needGateway)}"`;
    const tile = (action, iconName, glyph, title, hint, attrs = "", extra = "") => `
      <button class="wz-tile ${extra}" data-wz-action="${action}" ${attrs}>
        <span class="wz-tile-icon">${icon(iconName, glyph)}</span>
        <span><b>${escapeHtml(title)}</b><small>${escapeHtml(hint)}</small>
          ${attrs.includes("disabled") ? `<small>${escapeHtml(STRINGS.needGateway)}</small>` : ""}</span>
      </button>`;
    const body = `
      <div class="wz-field">
        <label for="wz-query">${escapeHtml(STRINGS.searchLabel)}</label>
        <input id="wz-query" class="wz-search" type="search" data-wz-field="query" autocomplete="off"
               placeholder="${escapeHtml(STRINGS.searchPlaceholder)}" value="${escapeHtml(s.query || "")}" />
      </div>
      <div class="wz-chips" role="group" aria-label="${escapeHtml(STRINGS.categories)}">
        ${CATEGORY_CHIPS.map((chip) => `
          <button class="wz-chip ${s.category === chip.id ? "active" : ""}" data-wz-action="category"
                  data-category="${chip.id}">${escapeHtml(chip.label)}</button>`).join("")}
      </div>
      <div id="wz-results">${this.results(w)}</div>
      <div class="wz-section-label">${escapeHtml(STRINGS.wholeInstallation)}<span>${escapeHtml(STRINGS.wholeInstallationHint)}</span></div>
      <div class="wz-tiles">
        ${tile("g1", "mdi:usb", "⌁", STRINGS.g1, STRINGS.g1Hint)}
        ${tile("g3", "mdi:file-import-outline", "⇩", STRINGS.g3, STRINGS.g3Hint)}
        ${tile("g4", "mdi:backup-restore", "↺", STRINGS.g4, STRINGS.g4Hint)}
      </div>
      <div class="wz-section-label">${escapeHtml(STRINGS.singleDevices)}<span>${escapeHtml(STRINGS.singleDevicesHint)}</span></div>
      <div class="wz-tiles">
        ${tile("a", "mdi:gesture-tap-button", "▭", STRINGS.a, STRINGS.aHint, disabled)}
        ${tile("b", "mdi:lightbulb-outline", "◌", STRINGS.b, STRINGS.bHint, disabled)}
        ${tile("c", "mdi:view-column-outline", "▥", STRINGS.c, STRINGS.cHint, disabled)}
      </div>
      <div class="wz-tiles">
        ${tile("not_sure", "mdi:help-circle-outline", "?", STRINGS.notSure, STRINGS.notSureHint, disabled, "wz-dashed")}
        ${tile("g2", "mdi:router-wireless", "◉", STRINGS.g2, STRINGS.g2Hint)}
      </div>`;
    return renderWizardFrame({
      title: STRINGS.title, body,
      note: `<button class="wz-link" data-wz-action="manual">${escapeHtml(STRINGS.manual)}</button>`,
      actions: `<button class="action" data-wz-action="close">${escapeHtml(STRINGS.cancel)}</button>`,
    });
  },

  /** the hit list under the search; re-rendered on its own so the input keeps its focus */
  results(w) {
    const s = w.s;
    if (!s.catalog) return `<div class="hint">${escapeHtml(STRINGS.loading)}</div>`;
    const chip = CATEGORY_CHIPS.find((entry) => entry.id === s.category) || CATEGORY_CHIPS[0];
    if (!s.query && chip.id === "all") return "";
    const hits = searchCatalog(s.catalog, s.query, { platforms: chip.platforms || null });
    if (!hits.length) return `<div class="hint">${escapeHtml(STRINGS.noHits)}</div>`;
    return `<div class="wz-results" role="list">
      ${hits.map((entry) => `
        <button class="wz-result" role="listitem" data-wz-action="pick" data-value="${escapeHtml(entry.value)}"
                data-platform="${escapeHtml(entry.platform)}">
          <b>${escapeHtml(entry.hw_type)}</b>
          <span>${escapeHtml(entry.description || "")} · ${escapeHtml(entry.platformLabel)}</span>
          <span class="mono">${escapeHtml(entry.eep)}</span>
          <span class="wz-route">${escapeHtml(STRINGS.routes[routeOf(entry)])} ›</span>
        </button>`).join("")}
    </div>`;
  },

  onField(w, name, value) {
    if (name !== "query") return;
    w.s.query = value;
    const results = w.outlet().querySelector("#wz-results");
    if (results) results.innerHTML = this.results(w);
  },

  actions: {
    category(w, el) { w.s.category = el.dataset.category; w.render(); },
    pick(w, el) {
      const entry = (w.s.catalog || []).find((item) => item.value === el.dataset.value
                                                    && item.platform === el.dataset.platform);
      if (!entry) return;
      if (routeOf(entry) === "wireless_actuator") {
        w.go("actuator", { product: entry, step: 1 });
        return;
      }
      if (routeOf(entry) === "sensor") {
        w.go("sensor", { step: 2, selected: entry, address: w.s.address || "" });
        return;
      }
      if (routeOf(entry) === "series14") {
        w.go("series14", { step: 1, selected: entry, address: w.s.address || "00-00-00-01" });
        return;
      }
      w.legacy({ suggestion: { platform: entry.platform, eep: entry.eep, name: entry.hw_type },
                 template: entry.value });
    },
    g1(w) { w.go("g1"); },
    g3(w) { w.go("import", { mode: "import" }); },
    g4(w) { w.go("import", { mode: "restore" }); },
    a(w) { w.go("sensor", { step: 0 }); },
    b(w) { w.go("actuator", { step: 0 }); },
    c(w) { w.go("series14", { step: 0 }); },
    not_sure(w) { w.go("sensor", { step: 0 }); },
    g2(w) { w.openGatewayWizard(w.s.gatewayPreset || {}); },
    manual(w) { w.go("manual"); },
  },
};

/* =============================================================== manual entry */

/**
 * Manual entry is the old device editor inside the Add wizard. The form definition, EEP
 * catalog, defaults and validation still come from the backend; the wizard only chooses the
 * gateway/platform/template and submits the resulting values.
 */
const MANUAL_VIEW = {
  enter(w) {
    const s = w.s;
    s.platform = s.platform || "binary_sensor";
    s.values = { ...(s.values || {}) };
    if (s.address && !s.values.id) s.values.id = s.address;
    if (s.selected) {
      s.deviceType = s.deviceType || s.selected.value;
      s.values.eep = s.values.eep || s.selected.eep;
      if (!s.values.name) s.values.name = s.selected.hw_type;
    }
    if (s.gatewayId === undefined || s.gatewayId === null) {
      s.gatewayId = (w.gateways()[0] || {}).id ?? null;
    }
    // A device selected from Unknown Devices already has an address and EEP; show its latest
    // telegram immediately after the first manual-form render as well.
    setTimeout(() => { if (w.s === s) this._requestPreview(w); }, 0);
  },

  _platform(w) {
    return (w.s.form?.platforms || []).find((entry) => entry.platform === w.s.platform)
      || (w.s.form?.platforms || [])[0] || { fields: [], device_types: [] };
  },

  render(w) {
    const s = w.s;
    const platform = this._platform(w);
    const gateways = w.gateways();
    const values = s.values || {};
    const templates = platform.device_types || [];
    const body = `
      <div class="wz-panel">Enter an address and either choose a device or select an EEP. The
        device and EEP suggestions are supplied by the backend. For a bus device, select the
        bus gateway here; this is also where its local bus address is assigned.</div>
      <div class="form-grid">
        <div class="field"><label for="wz-manual-gateway">Gateway / bus *</label>
          <select id="wz-manual-gateway" data-wz-field="gatewayId" required>
            ${gateways.map((gateway) => gatewayOption(gateway,
              { selected: String(gateway.id) === String(s.gatewayId) })).join("")}
          </select>
          <span class="field-help">Bus devices use the selected bus gateway. Wireless devices use a gateway with a base id.</span>
        </div>
        <div class="field"><label for="wz-manual-platform">Platform *</label>
          <select id="wz-manual-platform" data-wz-field="platform">
            ${(w.s.form?.platforms || []).map((entry) => `<option value="${escapeHtml(entry.platform)}"
              ${entry.platform === s.platform ? "selected" : ""}>${escapeHtml(entry.label || entry.platform)}</option>`).join("")}
          </select>
        </div>
        ${templates.length ? `<div class="field"><label for="wz-manual-device">Device (optional)</label>
          <select id="wz-manual-device" data-wz-field="deviceType">
            <option value="">&mdash; choose an EEP manually &mdash;</option>
            ${templates.map((template) => `<option value="${escapeHtml(template.value)}"
              ${template.value === s.deviceType ? "selected" : ""}>${escapeHtml(template.label || template.hw_type)} · ${escapeHtml(template.eep || "")}</option>`).join("")}
          </select>
          <span class="field-help">Choosing a device fills the EEP and supported settings.</span>
        </div>` : ""}
      </div>
      <div class="form-grid" id="wz-manual-fields">${renderFields(platform.fields || [], values)}</div>
      ${s.telegramPreview?.found ? `<div class="wz-panel ok">
        <b>Latest telegram for this address (${escapeHtml(s.telegramPreview.eep)})</b>
        <div class="multi-device-meta">${Object.entries(s.telegramPreview.decoded || {})
          .map(([key, value]) => `<span><b>${escapeHtml(key)}:</b> ${escapeHtml(String(value))}</span>`)
          .join("")}</div>
      </div>` : s.telegramPreviewLoading ? `<div class="wz-panel">Reading latest telegram&hellip;</div>` : ""}
      ${s.error ? `<div class="form-error">${escapeHtml(s.error)}</div>` : ""}
      ${s.saved ? `<div class="wz-panel ok">Device added successfully. It is now available in My devices.</div>` : ""}`;
    return renderWizardFrame({
      title: STRINGS.manualTitle,
      body,
      note: "The backend validates the same fields as configuration.yaml.",
      actions: s.saved
        ? `<button class="action primary" data-wz-action="close">Done</button>`
        : `<button class="action" data-wz-action="close">Cancel</button>
           <button class="action primary" data-wz-action="save" data-busy-block="any">Add device</button>`,
    });
  },

  _rememberFields(w) {
    const fields = w.outlet().querySelector("#wz-manual-fields");
    if (fields) w.s.values = readFields(fields);
  },

  onField(w, name, value) {
    const s = w.s;
    if (name === "gatewayId") { s.gatewayId = value === "" ? null : Number(value); return; }
    if (name === "platform") {
      this._rememberFields(w);
      s.platform = value;
      s.deviceType = null;
      s.error = null;
      w.render();
      this._requestPreview(w);
      return;
    }
    if (name === "deviceType") {
      this._rememberFields(w);
      s.deviceType = value || null;
      const platform = this._platform(w);
      const template = (platform.device_types || []).find((entry) => entry.value === value);
      if (template) {
        s.values.eep = template.eep;
        if (template.sender_eep) s.values.sender = { ...(s.values.sender || {}), eep: template.sender_eep };
        if (!s.values.name) s.values.name = template.hw_type;
      }
      s.error = null;
      w.render();
      this._requestPreview(w);
    }
  },

  async _requestPreview(w) {
    this._rememberFields(w);
    const s = w.s;
    const address = String(s.values?.id || "").trim();
    const eep = String(s.values?.eep || "").trim();
    const key = `${address.toUpperCase()}|${eep.toUpperCase()}`;
    if (!address || !eep || s.telegramPreviewKey === key) return;
    const request = (s.telegramPreviewRequest || 0) + 1;
    s.telegramPreviewRequest = request;
    s.telegramPreviewKey = key;
    s.telegramPreviewLoading = true;
    s.telegramPreview = null;
    w.render();
    const result = await w.ctx().api.call(WS.LOG_PREVIEW, { address, eep });
    if (w.s !== s || s.telegramPreviewRequest !== request) return;
    s.telegramPreviewLoading = false;
    s.telegramPreview = result;
    w.render();
  },

  onFormField(w) { this._requestPreview(w); },

  actions: {
    back(w) { w.go("menu"); },
    async save(w) {
      const s = w.s;
      this._rememberFields(w);
      const platform = this._platform(w);
      const values = s.values || {};
      if (s.gatewayId === null || s.gatewayId === undefined || !values.id || !values.eep) {
        s.error = "Gateway, address and EEP are required.";
        w.render();
        return;
      }
      s.saving = true;
      w.render();
      const result = await w.ctx().api.call(WS.DEVICE_ADD, {
        gateway_id: Number(s.gatewayId), platform: platform.platform, device: values,
      });
      if (!result) {
        s.saving = false;
        s.error = w.ctx().api.failureMessage("Could not add the device.");
        w.ctx().api.lastError = null;
        w.render();
        return;
      }
      s.changed = true;
      s.saved = true;
      s.saving = false;
      w.render();
    },
  },
};

/* ========================================================================= G1 */

const G1_VIEW = {
  render(w) {
    const started = w.s.started;
    const body = `
      <div class="wz-panel">${escapeHtml(STRINGS.g1Prepare)}</div>
      ${started ? `<div class="wz-panel ok">${escapeHtml(STRINGS.g1Started)} ${escapeHtml(STRINGS.g1Progress)}</div>`
                : `<div class="hint">${escapeHtml(STRINGS.g1Progress)}</div>`}
      ${w.s.error ? `<div class="wz-panel error">${escapeHtml(w.s.error)}</div>` : ""}`;
    return renderWizardFrame({
      title: STRINGS.g1Title, steps: STRINGS.g1Steps, current: started ? 1 : 0, back: !started, body,
      note: escapeHtml(STRINGS.g1Note),
      actions: started
        ? `<button class="action primary" data-wz-action="close">Done</button>`
        : `<button class="action" data-wz-action="close">${escapeHtml(STRINGS.cancel)}</button>
           <button class="action primary" data-wz-action="start" data-busy-block="any">
             ${icon("mdi:magnify-scan", "◎")} ${escapeHtml(STRINGS.g1Start)}</button>`,
    });
  },
  actions: {
    back(w) { w.go("menu"); },
    async start(w) {
      const ctx = w.ctx();
      if (ctx.isBusy("any")) { w.s.error = ctx.busyReason("any"); w.render(); return; }
      // the same call as "Search devices & teach in" of the setup guide (H12)
      const result = await ctx.api.call(WS.PNP_RUN, { rescan_bus: true });
      if (!result) {
        w.s.error = (ctx.api.lastError || {}).message || "The search could not be started.";
        ctx.api.lastError = null;
      } else if (result.started === false) {
        w.s.error = result.reason === "already_running" ? "A search is already running." :
          result.reason === "disabled" ? "Plug & play is switched off in the settings." : String(result.reason);
      } else {
        w.s.started = true;
      }
      await ctx.refreshActivity();
      w.render();
    },
  },
};

/* ======================================================================= A: sensor / push button */

const SENSOR_VIEW = {
  render(w) {
    const s = w.s;
    const sensorEntries = searchCatalog(s.catalog || [], s.query || "", {
      platforms: SENSOR_PLATFORMS, limit: 80,
    });
    const recent = (s.telegrams || []).filter((telegram) => telegram.address).slice(0, 12);
    const body = s.step === 0 ? `
      <div class="wz-panel">Press a button or trigger the sensor now. The newest received
        telegrams appear below. Nothing is added until you choose a product and press Save.</div>
      <div class="wz-section-label">Recently received</div>
      ${recent.length ? `<div class="wz-results">${recent.map((telegram) => `
        <button class="wz-result" data-wz-action="select-telegram"
                data-address="${escapeHtml(telegram.address)}"
                data-eep="${escapeHtml(telegram.teach_in_profile || telegram.eep || "")}">
          <b class="mono">${escapeHtml(telegram.address)}</b>
          <span>${escapeHtml(telegram.eep || telegram.teach_in_profile || telegram.msg_type || "telegram")}</span>
          <span class="mono">${escapeHtml(telegram.data || "")}</span>
        </button>`).join("")}</div>`
        : `<div class="hint">No telegram has been received yet. Press the device and open this dialog again.</div>`}
      <div class="wz-panel warn">Listen mode accepts F6 rockers, D5 contacts and A5 sensor
        teach-in telegrams. A device can also be entered manually from the expert form.</div>
      ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}` : s.step === 1 ? `
      <div class="wz-field"><label>Search product or EEP</label>
        <input class="wz-search" type="search" data-wz-field="query" value="${escapeHtml(s.query || "")}" />
      </div>
      <div id="wz-sensors" class="wz-results">${sensorEntries.length ? sensorEntries.map((entry) => `
        <button class="wz-result" data-wz-action="select-product"
                data-value="${escapeHtml(entry.value)}" data-platform="${escapeHtml(entry.platform)}">
          <b>${escapeHtml(entry.hw_type)}</b><span>${escapeHtml(entry.description || "")}</span>
          <span class="mono">${escapeHtml(entry.eep)}</span>
        </button>`).join("") : `<div class="hint">No matching sensor or push button.</div>`}</div>
      ${s.selected ? `<div class="wz-panel ok">${escapeHtml(s.selected.hw_type || s.selected.eep)} selected for
        <span class="mono">${escapeHtml(s.address || "unknown address")}</span>.</div>` : ""}` : `
      ${s.saved ? `<div class="wz-panel ok">Device added successfully. You can find it in My devices.</div>` : ""}
      <div class="wz-grid"><div class="wz-side"><b class="active">Finish</b>
        <span class="todo">The card is created with these values.</span></div>
        <div class="wz-two"><div>
          <div class="wz-field"><label>Address</label><input class="mono" data-wz-field="address"
            value="${escapeHtml(s.address || "")}" placeholder="FF-AA-80-01" /></div>
          <div class="wz-field"><label>Name</label><input data-wz-field="name"
            value="${escapeHtml(s.name || (s.selected || {}).hw_type || "New device")}" /></div>
          <div class="wz-field"><label>Room</label><input data-wz-field="area"
            placeholder="Home Assistant area" value="${escapeHtml(s.area || "")}" /></div>
          ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}
        </div><div class="wz-preview"><b>Preview</b><div class="wz-big">${escapeHtml(s.name || (s.selected || {}).hw_type || "New device")}</div>
          <small>${escapeHtml(s.selected?.eep || "sensor")} · <span class="mono">${escapeHtml(s.address || "-")}</span></small>
        </div></div></div>`;
    const steps = ["Listen", "Product", "Finish"];
    return renderWizardFrame({ title: "Add a push button or sensor", steps, current: s.step,
      back: s.step > 0, body, note: "Nothing is written before Save.", actions:
        s.step === 0 ? `<button class="action" data-wz-action="close">Cancel</button>` :
        s.step === 1 ? `<button class="action" data-wz-action="back">Back</button>
          <button class="action primary" data-wz-action="next" ${s.selected ? "" : "disabled"}>Continue</button>` :
        `<button class="action" data-wz-action="back">Back</button>
          ${s.saved ? `<button class="action primary" data-wz-action="close">Done</button>` : `<button class="action primary" data-wz-action="save" data-busy-block="any"
            ${s.selected && s.address && !s.saving ? "" : "disabled"}>Save device</button>`}` });
  },
  async enter(w) {
    const result = await w.ctx().api.call(WS.LOG_RECENT, { limit: 30 });
    w.s.telegrams = result?.telegrams || w.ctx().state.telegrams || [];
    w.render();
  },
  onField(w, name, value) {
    if (["name", "area"].includes(name)) { w.s[name] = value; return; }
    if (name !== "query") return;
    w.s.query = value;
    rerenderSearch(w, "#wz-sensors");
  },
  actions: {
    "select-telegram"(w, el) {
      w.s.address = el.dataset.address;
      w.s.eep = el.dataset.eep || "";
      w.s.step = 1;
      w.render();
    },
    "select-product"(w, el) {
      w.s.selected = (w.s.catalog || []).find((entry) => entry.value === el.dataset.value
        && entry.platform === el.dataset.platform);
      if (w.s.selected && !w.s.eep) w.s.eep = w.s.selected.eep;
      w.s.step = 2;
      w.render();
    },
    next(w) { w.s.step = 2; w.render(); },
    back(w) { w.s.step = Math.max(0, w.s.step - 1); w.render(); },
    async save(w) {
      const selected = w.s.selected;
      const gateway = w.gateways()[0];
      if (!selected || !w.s.address || !gateway) {
        w.s.error = gateway ? "Select a telegram and product first." : "Connect a gateway first.";
        w.render();
        return;
      }
      w.s.saving = true;
      w.render();
      const result = await w.ctx().api.call(WS.DEVICE_ADD, {
        gateway_id: gateway.id, platform: selected.platform,
        device: { id: w.s.address, eep: selected.eep, name: w.s.name || selected.hw_type,
          ...(w.s.area ? { area: w.s.area } : {}) },
      });
      if (!result) {
        w.s.saving = false;
        w.s.error = w.ctx().api.failureMessage("Could not add the device.");
        w.render();
        return;
      }
      w.s.changed = true;
      w.s.step = 2;
      w.s.saved = true;
      w.s.saving = false;
      w.render();
    },
  },
};

/* ======================================================================= C: series 14 actuator */

const SERIES14_VIEW = {
  render(w) {
    const s = w.s;
    const products = searchCatalog(s.catalog || [], s.query || "", { limit: 80 })
      .filter((entry) => entry.platform && (entry.category === "series14" || /[A-Z]14(?!\d)/i.test(entry.hw_type)));
    const members = (s.bus?.members || []).filter((member) => member.address || member.id);
    const selected = s.selected;
    const body = s.step === 0 ? `
      <div class="wz-panel">Choose a module found on the bus, or select a Series 14 product from
        the catalog. The device is not created until the final step.</div>
      ${members.length ? `<div class="wz-section-label">Found on your bus</div><div class="wz-results">${members.map((member) => `
        <button class="wz-result" data-wz-action="select-member" data-address="${escapeHtml(member.address || member.id)}"
          data-eep="${escapeHtml(member.eep || "")}"><b class="mono">${escapeHtml(member.address || member.id)}</b>
          <span>${escapeHtml(member.name || member.product || "bus module")}</span><span class="mono">${escapeHtml(member.eep || "")}</span></button>`).join("")}</div>` : ""}
      <div class="wz-section-label">All Series 14 devices</div>
      <input class="wz-search" type="search" data-wz-field="query" placeholder="FSR14, FSB14, FHK14 …" value="${escapeHtml(s.query || "")}" />
      <div id="wz-series14" class="wz-results">${products.length ? products.map((entry) => `<button class="wz-result" data-wz-action="select-product"
        data-value="${escapeHtml(entry.value)}" data-platform="${escapeHtml(entry.platform)}"><b>${escapeHtml(entry.hw_type)}</b>
        <span>${escapeHtml(entry.description || "")}</span><span class="mono">${escapeHtml(entry.eep)}</span></button>`).join("")
        : `<div class="hint">No Series 14 product matches.</div>`}</div>` : `
      ${s.saved ? `<div class="wz-panel ok">Actuator added successfully. Teach in the HA sender from the device popup when ready.</div>` : ""}
      <div class="wz-grid"><div class="wz-side"><b class="active">Finish</b><span class="todo">Review the module before adding it.</span></div>
        <div><div class="wz-field"><label>Bus address</label><input class="mono" data-wz-field="address"
          value="${escapeHtml(s.address || "")}" placeholder="00-00-00-01" /></div>
        <div class="wz-field"><label>Name</label><input data-wz-field="name" value="${escapeHtml(s.name || selected?.hw_type || "Series 14 device")}" /></div>
        <div class="wz-field"><label>Room</label><input data-wz-field="area" placeholder="Home Assistant area" value="${escapeHtml(s.area || "")}" /></div>
        ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}</div></div>`;
    return renderWizardFrame({ title: "Add a Series 14 actuator", steps: ["Pick", "Finish"], current: s.step,
      back: s.step > 0, body, note: "Writing the HA sender is a separate, explicit teach-in action.", actions:
        s.step === 0 ? `<button class="action" data-wz-action="close">Cancel</button>` :
        `<button class="action" data-wz-action="back">Back</button>${s.saved
          ? `<button class="action primary" data-wz-action="close">Done</button>`
          : `<button class="action primary" data-wz-action="save" data-busy-block="bus"
          ${selected && s.address && !s.saving ? "" : "disabled"}>Add actuator</button>`}` });
  },
  async enter(w) {
    const bus = await w.ctx().api.call(WS.BUS_MEMBERS);
    w.s.bus = bus || { members: [] };
    w.render();
  },
  onField(w, name, value) {
    if (["name", "area"].includes(name)) { w.s[name] = value; return; }
    if (name !== "query") return;
    w.s.query = value;
    rerenderSearch(w, "#wz-series14");
  },
  actions: {
    "select-member"(w, el) { w.s.address = el.dataset.address; w.s.eep = el.dataset.eep; w.s.step = 1; w.render(); },
    "select-product"(w, el) {
      w.s.selected = (w.s.catalog || []).find((entry) => entry.value === el.dataset.value
        && entry.platform === el.dataset.platform);
      if (!w.s.address) w.s.address = "00-00-00-01";
      w.s.step = 1; w.render();
    },
    back(w) { w.s.step = 0; w.render(); },
    async save(w) {
      const selected = w.s.selected || { platform: "light", eep: w.s.eep || "A5-38-08", hw_type: "Series 14 actuator" };
      const gateway = w.gateways().find((entry) => entry.bus_gateway || entry.type === "fam14") || w.gateways()[0];
      if (!gateway || !w.s.address) { w.s.error = "Select a bus module and gateway first."; w.render(); return; }
      w.s.saving = true; w.render();
      const result = await w.ctx().api.call(WS.DEVICE_ADD, { gateway_id: gateway.id, platform: selected.platform,
        device: { id: w.s.address, eep: selected.eep || w.s.eep, name: w.s.name || selected.hw_type,
          ...(w.s.area ? { area: w.s.area } : {}) } });
      if (!result) { w.s.saving = false; w.s.error = w.ctx().api.failureMessage("Could not add the Series 14 actuator."); w.render(); return; }
      w.s.changed = true; w.s.saved = true; w.s.saving = false; w.render();
    },
  },
};

/* ================================================================ controller */

const VIEWS = { menu: MENU_VIEW, manual: MANUAL_VIEW, g1: G1_VIEW, import: IMPORT_VIEW,
  actuator: ACTUATOR_VIEW, sensor: SENSOR_VIEW, series14: SERIES14_VIEW };

export class AddWizard {
  /**
   * @param {object} host
   * @param {() => object} host.context   the panel context (ctx)
   * @param {() => HTMLElement} host.outlet the element the wizard renders into
   * @param {(options: object) => void} host.legacy opens the v2.2.4 add form with a prefill
   * @param {() => void} host.applyBusyLocks
   */
  constructor(host) {
    this.host = host;
    this.s = null;
    this._bound = false;
  }

  get isOpen() { return this.s !== null; }

  ctx() { return this.host.context(); }

  outlet() { return this.host.outlet(); }

  /** gateways which can carry devices (have a base id) - from eltako/devices/form */
  gateways() { return ((this.s || {}).form || {}).gateways || []; }

  async open(view = "menu", extra = {}) {
    this.s = { view, query: "", category: "all", form: null, catalog: null, ...extra };
    this._bind();
    this.render();
    await this._load();
    this.render();
  }

  async _load() {
    const ctx = this.ctx();
    const [form, list] = await Promise.all([ctx.api.call(WS.DEVICE_FORM), ctx.api.call(WS.DEVICE_LIST)]);
    if (!this.s) return;
    this.s.form = form || { platforms: [], gateways: [], areas: [] };
    this.s.catalog = flattenCatalog(this.s.form);
    this.s.devices = (list || {}).devices || ctx.state.configuredDevices || [];
    ctx.api.lastError = null;
  }

  go(view, extra = {}) {
    const keep = { form: this.s.form, catalog: this.s.catalog, devices: this.s.devices };
    this.s = { view, ...keep, ...extra };
    if (VIEWS[view].enter) VIEWS[view].enter(this);
    // Enter hooks initialise the view (manual defaults, recent telegrams, bus members) before
    // the first frame is rendered. Otherwise a preselected platform/device would be lost in
    // the first paint and only appear after a later unrelated refresh.
    this.render();
  }

  /** Closes the wizard. A view may veto (e.g. ask whether a half-added device is kept). */
  async close() {
    if (!this.s) return;
    const view = VIEWS[this.s.view];
    if (view.beforeClose && (await view.beforeClose(this)) === false) return;
    const changed = this.s.changed;
    this.s = null;
    this.outlet().innerHTML = "";
    if (changed) await this.host.reloadPage();
  }

  render() {
    if (!this.s) return;
    const outlet = this.outlet();
    if (!outlet) return;
    outlet.innerHTML = VIEWS[this.s.view].render(this);
    // Keep the search field responsive even when a host/browser does not bubble input
    // events from the wizard outlet reliably (this occurs with some HA/Safari combinations).
    // The delegated listener below remains the fallback for all other fields.
    const search = outlet.querySelector('input[data-wz-field="query"]');
    if (search && typeof search.addEventListener === "function") {
      search.addEventListener("input", (event) => {
        event.stopPropagation();
        const view = VIEWS[this.s?.view];
        if (this.s && view?.onField) view.onField(this, "query", search.value, event);
      });
    }
    this.host.applyBusyLocks();
    const focus = outlet.querySelector("[autofocus], #wz-query");
    if (focus && this.s.view === "menu" && !this.s.focused) { focus.focus(); this.s.focused = true; }
  }

  /** Hands over to the v2.2.4 form (A, C, manual entry, prefilled hand-overs). */
  legacy(options) {
    this.s = null;
    this.outlet().innerHTML = "";
    this.host.legacy(options);
  }

  /** G2: the existing gateway wizard of the overview page, as the bus page's D9 does it. */
  openGatewayWizard(preset) {
    this.s = null;
    this.outlet().innerHTML = "";
    this.host.openGatewayWizard(preset);
  }

  onKeyDown(event) {
    if (!this.s || event.key !== "Escape") return false;
    this.close();
    return true;
  }

  _bind() {
    if (this._bound) return;
    const outlet = this.outlet();
    if (!outlet) return;
    this._bound = true;
    outlet.addEventListener("click", async (event) => {
      if (!this.s) return;
      const target = /** @type {Element} */ (event.target);
      if (target.matches("[data-wz-backdrop]")) { this.close(); return; }
      const el = /** @type {HTMLElement} */ (target.closest("[data-wz-action]"));
      if (!el || el.hasAttribute("disabled")) return;
      event.preventDefault();
      const action = el.dataset.wzAction;
      if (action === "close") { this.close(); return; }
      const handler = (VIEWS[this.s.view].actions || {})[action];
      if (handler) await handler.call(VIEWS[this.s.view], this, el);
    });
    const onField = (event) => {
      if (!this.s) return;
      const el = /** @type {HTMLInputElement} */ (event.target);
      const name = el.dataset ? el.dataset.wzField : null;
      const value = el.type === "checkbox" ? el.checked : el.type === "file" ? el.files : el.value;
      const view = VIEWS[this.s.view];
      if (name) {
        if (view.onField) view.onField(this, name, value, event);
        else this.s[name] = value;
      } else if (el.dataset?.field && view.onFormField) {
        view.onFormField(this, el, value, event);
      }
    };
    // choices fire "input" and "change" - each field is reported exactly once: text fields on
    // every keystroke ("input"), everything else when the choice is made ("change")
    const isChoice = (el) => ["checkbox", "radio", "file"].includes(el.type) || el.tagName === "SELECT";
    outlet.addEventListener("input", (event) => { if (!isChoice(event.target)) onField(event); });
    outlet.addEventListener("change", (event) => { if (isChoice(event.target)) onField(event); });
    for (const type of ["dragover", "dragleave", "drop"]) {
      outlet.addEventListener(type, (event) => {
        if (!this.s) return;
        const view = VIEWS[this.s.view];
        if (view.onDrag) view.onDrag(this, event);
      });
    }
  }
}

export { ACTUATOR_PLATFORMS };
