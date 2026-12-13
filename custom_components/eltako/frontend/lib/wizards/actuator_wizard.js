/**
 * Wizard B "Wireless actuator" (spec §5.4) with B2 "cover travel time" (§5.5) and the Finish
 * step (§5.8).
 *
 * product → gateway & actuator address (sender = gateway base id + free offset, shown) →
 * learn mode + send teach-in (eltako/devices/add, then eltako/devices/teach_in) → test
 * ("Did it switch?") → [cover: travel time] → name & room (eltako/devices/update).
 *
 * The device is created right before the teach-in telegram is sent - the backend teaches in the
 * sender of a configured device. Leaving the wizard afterwards asks whether to keep it.
 */
import { WS } from "../api.js";
import { escapeHtml, icon } from "../utils.js";
import { renderWizardFrame } from "./wizard_shell.js";
import { parseAddress, suggestSenderId, wirelessActuators } from "./catalog.js";

const STRINGS = {
  title: "Teach in a wireless actuator",
  steps: ["Actuator", "Gateway & address", "Learn mode", "Test"],
  travel: "Travel time",
  finish: "Name & room",
  pickTitle: "Which actuator is it?",
  pickSearch: "Type name, e.g. FSR61NP, FUD61, FSB61",
  all: "All",
  platformLabels: { light: "Light", switch: "Switch", cover: "Cover", climate: "Heating", fan: "Fan" },
  noActuators: "No wireless actuator in the catalog matches.",
  gateway: "Gateway that switches it",
  gatewayHint: "Home Assistant sends with an address of this gateway: its base id + a free offset.",
  address: "Address of the actuator",
  addressHint: "Printed on the device, or shown in Live telegrams when the actuator reports its state "
    + "(press its button once). Format 05-12-9A-10.",
  heard: "Recently heard, not configured:",
  sender: "Home Assistant's sender for it",
  senderNone: "This gateway has no base id – choose another gateway or create the device manually.",
  addressInvalid: "Enter the address as four hex pairs, e.g. 05-12-9A-10.",
  addressTaken: (name) => `This address is configured already (${name}).`,
  learnTitle: "Put the actuator into learn mode",
  learnSteps: (hw) => [
    `Put the ${hw} into learn mode: turn its rotary switch to LRN, or press its learn button – see its manual.`,
    "The LED blinks.",
    "Then click “Send teach-in telegram”.",
  ],
  learnProfile: "Home Assistant sends the teach-in telegram of this profile:",
  send: "Send teach-in telegram",
  sendAgain: "Send again",
  ledHelp: "LED does not blink",
  ledHelpText: "Check the power supply and the rotary switch position. Some actuators have to be reset "
    + "first (see the manual: turn to CLR / press the button for 10 s). A used actuator keeps its "
    + "push buttons taught in before.",
  sent: (sender, eep) => `Teach-in telegram sent from ${sender} (${eep}).`,
  sentHint: "When the LED stopped blinking, the actuator stored the sender. Continue to test it.",
  created: (address) => `${address} was added to the configuration.`,
  testTitle: "Did it switch?",
  testHint: "Switch it from here and watch the actuator.",
  testNoEntity: "The entities of the new device are not loaded yet – wait a moment and press “Reload”.",
  reload: "Reload",
  climateTest: "A heating actuator reacts on the next set-point change – it cannot be switched from here.",
  yes: "Yes, it works",
  no: "No",
  noHelp: "Send the teach-in telegram again while the LED blinks. If it never blinks, the actuator "
    + "may need a reset first. A wireless actuator out of range does not react either – check "
    + "Reception or move the gateway.",
  backToLearn: "Back to learn mode",
  travelTitle: "Measure the travel time",
  travelIntro: "Home Assistant computes the position of the cover from its travel time. "
    + "Drive the cover fully down first, then measure up and down with the stopwatch.",
  travelDown: "Drive fully down",
  travelStartUp: "Start: drive up",
  travelStopTop: "Stop – it is at the top",
  travelStartDown: "Start: drive down",
  travelStopBottom: "Stop – it is at the bottom",
  travelResult: (up, down) => `Up ${up} s · down ${down} s – stored with the device.`,
  travelAgain: "Measure again",
  travelSkip: "Measure later",
  travelAlt: "Alternatively: the cover test of the Tests page measures several covers at once.",
  finishTitle: "Almost done",
  name: "Name",
  room: "Room",
  roomHint: "The Home Assistant areas – a new name creates a new room.",
  preview: "Preview on “My devices”",
  saveNext: "Save & add another",
  saveFinish: "Save & finish",
  manual: "Enter manually (expert)",
  next: "Continue",
  cancel: "Cancel",
  keep: (name) => `${name} was added already.\n\nKeep it in the configuration?\nOK = keep it, Cancel = remove it again.`,
  works: (hw) => `${hw} is taught in and works.`,
  manualOnly: "This actuator is taught in manually: put it into learn mode and switch it from Home "
    + "Assistant (next step) or press the taught-in push button – see its manual.",
};

const stepsFor = (product) => [
  ...STRINGS.steps,
  ...(product && product.platform === "cover" ? [STRINGS.travel] : []),
  STRINGS.finish,
];

const STEP = { product: 0, gateway: 1, learn: 2, test: 3 };
const isCover = (s) => (s.product || {}).platform === "cover";
const travelStep = (s) => (isCover(s) ? 4 : -1);
const finishStep = (s) => (isCover(s) ? 5 : 4);

function serviceFor(platform, command) {
  const map = {
    cover: { up: ["cover", "open_cover"], stop: ["cover", "stop_cover"], down: ["cover", "close_cover"] },
    light: { on: ["light", "turn_on"], off: ["light", "turn_off"] },
    switch: { on: ["switch", "turn_on"], off: ["switch", "turn_off"] },
    fan: { on: ["fan", "turn_on"], off: ["fan", "turn_off"] },
  };
  return (map[platform] || {})[command] || null;
}

/** Service call which works in Home Assistant and in the standalone runtime (as pages/home.js). */
async function callService(ctx, domain, service, entityId) {
  if (typeof (ctx.hass || {}).callService === "function") {
    await ctx.hass.callService(domain, service, { entity_id: entityId });
    return;
  }
  await ctx.api.call("eltako/entities/call", { entity_id: entityId, action: service, data: {} });
}

export const ACTUATOR_VIEW = {
  enter(w) {
    // the address chips: what was heard but is not configured (statistics of the shell)
    const ctx = w.ctx();
    if (!ctx.state.statistics) ctx.loadStatistics().then(() => w.s && w.s.step === STEP.gateway && w.render());
  },

  render(w) {
    const s = w.s;
    s.step = s.step || 0;
    if (s.step >= STEP.gateway && !s.product) s.step = 0;
    this._stopTimer(w);
    const views = [this.productStep, this.gatewayStep, this.learnStep, this.testStep];
    let body; let actions;
    if (s.step < 4 && s.step !== travelStep(s)) [body, actions] = views[s.step].call(this, w);
    else if (s.step === travelStep(s)) [body, actions] = this.travelStep(w);
    else [body, actions] = this.finishStep(w);
    const html = renderWizardFrame({
      title: s.step === finishStep(s) ? STRINGS.finishTitle : STRINGS.title,
      subtitle: s.product ? `${s.product.hw_type} · ${s.product.platformLabel}` : "",
      steps: stepsFor(s.product), current: s.step, back: s.step > 0 && s.step !== finishStep(s), body,
      note: s.step <= STEP.gateway
        ? `<button class="wz-link" data-wz-action="manual">${escapeHtml(STRINGS.manual)}</button>` : "",
      actions,
    });
    if (s.step === travelStep(s) && s.timer && s.timer.start) setTimeout(() => this._startTimer(w), 0);
    return html;
  },

  /* ------------------------------------------------------------------ steps */

  productStep(w) {
    const s = w.s;
    const all = wirelessActuators(w.s.catalog || []);
    const platforms = [...new Set(all.map((entry) => entry.platform))];
    const query = String(s.query || "").toLowerCase();
    const list = all.filter((entry) => (!s.platformFilter || entry.platform === s.platformFilter)
      && (!query || `${entry.hw_type} ${entry.description}`.toLowerCase().includes(query)));
    const body = `
      <div class="wz-section-label">${STRINGS.pickTitle}</div>
      <input class="wz-search" type="search" data-wz-field="query" placeholder="${escapeHtml(STRINGS.pickSearch)}"
             value="${escapeHtml(s.query || "")}" />
      <div class="wz-chips">
        <button class="wz-chip ${!s.platformFilter ? "active" : ""}" data-wz-action="platform" data-platform="">${STRINGS.all}</button>
        ${platforms.map((platform) => `<button class="wz-chip ${s.platformFilter === platform ? "active" : ""}"
          data-wz-action="platform" data-platform="${escapeHtml(platform)}">${escapeHtml(STRINGS.platformLabels[platform] || platform)}</button>`).join("")}
      </div>
      <div id="wz-actuators">${this.productList(list)}</div>`;
    return [body, `<button class="action" data-wz-action="close">${STRINGS.cancel}</button>`];
  },

  productList(list) {
    if (!list.length) return `<div class="hint">${STRINGS.noActuators}</div>`;
    return `<div class="wz-results" style="max-height:340px">${list.map((entry) => `
      <button class="wz-result" data-wz-action="product" data-value="${escapeHtml(entry.value)}"
              data-platform="${escapeHtml(entry.platform)}">
        <b>${escapeHtml(entry.hw_type)}</b><span>${escapeHtml(entry.description || "")}</span>
        <span class="mono">${escapeHtml(STRINGS.platformLabels[entry.platform] || entry.platform)} · ${escapeHtml(entry.sender_eep || "")}</span>
      </button>`).join("")}</div>`;
  },

  gatewayStep(w) {
    const s = w.s;
    const ctx = w.ctx();
    const gateways = w.gateways();
    if (s.gatewayId === undefined || s.gatewayId === null) {
      s.gatewayId = (gateways.find((gateway) => gateway.base_id) || gateways[0] || {}).id ?? null;
    }
    const gateway = gateways.find((entry) => entry.id === Number(s.gatewayId)) || {};
    const sender = s.address && parseAddress(s.address) !== null
      ? suggestSenderId(s.address, gateway.base_id, s.devices || []) : "";
    const heard = ((ctx.state.statistics || {}).unknown_devices || []).slice(0, 8);
    const body = `
      <div class="wz-two">
        <div style="display:flex;flex-direction:column;gap:14px">
          <div class="wz-field"><label for="wz-gateway">${STRINGS.gateway}</label>
            <select id="wz-gateway" data-wz-field="gatewayId">
              ${gateways.map((entry) => `<option value="${entry.id}" ${entry.id === Number(s.gatewayId) ? "selected" : ""}>
                ${escapeHtml(entry.name)}${entry.base_id ? ` · ${escapeHtml(entry.base_id)}` : ""}</option>`).join("")}
            </select><span class="hint">${STRINGS.gatewayHint}</span></div>
          <div class="wz-field"><label for="wz-address">${STRINGS.address}</label>
            <input id="wz-address" class="mono" data-wz-field="address" value="${escapeHtml(s.address || "")}"
                   placeholder="05-12-9A-10" autocomplete="off" />
            <span class="hint">${STRINGS.addressHint}</span></div>
          ${heard.length ? `<div class="wz-chips"><span class="hint">${STRINGS.heard}</span>
            ${heard.map((device) => `<button class="wz-chip mono" data-wz-action="heard"
              data-address="${escapeHtml(device.address)}">${escapeHtml(device.address)}</button>`).join("")}</div>` : ""}
          ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}
        </div>
        <div class="wz-panel" id="wz-sender-panel">${this.senderPanel(gateway, sender)}</div>
      </div>`;
    return [body, `<button class="action" data-wz-action="close">${STRINGS.cancel}</button>
      <button class="action primary" data-wz-action="to_learn">${STRINGS.next}</button>`];
  },

  senderPanel(gateway, sender) {
    if (!gateway.base_id) return `<span class="hint">${STRINGS.senderNone}</span>`;
    return `<div class="hint">${STRINGS.sender}</div>
      <div class="mono" style="font-size:1.1rem;margin-top:4px">${escapeHtml(sender || "–")}</div>
      <div class="hint mono">${escapeHtml(gateway.base_id)} + offset</div>`;
  },

  learnStep(w) {
    const s = w.s;
    const product = s.product;
    const steps = STRINGS.learnSteps(product.hw_type);
    const body = `
      <div class="wz-panel" style="display:flex;justify-content:space-between;gap:12px;align-items:center">
        <span>${STRINGS.learnProfile}</span>
        <span class="mono tag">${escapeHtml(product.gfvs_eep || product.sender_eep)}</span></div>
      <div><h3 style="margin:4px 0 8px;font-weight:500">${STRINGS.learnTitle}</h3>
        <ol>${steps.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ol></div>
      ${s.ledHelp ? `<div class="wz-panel warn">${escapeHtml(STRINGS.ledHelpText)}</div>` : ""}
      ${s.created ? `<div class="hint">${escapeHtml(STRINGS.created(s.address))}</div>` : ""}
      ${s.manualOnly ? `<div class="wz-panel warn">${escapeHtml(s.manualOnly)}</div>` : ""}
      ${s.teach ? `<div class="wz-panel ok">${escapeHtml(s.teach)}<br><small>${STRINGS.sentHint}</small></div>` : ""}
      ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}`;
    const actions = `
      <button class="action" data-wz-action="led_help">${STRINGS.ledHelp}</button>
      <button class="action ${s.teach ? "" : "primary"}" data-wz-action="send" ${s.working ? "disabled" : ""}>
        ${icon("mdi:access-point", "◉")} ${s.teach ? STRINGS.sendAgain : STRINGS.send}</button>
      ${s.teach || s.manualOnly ? `<button class="action primary" data-wz-action="to_test">${STRINGS.next}</button>` : ""}`;
    return [body, actions];
  },

  testStep(w) {
    const s = w.s;
    const platform = s.product.platform;
    const entity = (s.entityIds || []).find((id) => id.startsWith(`${platform}.`));
    let controls;
    if (platform === "climate") {
      controls = `<div class="hint">${STRINGS.climateTest}</div>`;
    } else if (!entity) {
      controls = `<div class="hint">${STRINGS.testNoEntity}</div>
        <div><button class="action" data-wz-action="reload_entities">${STRINGS.reload}</button></div>`;
    } else {
      const commands = platform === "cover" ? [["up", "Up"], ["stop", "Stop"], ["down", "Down"]] : [["on", "Turn on"], ["off", "Turn off"]];
      controls = `<div class="wz-chips">${commands.map(([command, label]) => `
        <button class="action" data-wz-action="command" data-command="${command}">${label}</button>`).join("")}
        <span class="hint mono">${escapeHtml(entity)}</span></div>`;
    }
    const body = `
      <h3 style="margin:0;font-weight:500">${STRINGS.testTitle}</h3>
      <div class="hint">${STRINGS.testHint}</div>
      ${controls}
      ${s.testFailed ? `<div class="wz-panel warn">${escapeHtml(STRINGS.noHelp)}</div>` : ""}
      ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}`;
    const actions = s.testFailed
      ? `<button class="action" data-wz-action="to_learn_again">${STRINGS.backToLearn}</button>
         <button class="action primary" data-wz-action="test_ok">${STRINGS.yes}</button>`
      : `<button class="action" data-wz-action="test_failed">${STRINGS.no}</button>
         <button class="action primary" data-wz-action="test_ok">${STRINGS.yes}</button>`;
    return [body, actions];
  },

  travelStep(w) {
    const s = w.s;
    const t = s.timer || { phase: "ready" };
    s.timer = t;
    const fmt = (value) => (value === undefined || value === null ? "–" : value.toFixed(1));
    const phaseButton = {
      ready: `<button class="action" data-wz-action="travel" data-phase="down_first">${STRINGS.travelDown}</button>
              <button class="action primary" data-wz-action="travel" data-phase="start_up">${STRINGS.travelStartUp}</button>`,
      up: `<button class="action primary" data-wz-action="travel" data-phase="stop_top">${STRINGS.travelStopTop}</button>`,
      top: `<button class="action primary" data-wz-action="travel" data-phase="start_down">${STRINGS.travelStartDown}</button>`,
      down: `<button class="action primary" data-wz-action="travel" data-phase="stop_bottom">${STRINGS.travelStopBottom}</button>`,
      done: `<button class="action" data-wz-action="travel" data-phase="again">${STRINGS.travelAgain}</button>`,
    }[t.phase];
    const body = `
      <h3 style="margin:0;font-weight:500">${STRINGS.travelTitle}</h3>
      <div class="hint">${STRINGS.travelIntro}</div>
      <div class="wz-big mono" id="wz-stopwatch">${t.start ? "0.0" : (t.phase === "done" ? "✓" : "0.0")} s</div>
      <div class="wz-chips">${phaseButton}</div>
      <table class="wz-table" style="max-width:320px"><tr><th>Up (time_opens)</th><td class="mono">${fmt(s.times && s.times.opens)} s</td></tr>
        <tr><th>Down (time_closes)</th><td class="mono">${fmt(s.times && s.times.closes)} s</td></tr></table>
      ${t.phase === "done" ? `<div class="wz-panel ok">${escapeHtml(STRINGS.travelResult(fmt(s.times.opens), fmt(s.times.closes)))}</div>` : ""}
      <div class="hint">${STRINGS.travelAlt}</div>
      ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}`;
    const actions = `<button class="action" data-wz-action="travel_skip">${STRINGS.travelSkip}</button>
      ${t.phase === "done" ? `<button class="action primary" data-wz-action="to_finish">${STRINGS.next}</button>` : ""}`;
    return [body, actions];
  },

  finishStep(w) {
    const s = w.s;
    const product = s.product;
    if (s.name === undefined) s.name = (s.created || {}).name || product.hw_type;
    if (s.area === undefined) s.area = (s.created || {}).area || "";
    const areas = ((w.s.form || {}).areas || []);
    const body = `
      <div class="wz-two">
        <div style="display:flex;flex-direction:column;gap:14px">
          <div class="wz-panel ok">✓ <b>${escapeHtml(STRINGS.works(product.hw_type))}</b>
            ${s.times && s.times.opens ? escapeHtml(` ${STRINGS.travelResult(s.times.opens.toFixed(1), (s.times.closes || 0).toFixed(1))}`) : ""}</div>
          <div class="wz-field"><label for="wz-name">${STRINGS.name}</label>
            <input id="wz-name" data-wz-field="name" value="${escapeHtml(s.name)}" /></div>
          <div class="wz-field"><label for="wz-room">${STRINGS.room}</label>
            <input id="wz-room" list="wz-areas" data-wz-field="area" value="${escapeHtml(s.area)}" />
            <datalist id="wz-areas">${areas.map((area) => `<option value="${escapeHtml(area)}"></option>`).join("")}</datalist>
            <span class="hint">${STRINGS.roomHint}</span></div>
          ${s.error ? `<div class="wz-panel error">${escapeHtml(s.error)}</div>` : ""}
        </div>
        <div><div class="hint" style="margin-bottom:6px">${STRINGS.preview}</div>
          <div class="wz-preview" id="wz-preview">${this.previewCard(s)}</div>
          <div class="hint mono" style="margin-top:8px">${escapeHtml(s.address)} · ${escapeHtml(product.eep)} · sender ${escapeHtml(s.senderId || "")}</div>
        </div>
      </div>`;
    return [body, `<button class="action" data-wz-action="save" data-next="1">${STRINGS.saveNext}</button>
      <button class="action primary" data-wz-action="save">${STRINGS.saveFinish}</button>`];
  },

  previewCard(s) {
    const product = s.product;
    const controls = product.platform === "cover" ? ["Up", "Stop", "Down"]
      : product.platform === "climate" ? ["−", "+"] : ["Turn on", "Turn off"];
    return `<div class="wz-preview-title"><span>${escapeHtml(s.name || product.hw_type)}</span><span class="tag">–</span></div>
      <small>${escapeHtml(product.hw_type)}${s.area ? ` · ${escapeHtml(s.area)}` : ""} · wireless</small>
      <div class="wz-chips" style="margin-top:10px">${controls.map((label) =>
        `<span class="action" style="pointer-events:none">${label}</span>`).join("")}</div>`;
  },

  /* ---------------------------------------------------------------- input */

  onField(w, name, value) {
    const s = w.s;
    s[name] = value;
    if (name === "query" && s.step === STEP.product) {
      const all = wirelessActuators(s.catalog || []);
      const query = String(value || "").toLowerCase();
      const list = all.filter((entry) => (!s.platformFilter || entry.platform === s.platformFilter)
        && (!query || `${entry.hw_type} ${entry.description}`.toLowerCase().includes(query)));
      const target = w.outlet().querySelector("#wz-actuators");
      if (target) target.innerHTML = this.productList(list);
    } else if ((name === "address" || name === "gatewayId") && s.step === STEP.gateway) {
      if (name === "gatewayId") s.gatewayId = Number(value);
      const gateway = w.gateways().find((entry) => entry.id === Number(s.gatewayId)) || {};
      const sender = parseAddress(s.address) !== null ? suggestSenderId(s.address, gateway.base_id, s.devices || []) : "";
      const panel = w.outlet().querySelector("#wz-sender-panel");
      if (panel) panel.innerHTML = this.senderPanel(gateway, sender);
    } else if ((name === "name" || name === "area") && s.step === finishStep(s)) {
      const preview = w.outlet().querySelector("#wz-preview");
      if (preview) preview.innerHTML = this.previewCard(s);
    }
  },

  /* ---------------------------------------------------------------- timer */

  _startTimer(w) {
    this._stopTimer(w);
    const s = w.s;
    if (!s || !s.timer || !s.timer.start) return;
    this._interval = setInterval(() => {
      const el = w.outlet().querySelector("#wz-stopwatch");
      if (!el || !w.s || !w.s.timer || !w.s.timer.start) { this._stopTimer(w); return; }
      el.textContent = `${((Date.now() - w.s.timer.start) / 1000).toFixed(1)} s`;
    }, 100);
  },

  _stopTimer() {
    if (this._interval) clearInterval(this._interval);
    this._interval = null;
  },

  async _command(w, command) {
    const s = w.s;
    const ctx = w.ctx();
    const entity = (s.entityIds || []).find((id) => id.startsWith(`${s.product.platform}.`));
    const service = serviceFor(s.product.platform, command);
    if (!entity || !service) throw new Error(STRINGS.testNoEntity);
    await callService(ctx, service[0], service[1], entity);
  },

  async _loadEntities(w) {
    const s = w.s;
    const ctx = w.ctx();
    const list = await ctx.api.call(WS.DEVICE_LIST);
    const address = String(s.address).toUpperCase();
    const device = ((list || {}).devices || []).find((entry) => String(entry.address).toUpperCase() === address
                                                              && entry.gateway_id === Number(s.gatewayId));
    s.entityIds = (device || {}).entity_ids || [];
    if (list) s.devices = list.devices;
    ctx.api.lastError = null;
  },

  /* ---------------------------------------------------------------- close */

  async beforeClose(w) {
    this._stopTimer(w);
    const s = w.s;
    if (!s.created || s.saved) return true;
    const ctx = w.ctx();
    if (!confirm(STRINGS.keep(`${s.product.hw_type} ${s.address}`))) {
      await ctx.api.call(WS.DEVICE_REMOVE, { gateway_id: Number(s.gatewayId), platform: s.product.platform,
                                             address: s.address });
      ctx.api.lastError = null;
    }
    return true;
  },

  /* -------------------------------------------------------------- actions */

  actions: {
    back(w) {
      const s = w.s;
      s.error = null;
      if (s.step === 0) { w.go("menu"); return; }
      // the device exists from the teach-in on: the address can no longer be changed here
      if (s.step === STEP.learn && s.created) { w.render(); return; }
      s.step -= 1;
      w.render();
    },
    manual(w) {
      const s = w.s;
      w.go("manual", { address: s.address || "", gatewayId: s.gatewayId,
                        platform: s.product?.platform,
                        selected: s.product || null,
                        values: s.product ? { id: s.address || "", eep: s.product.eep,
                                              name: s.product.hw_type } : {} });
    },
    platform(w, el) { w.s.platformFilter = el.dataset.platform || null; w.render(); },
    product(w, el) {
      const entry = wirelessActuators(w.s.catalog || [])
        .find((item) => item.value === el.dataset.value && item.platform === el.dataset.platform);
      if (!entry) return;
      w.s.product = entry; w.s.step = STEP.gateway; w.render();
      ACTUATOR_VIEW.enter(w);
    },
    heard(w, el) { w.s.address = el.dataset.address; w.render(); },
    to_learn(w) {
      const s = w.s;
      s.address = String(s.address || "").trim().toUpperCase();
      if (parseAddress(s.address) === null) { s.error = STRINGS.addressInvalid; w.render(); return; }
      const taken = (s.devices || []).find((device) => String(device.address).toUpperCase() === s.address
                                                      && device.gateway_id === Number(s.gatewayId));
      if (taken && !s.created) { s.error = STRINGS.addressTaken(taken.name || taken.address); w.render(); return; }
      const gateway = w.gateways().find((entry) => entry.id === Number(s.gatewayId)) || {};
      s.senderId = suggestSenderId(s.address, gateway.base_id, s.devices || []);
      if (!s.senderId) { s.error = STRINGS.senderNone; w.render(); return; }
      s.error = null; s.step = STEP.learn; w.render();
    },
    led_help(w) { w.s.ledHelp = !w.s.ledHelp; w.render(); },
    async send(w) {
      const s = w.s;
      const ctx = w.ctx();
      s.working = true; s.error = null; w.render();
      try {
        if (!s.created) {
          const device = { id: s.address, eep: s.product.eep, name: s.product.hw_type,
                           sender: { id: s.senderId, eep: s.product.sender_eep } };
          if (s.product.gfvs_eep) device.gfvs_eep = s.product.gfvs_eep;
          const added = await ctx.api.call(WS.DEVICE_ADD, { gateway_id: Number(s.gatewayId),
                                                            platform: s.product.platform, device });
          if (!added) throw new Error((ctx.api.lastError || {}).message || "The device could not be added.");
          s.created = added.device || device;
          s.changed = true;
        }
        const result = await ctx.api.call(WS.DEVICE_TEACH_IN, { gateway_id: Number(s.gatewayId), address: s.address });
        if (!result) throw new Error((ctx.api.lastError || {}).message || "The teach-in telegram could not be sent.");
        // "written" = telegram sent; "unsupported" = the profile has no teach-in telegram
        // (spec §5.4: such products are "manual teach-in only")
        const unsupported = (result.results || []).find((entry) => entry.result === "unsupported");
        if (unsupported) {
          s.manualOnly = `${unsupported.message || ""} ${STRINGS.manualOnly}`.trim();
          s.teach = null;
          s.working = false;
          w.render();
          return;
        }
        const first = (result.results || [])[0] || {};
        s.teach = STRINGS.sent(first.sender_id || result.sender_id || s.senderId,
                               first.teach_in_eep || first.eep || s.product.sender_eep);
      } catch (err) {
        s.error = String(err && err.message ? err.message : err);
      }
      ctx.api.lastError = null;
      s.working = false;
      w.render();
    },
    async to_test(w) { w.s.step = STEP.test; w.s.error = null; await ACTUATOR_VIEW._loadEntities(w); w.render(); },
    async reload_entities(w) { await ACTUATOR_VIEW._loadEntities(w); w.render(); },
    async command(w, el) {
      try { await ACTUATOR_VIEW._command(w, el.dataset.command); w.s.error = null; }
      catch (err) { w.s.error = String(err && err.message ? err.message : err); }
      w.render();
    },
    test_failed(w) { w.s.testFailed = true; w.render(); },
    to_learn_again(w) { w.s.testFailed = false; w.s.step = STEP.learn; w.s.teach = null; w.render(); },
    test_ok(w) { const s = w.s; s.error = null; s.step = isCover(s) ? travelStep(s) : finishStep(s); w.render(); },
    async travel(w, el) {
      const s = w.s;
      const t = s.timer;
      s.times = s.times || {};
      const phase = el.dataset.phase;
      try {
        if (phase === "down_first") { await ACTUATOR_VIEW._command(w, "down"); }
        else if (phase === "start_up") { await ACTUATOR_VIEW._command(w, "up"); t.start = Date.now(); t.phase = "up"; }
        else if (phase === "stop_top") {
          s.times.opens = Math.round((Date.now() - t.start) / 100) / 10; t.start = null; t.phase = "top";
          await ACTUATOR_VIEW._command(w, "stop");
        } else if (phase === "start_down") { await ACTUATOR_VIEW._command(w, "down"); t.start = Date.now(); t.phase = "down"; }
        else if (phase === "stop_bottom") {
          s.times.closes = Math.round((Date.now() - t.start) / 100) / 10; t.start = null; t.phase = "done";
          await ACTUATOR_VIEW._command(w, "stop");
        } else if (phase === "again") { s.times = {}; s.timer = { phase: "ready" }; }
        s.error = null;
      } catch (err) {
        s.error = String(err && err.message ? err.message : err);
      }
      w.render();
    },
    travel_skip(w) { const s = w.s; s.times = null; s.timer = null; s.step = finishStep(s); w.render(); },
    to_finish(w) { w.s.step = finishStep(w.s); w.render(); },
    async save(w, el) {
      const s = w.s;
      const ctx = w.ctx();
      const device = { ...(s.created || {}), name: String(s.name || "").trim() || s.product.hw_type };
      const area = String(s.area || "").trim();
      if (area) device.area = area; else delete device.area;
      if (s.times && s.times.opens) device.time_opens = s.times.opens;
      if (s.times && s.times.closes) device.time_closes = s.times.closes;
      const saved = await ctx.api.call(WS.DEVICE_UPDATE, { gateway_id: Number(s.gatewayId), platform: s.product.platform,
                                                           address: s.address, device });
      if (!saved) {
        s.error = (ctx.api.lastError || {}).message || "Could not save the device.";
        ctx.api.lastError = null; w.render(); return;
      }
      s.saved = true;
      if (el.dataset.next) {
        // "Add another": same gateway, next actuator
        const gatewayId = s.gatewayId;
        const devices = [...(s.devices || []), { address: s.address, gateway_id: Number(gatewayId),
                                                 sender: { id: s.senderId } }];
        w.go("actuator", { step: 0, gatewayId, devices, changed: true });
        return;
      }
      await w.close();
    },
  },
};
