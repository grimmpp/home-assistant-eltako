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
import { WIZARD_STYLES, renderWizardFrame } from "./wizard_shell.js";
import { ACTUATOR_PLATFORMS, SENSOR_PLATFORMS, flattenCatalog, routeOf, searchCatalog } from "./catalog.js";
import { IMPORT_VIEW } from "./import_wizard.js";
import { ACTUATOR_VIEW } from "./actuator_wizard.js";

export { WIZARD_STYLES };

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
      // A and C come with part 2: the descriptor form with the template preselected
      w.legacy({ suggestion: { platform: entry.platform, eep: entry.eep, name: entry.hw_type },
                 template: entry.value });
    },
    g1(w) { w.go("g1"); },
    g3(w) { w.go("import", { mode: "import" }); },
    g4(w) { w.go("import", { mode: "restore" }); },
    a(w) { w.legacy({ suggestion: { platform: "binary_sensor" } }); },
    b(w) { w.go("actuator", { step: 0 }); },
    c(w) { w.legacy({ suggestion: { platform: "light" } }); },
    not_sure(w) { w.legacy({}); },
    g2(w) { w.openGatewayWizard({}); },
    manual(w) { w.legacy({}); },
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

/* ================================================================ controller */

const VIEWS = { menu: MENU_VIEW, g1: G1_VIEW, import: IMPORT_VIEW, actuator: ACTUATOR_VIEW };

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
    this.render();
    if (VIEWS[view].enter) VIEWS[view].enter(this);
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
      if (!name) return;
      const value = el.type === "checkbox" ? el.checked : el.type === "file" ? el.files : el.value;
      const view = VIEWS[this.s.view];
      if (view.onField) view.onField(this, name, value, event);
      else this.s[name] = value;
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
