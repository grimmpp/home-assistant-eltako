/**
 * Device configuration: shows all devices of all gateways - those declared in
 * configuration.yaml and those created here - and allows to add, edit and remove the
 * latter. The form fields are delivered by the backend (eltako/devices/form).
 */

import { activityOf } from "../lib/activity.js";
import { WS } from "../lib/api.js";
import { BUS_SCAN_STYLES, applyBusScans, bindBusCancel, renderBusCancel,
         renderBusScans } from "../lib/bus_scan.js";
import { DETAILS_STYLES, bindDetails, bindModal, deviceDetails,
         openInHomeAssistant, renderDetails, renderGatewayDetails, unknownDetails,
         renderModal } from "../lib/details.js";
import { FORM_STYLES, MIXED_VALUE, readFields, renderFields } from "../lib/form.js";
import { SENDER_PICKER_STYLES, bindSenderPickers, describeAssignResult, gatewayOption,
         isBusGatewayType, renderSenderPicker } from "../lib/sender_gateway.js";
import { card, escapeHtml, formatDateTime, formatNumber, icon, matchesFilter,
         sortRows } from "../lib/utils.js";

// TODO type check: add /** @type {import("../types.js").Page} */ once the dom casts are in
export const page = {
  id: "devices",
  title: "Devices",
  subtitle: "All configured devices - from configuration.yaml and from this web ui",
  icon: "mdi:format-list-bulleted",
  glyph: "▤",
  styles: FORM_STYLES + BUS_SCAN_STYLES + DETAILS_STYLES + `
    /* one sender per line: an actuator can carry a dozen, and as a row of chips that is a
       wall of text in which nobody finds the one address they are looking for */
    td.taught-in { min-width: 230px; }
    .taught-list { display: flex; flex-direction: column; gap: 1px; }
    .taught-entry { display: flex; align-items: center; gap: 8px; font-size: .72rem;
                    padding: 1px 4px; border-radius: 4px; background: var(--eltako-tint); }
    .taught-entry + .taught-entry { margin-top: 1px; }
    /* the addresses under each other, so they can be compared by eye */
    .taught-entry .taught-address { flex: 0 0 auto; }
    .taught-entry .taught-owner { flex: 1 1 auto; overflow: hidden; text-overflow: ellipsis;
                                  white-space: nowrap; font-weight: 500; }
    /* The delete button is quiet, not hidden: twelve loud buttons would be the first thing
       the eye finds in this table, and deleting is not what one comes here for. Hiding it
       until hover would take it away from every touch device instead. */
    .taught-entry .action.tiny { flex: 0 0 auto; margin-left: auto; opacity: .35; }
    .taught-entry:hover .action.tiny, .taught-entry:focus-within .action.tiny { opacity: 1; }
    .taught-entry.foreign { background: transparent; border: 1px dashed var(--eltako-border); }
    .action.tiny { padding: 0 5px; font-size: .7rem; line-height: 1.5; }

    .programmed { display: flex; flex-wrap: wrap; align-items: center; gap: 6px;
                  margin: 6px 0 2px; font-size: .76rem; }
    .programmed .programmed-label { color: var(--eltako-muted); }

    .program-gateway { display: inline-flex; align-items: center; gap: 6px; font-size: .76rem;
                       font-weight: 400; color: var(--eltako-muted); }
    .program-gateway select { font-size: .76rem; }
    .field-mixed input, .field-mixed select { border-style: dashed; }
    .multi-device-list { display: flex; flex-direction: column; gap: 4px; max-height: 50vh;
                         overflow: auto; margin: 8px 0; }
    .multi-device-row { display: flex; align-items: center; gap: 8px; padding: 6px 8px;
                         border: 1px solid var(--eltako-border); border-radius: 6px; }
    .multi-device-row small { color: var(--eltako-muted); margin-left: auto; }
    .multi-device-meta { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 2px;
                         color: var(--eltako-muted); font-size: .8rem; }
    .bus-group-content[hidden] { display: none; }
    .bus-group-toggle { margin-left: 6px; }

  ` + SENDER_PICKER_STYLES,
  refreshMs: 15000,

  isEditing(ctx) {
    return !!ctx.state.unknownDetails;
  },

  async load(ctx) {
    const [form, list, bus] = await Promise.all([
      ctx.state.deviceForm ? Promise.resolve(ctx.state.deviceForm) : ctx.api.call(WS.DEVICE_FORM),
      ctx.api.call(WS.DEVICE_LIST),
      ctx.api.call(WS.BUS_MEMBERS),
      ctx.loadIntegrationInfo(),
      // addresses which send but are not configured - shown as their own block below
      ctx.loadStatistics(),
    ]);
    if (form) ctx.state.deviceForm = form;
    if (list) ctx.state.configuredDevices = list.devices || [];
    if (bus) ctx.state.busMembers = bus;

    // a device which was picked up on the 'unknown devices' page opens the form directly
    if (ctx.state.pendingNewDevice && !ctx.state.editor) {
      const pending = ctx.state.pendingNewDevice;
      ctx.state.pendingNewDevice = null;
      ctx.state.editor = {
        mode: "add",
        platform: pending.platform || "binary_sensor",
        gatewayId: pending.gatewayId !== undefined && pending.gatewayId !== null
          ? pending.gatewayId : this._defaultGatewayId(ctx),
        deviceType: pending.name && pending.eep ? `${pending.name}|${pending.eep}` : null,
        values: { id: pending.address, eep: pending.eep || "", name: pending.name || "" },
        error: null,
      };
    }
  },

  renderToolbar(ctx) {
    return `
      <input id="filter" type="search" placeholder="Filter address, name, EEP, platform&hellip;"
             value="${escapeHtml(ctx.state.configFilter)}" />
      <label class="check"><input id="only-silent" type="checkbox" ${ctx.state.onlySilent ? "checked" : ""}/>
             only never reported</label>
      <span class="spacer"></span>
      <button id="import-config" class="action"
              title="Import gateways and devices from an EnOcean Device Manager project (.eodm), a PCT14 export (.xml) or an eltako yaml">
        Import&hellip;</button>
      <input id="import-file" type="file" multiple accept=".eodm,.xml,.yaml,.yml,.txt" style="display:none" />
      <button id="export-config" class="action"
              title="Export the complete effective Eltako configuration as YAML">
        Export YAML</button>
      <button id="remove-all-config" class="action danger"
              title="Remove all devices and gateways created in this web UI">
        Remove all devices &amp; gateways</button>
      <button id="add-device" class="action primary">+ Add devices</button>`;
  },

  async _removeAllConfiguration(ctx) {
    if (!confirm("Remove all devices and gateways created in this web UI?\n\n"
                 + "Entries declared in configuration.yaml will not be changed.")) return;

    const backup = confirm("Save a YAML backup of the current effective configuration first?");
    if (backup) {
      const exported = await ctx.api.call(WS.CONFIG_EXPORT);
      if (!exported) {
        alert(`Backup failed:\n${(ctx.api.lastError || {}).message || "unknown error"}`);
        return;
      }
      const blob = new Blob([exported.content], { type: "application/yaml;charset=utf-8" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = exported.filename || "eltako-backup.yaml";
      link.click();
      URL.revokeObjectURL(link.href);
    }

    const result = await ctx.api.call(WS.CONFIG_REMOVE_ALL);
    if (!result) {
      alert(`Removal failed:\n${(ctx.api.lastError || {}).message || "unknown error"}`);
      return;
    }
    alert(`Removed ${result.removed_devices} device(s) and ${result.removed_gateways.length} gateway(s).\n\n`
          + "configuration.yaml was left unchanged.");
    await this.load(ctx);
    ctx.requestRender();
  },

  async _importConfigFile(ctx, file) {
    const content = await file.text();

    const preview = await ctx.api.call(WS.CONFIG_IMPORT, { content, dry_run: true });
    if (!preview) {
      alert(`Cannot read '${file.name}':\n${(ctx.api.lastError || {}).message || "unknown error"}`);
      return;
    }

    const lines = preview.gateways.map((gateway) =>
      `- ${gateway.name || gateway.device_type} (${gateway.device_type}, base id ${gateway.base_id})` +
      `${gateway.already_configured ? " - ALREADY CONFIGURED, will be skipped" : `: ${gateway.device_count} devices`}`);
    const warnings = preview.warnings.length
      ? `\n\nNotes:\n${preview.warnings.map((warning) => `- ${warning}`).join("\n")}` : "";
    if (!confirm(`Import from '${file.name}' (${preview.format}):\n\n${lines.join("\n")}${warnings}\n\nProceed?`)) {
      return;
    }

    const result = await ctx.api.call(WS.CONFIG_IMPORT, { content, dry_run: false });
    if (!result) {
      alert(`Import failed:\n${(ctx.api.lastError || {}).message || "unknown error"}`);
      return;
    }
    const resultWarnings = result.warnings.length
      ? `\n\nNotes:\n${result.warnings.map((warning) => `- ${warning}`).join("\n")}` : "";
    alert(`Imported ${result.created_gateways} gateway(s), ${result.created_devices} device(s) and `
          + `${result.imported_unknown || 0} unknown device(s).` +
          `${resultWarnings}`);
    await this.load(ctx);
    ctx.requestRender();
  },

  async _importConfigFiles(ctx, files) {
    const selected = Array.from(files || []);
    if (selected.length < 2) {
      if (selected[0]) await this._importConfigFile(ctx, selected[0]);
      return;
    }

    const previews = [];
    for (const file of selected) {
      const content = await file.text();
      const preview = await ctx.api.call(WS.CONFIG_IMPORT, { content, dry_run: true });
      if (!preview) {
        alert(`Cannot read '${file.name}':\n${(ctx.api.lastError || {}).message || "unknown error"}`);
        return;
      }
      previews.push({ file, content, preview });
    }

    const lines = previews.flatMap(({ file, preview }) => [
      `${file.name} (${preview.format})`,
      ...preview.gateways.map((gateway) =>
        `  - ${gateway.name || gateway.device_type} (${gateway.device_type}, base id ${gateway.base_id})` +
        `${gateway.already_configured ? " - ALREADY CONFIGURED, will be skipped" : `: ${gateway.device_count} devices`}`),
    ]);
    const warnings = previews.flatMap(({ file, preview }) =>
      (preview.warnings || []).map((warning) => `${file.name}: ${warning}`));
    const warningText = warnings.length ? `\n\nNotes:\n${warnings.map((warning) => `- ${warning}`).join("\n")}` : "";
    if (!confirm(`Import ${previews.length} configuration files?\n\n${lines.join("\n")}${warningText}\n\nProceed?`)) {
      return;
    }

    const totals = { created_gateways: 0, created_devices: 0, imported_unknown: 0 };
    const resultWarnings = [];
    for (const { file, content } of previews) {
      const result = await ctx.api.call(WS.CONFIG_IMPORT, { content, dry_run: false });
      if (!result) {
        alert(`Import failed for '${file.name}':\n${(ctx.api.lastError || {}).message || "unknown error"}`);
        return;
      }
      totals.created_gateways += result.created_gateways || 0;
      totals.created_devices += result.created_devices || 0;
      totals.imported_unknown += result.imported_unknown || 0;
      resultWarnings.push(...(result.warnings || []).map((warning) => `${file.name}: ${warning}`));
    }
    const resultWarningText = resultWarnings.length
      ? `\n\nNotes:\n${resultWarnings.map((warning) => `- ${warning}`).join("\n")}` : "";
    alert(`Imported ${totals.created_gateways} gateway(s), ${totals.created_devices} device(s) and `
          + `${totals.imported_unknown} unknown device(s).${resultWarningText}`);
    await this.load(ctx);
    ctx.requestRender();
  },

  async _exportConfiguration(ctx) {
    const exported = await ctx.api.call(WS.CONFIG_EXPORT);
    if (!exported) {
      alert(`Export failed:\n${(ctx.api.lastError || {}).message || "unknown error"}`);
      return;
    }
    const blob = new Blob([exported.content], { type: "application/yaml;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = exported.filename || "eltako-backup.yaml";
    link.click();
    URL.revokeObjectURL(link.href);
  },

  bindToolbar(ctx, root) {
    root.getElementById("filter").addEventListener("input", (event) => {
      ctx.state.configFilter = event.target.value;
      ctx.requestContentRender(true);
    });
    root.getElementById("only-silent").addEventListener("change", (event) => {
      ctx.state.onlySilent = event.target.checked;
      ctx.requestContentRender(true);
    });
    root.getElementById("add-device").addEventListener("click", () => ctx.openAdd({}));
    const importFile = root.getElementById("import-file");
    root.getElementById("import-config").addEventListener("click", () => importFile.click());
    importFile.addEventListener("change", async () => {
      const files = Array.from(importFile.files || []);
      importFile.value = "";      // allow importing the same file again
      if (files && files.length) await this._importConfigFiles(ctx, files);
    });
    root.getElementById("export-config").addEventListener("click", () =>
      this._exportConfiguration(ctx));
    root.getElementById("remove-all-config").addEventListener("click", () =>
      this._removeAllConfiguration(ctx));
  },

  render(ctx) {
    this._typeContext = ctx;
    const all = ctx.state.configuredDevices || [];
    const devices = this._sorted(ctx, this._filtered(ctx));
    // which gateway may switch which actuator - read once, used by every row (_deviceRow)
    this._senderGateways = ((ctx.state.integrationInfo || {}).gateways || []);
    const fromUi = all.filter((d) => d.source === "ui").length;
    const neverSeen = all.filter((d) => !activityOf(d)).length;
    const activeToday = all.filter((d) => {
      const activity = activityOf(d);
      return activity && activity.silent_since_seconds !== null && activity.silent_since_seconds < 86400;
    }).length;

    // "Devices" counts the configured sensors and actuators - the same number as My devices.
    // The gateways are devices of their own in the hierarchy below and have their own tile.
    const gateways = ((ctx.state.integrationInfo || {}).gateways || []);
    const unknown = ((ctx.state.statistics || {}).unknown_devices || []).length;

    return `
      ${this._renderEditor(ctx)}
      ${this._renderMemoryPanel(ctx)}
      ${this._renderDetails(ctx)}
      ${this._renderUnknownDetails(ctx)}
      <div class="cards">
        ${card("Devices", all.length, "", "sensors and actuators, gateways not counted")}
        ${card("Gateways", gateways.length, gateways.length ? "" : "warn")}
        ${card("Reported today", activeToday, activeToday ? "good" : "")}
        ${card("Never reported", neverSeen, neverSeen ? "warn" : "",
               neverSeen ? "possibly wrong address or EEP" : "")}
        ${card("Not configured yet", unknown, unknown ? "warn" : "",
               unknown ? "see 'Unknown devices' below" : "")}
        ${card("From configuration.yaml", all.filter((d) => d.source === "yaml").length)}
        ${card("Created in the web ui", fromUi)}
      </div>
      ${neverSeen ? `
        <div class="notice warn">
          <h3>${neverSeen} configured device${neverSeen === 1 ? " has" : "s have"} never reported</h3>
          <p>Either the device did not send anything yet (battery devices can take a while, actuators
            only answer on a status change), or the entry does not match: wrong address, wrong gateway
            or a device which does not exist anymore. The counters below are persisted, so they also
            survive a restart of Home Assistant.</p>
        </div>` : ""}
      ${this._renderHierarchy(ctx, devices)}

      ${/* what exists but is not configured yet belongs below everything which is configured */ ""}
      ${this._renderUnknownSection(ctx)}

      <div class="footnote">Devices of <code>configuration.yaml</code> cannot be edited here - they are
        version controlled and always win over devices of the web ui. Changes made here take effect
        immediately, the gateway is reloaded automatically.</div>`;
  },

  /**
   * A telegram arrived: let the row of that device flash blue. The shell calls this for every
   * telegram of the live stream, also while another page is open (then root has no rows).
   */
  onTelegram(ctx, telegram) {
    const root = ctx.root;
    if (!root) return;

    const candidates = [telegram.address, telegram.local_address].filter(Boolean);
    if (!candidates.length) return;

    const rows = new Set();
    for (const address of candidates) {
      const escaped = String(address).replace(/"/g, "");
      for (const attribute of ["data-address", "data-external", "data-sender"]) {
        root.querySelectorAll(`tr[${attribute}="${escaped}"]`).forEach((row) => rows.add(row));
      }
    }

    for (const row of rows) {
      // remove and re-add so that the animation restarts on the next telegram
      row.classList.remove("telegram-flash");
      void row.offsetWidth;
      row.classList.add("telegram-flash");
      clearTimeout(row._flashTimer);
      row._flashTimer = setTimeout(() => row.classList.remove("telegram-flash"), 1400);
    }
  },

  _renderActivity(device) {
    const activity = activityOf(device);
    if (!activity) {
      return `<span class="tag unknown">never</span>`;
    }
    const viaSender = !device.activity && device.sender_activity;
    return `
      ${formatNumber(activity.count)}
      ${activity.telegrams_per_day !== null && activity.telegrams_per_day !== undefined
        ? `<span class="hint">${formatNumber(activity.telegrams_per_day)} / day</span>` : ""}
      ${viaSender ? `<span class="hint">via sender</span>` : ""}`;
  },

  _renderLastSeen(device) {
    const activity = activityOf(device);
    if (!activity || !activity.last_seen) return "-";
    const silent = activity.silent_since_seconds;
    const label = silent === null || silent === undefined ? formatDateTime(activity.last_seen)
      : silent < 90 ? "just now"
      : silent < 3600 ? `${Math.round(silent / 60)} min ago`
      : silent < 86400 ? `${Math.round(silent / 3600)} h ago`
      : `${Math.round(silent / 86400)} d ago`;
    const stale = silent !== null && silent !== undefined && silent > 7 * 86400;
    return `<span class="${stale ? "stale" : ""}" title="${escapeHtml(formatDateTime(activity.last_seen))}">${label}</span>
      ${activity.seen_in_this_session ? "" : `<span class="hint">not in this session</span>`}`;
  },

  /** Identify an unknown address directly from the Devices page using the shared popup. */
  _renderUnknownDetails(ctx) {
    const address = ctx.state.unknownDetails;
    if (!address) return "";
    const same = (value) => String(value || "").toUpperCase() === String(address).toUpperCase();
    const entry = ((ctx.state.statistics || {}).unknown_devices || []).find((device) => same(device.address));
    if (!entry) return "";
    const best = entry.suggested || {};
    const parts = unknownDetails(entry, null, {
      firstSeen: entry.first_seen ? formatDateTime(entry.first_seen) : null,
      lastSeen: entry.last_seen ? formatDateTime(entry.last_seen) : null,
    });
    return renderDetails(parts, icon, `
      ${best.eep ? `<button class="action primary" data-add-candidate="${escapeHtml([
        address, best.eep, best.platform || "sensor", best.hw_type || "",
      ].join("|"))}">+ Add device</button>` : ""}`);
  },

  /** Sorting incl. the columns which come from the activity (telegram count, last reported). */
  _sortValue(device, column) {
    const activity = activityOf(device);
    if (column === "count") return activity ? activity.count : -1;
    if (column === "last_seen") {
      if (!activity || !activity.last_seen) return 0;
      const parsed = Date.parse(activity.last_seen);
      return isNaN(parsed) ? 0 : parsed;
    }
    if (column === "sender") return (device.sender || {}).id || "";
    return device[column];
  },

  _sorted(ctx, devices) {
    const column = ctx.state.configSort || "address";
    const factor = ctx.state.configSortDescending ? -1 : 1;
    return devices.slice().sort((a, b) => {
      const left = this._sortValue(a, column);
      const right = this._sortValue(b, column);
      if (left === right) return String(a.address).localeCompare(String(b.address));
      if (left === null || left === undefined) return 1;
      if (right === null || right === undefined) return -1;
      if (typeof left === "number" && typeof right === "number") return (left - right) * factor;
      return String(left).localeCompare(String(right)) * factor;
    });
  },

  TABLE_HEAD: `
    <th>Address</th><th>Name</th><th>Platform</th><th>EEP</th><th>Sender</th>
    <th>Taught in</th>
    <th>Area</th><th>Gateway</th><th class="num">Telegrams</th><th>Last reported</th>
    <th>Source</th><th></th>`,

  // own head for the unknown block: it shows candidates instead of a configuration
  UNKNOWN_TABLE_HEAD: `
    <th>Address</th><th>Telegrams seen</th><th colspan="2">Possible EEPs</th>
    <th colspan="3">Possible devices</th><th>Gateway</th><th class="num">Count</th>
    <th>Last seen</th><th>Source</th><th></th>`,

  _deviceRow(device, indent = false, senderBadge = "") {
    return `
      <tr class="${activityOf(device) ? "" : "unknown-row"} ${indent ? "channel-row" : ""} ${
            device.simulated ? "simulated-row" : ""}"
          data-address="${escapeHtml(device.address)}"
          data-external="${escapeHtml(device.external_address || "")}"
          data-sender="${escapeHtml((device.sender || {}).id || "")}">
        <td class="mono">${indent ? '<span class="tree">└</span>' : ""}${escapeHtml(device.address)}
          ${device.external_address && device.external_address !== device.address
            ? `<span class="hint">extern ${escapeHtml(device.external_address)}</span>` : ""}</td>
        <td>${escapeHtml(device.name || "")}
          ${device.simulated ? `<span class="tag simulated" title="No hardware: this device is simulated (see the simulation page)">simulated</span>` : ""}</td>
        <td>${escapeHtml(device.platform)}</td>
        <td class="mono">${escapeHtml(device.eep || "-")}</td>
        <td class="mono">${device.sender ? escapeHtml(device.sender.id || "") : "-"} ${senderBadge}
          ${device.sender && device.sender.eep ? `<span class="hint">${escapeHtml(device.sender.eep)}</span>` : ""}
          ${renderSenderPicker(device, this._senderGateways, { label: "switched by" })}</td>
        <td class="taught-in">${this._renderTaughtIn(device)}</td>
        <td>${escapeHtml(device.area || "-")}</td>
        <td>${escapeHtml(device.gateway_name || device.gateway_id)}</td>
        <td class="num">${this._renderActivity(device)}</td>
        <td>${this._renderLastSeen(device)}</td>
        <td><span class="tag ${device.source === "ui" ? "source-ui" : "source-yaml"}">${device.source === "ui" ? "web ui" : "yaml"}</span></td>
        <td class="actions">
          <button class="action small" data-device-details="${escapeHtml(device.platform)}|${escapeHtml(device.address)}|${device.gateway_id}"
            title="Everything about this device in one place">details</button>
          ${device.editable ? `
            <button class="action small" data-edit="${escapeHtml(device.platform)}|${escapeHtml(device.address)}|${device.gateway_id}">edit</button>
            <button class="action small" data-edit-type="${escapeHtml(this._deviceTypeKey(device))}"
              title="Edit all instances of this device type">edit type</button>
            <button type="button" class="action small danger" data-remove="${escapeHtml(device.platform)}|${escapeHtml(device.address)}|${device.gateway_id}">delete</button>`
            : `<span class="hint">edit in yaml</span>`}
        </td>
      </tr>`;
  },

  /**
   * Who may switch this actuator: every sender in its memory, named by the gateway it belongs
   * to, each with the address which is really written in there.
   *
   * This is the column which answers "why does this light react to that switch" - and the
   * reverse, "why does it not react to Home Assistant". A sender which belongs to no
   * configured gateway is not an error: a wall switch taught in with the PCT14 lives in the
   * same memory, and it is named as what it is instead of being hidden.
   */
  _renderTaughtIn(device) {
    const entries = (this._taughtIn || new Map()).get(String(device.address).toUpperCase());
    if (!entries) return `<span class="hint">not read</span>`;
    if (!entries.length) return `<span class="hint">empty</span>`;

    return `<div class="taught-list">${entries.map((entry) => `
      <span class="taught-entry ${entry.gateway ? "" : "foreign"}"
        title="${escapeHtml(`${entry.gateway
          ? `Sender of ${entry.gateway}`
          : "Not a sender of a configured gateway - e.g. a switch taught in with the PCT14"}`
          + (entry.memory_line === undefined || entry.memory_line === null
             ? "" : `, memory line ${entry.memory_line}`))}">
        <span class="mono taught-address">${escapeHtml(entry.sensor_id)}</span>
        <span class="taught-owner">${entry.gateway ? escapeHtml(entry.gateway)
          : `<span class="hint">${escapeHtml(entry.key_function_name || "other")}</span>`}</span>
        ${/* an entry whose memory line is unknown cannot be addressed, so it is shown but not
              offered for deletion - deleting the wrong line is a device which stops reacting */
          entry.memory_line === undefined || entry.memory_line === null ? "" : `
        <button class="action tiny danger" title="Remove this sender from the memory of the actuator"
          data-delete-memory="${escapeHtml(entry.gateway_id)}|${escapeHtml(entry.owner)}|${escapeHtml(entry.memory_line)}|${escapeHtml(entry.sensor_id)}">&times;</button>`}
      </span>`).join("")}</div>`;
  },

  /**
   * address -> the senders in its memory, each with the gateway it belongs to.
   *
   * Built once per render out of the bus members: a sender which starts with the local offset
   * belongs to Home Assistant on this bus, one inside the base id range of a gateway belongs
   * to that gateway, everything else is somebody else's (a wall switch, an old gateway).
   */
  _buildTaughtInIndex(ctx) {
    const bus = ctx.state.busMembers || {};
    const gateways = (ctx.state.integrationInfo || {}).gateways || [];
    const index = new Map();
    const local = (position) =>
      `00-00-00-${Number(position).toString(16).toUpperCase().padStart(2, "0")}`;

    const members = bus.members || [];
    const memberAt = (gatewayId, position) => members.find((entry) =>
      String(entry.gateway_id) === String(gatewayId) && entry.bus_address === position);

    // 1. every position whose memory was read starts with an empty list. A multi channel
    //    device has ONE memory, at its first position - so the channels behind it are covered
    //    by the memory of their owner, and a channel without a sender has to say "empty"
    //    instead of "not read". Those are different answers.
    for (const member of members) {
      const owner = memberAt(member.gateway_id, member.parent_bus_address ?? member.bus_address)
        || member;
      if (owner.memory_rows_read) index.set(local(member.bus_address), []);
    }

    // 2. and now the senders onto the address of the channel they really belong to.
    //    `target_address` is that address: the eltakobus library resolves the channel bitmask
    //    of a memory line into one entry per channel (owner address + channel offset), so a
    //    sender which switches channel 2 of an FSR14-4x belongs to the row of channel 2 - not
    //    to the row of the device, where all four channels would pile up.
    for (const member of members) {
      for (const sensor of member.taught_in || []) {
        const address = String(sensor.target_address || local(member.bus_address)).toUpperCase();
        const sensorId = String(sensor.sensor_id || "").toUpperCase();
        const prefix = sensorId.slice(0, 8);
        const owner = gateways.find((gateway) => gateway.base_id
          && String(gateway.base_id).toUpperCase().slice(0, 8) === prefix);
        if (!index.has(address)) index.set(address, []);
        index.get(address).push({
          sensor_id: sensorId,
          memory_line: sensor.memory_line,
          channel: sensor.channel,
          key_function_name: sensor.key_function_name,
          // the memory line lives in the device which answered the discovery, which is the
          // member this entry was read from - not in the channel it switches
          owner: member.bus_address,
          gateway_id: member.gateway_id,
          gateway: sensorId.startsWith("00-00-B0")
            ? "Home Assistant (this bus)"
            : (owner ? owner.name : null),
        });
      }
    }
    this._taughtIn = index;
  },

  /**
   * The same popup as in the simple view (lib/details.js): address, profile, gateway, sender,
   * entities, activity - the whole row without having to read a table which is 11 columns
   * wide, plus the way into the device page of Home Assistant.
   */
  _renderDetails(ctx) {
    if (ctx.state.gatewayDetails) return this._renderGatewayDetails(ctx);

    const key = ctx.state.deviceDetails;
    if (!key) return "";
    const [platform, address, gatewayId] = String(key).split("|");
    const device = (ctx.state.configuredDevices || []).find((entry) =>
      entry.platform === platform && entry.address === address
      && String(entry.gateway_id) === gatewayId);
    if (!device) return "";

    const states = (ctx.hass || {}).states || {};
    const parts = deviceDetails(device, {
      subtitle: device.platform,
      lastSeen: this._lastSeenText(device),
      entities: (device.entity_ids || []).map((entityId) => ({
        entityId,
        text: (states[entityId] || {}).state || "",
      })),
      rows: [["Entities", (device.entity_ids || []).length ? null : "none in Home Assistant yet"]],
    });
    return renderDetails(parts, icon, device.editable ? `
      <button class="action" data-edit="${escapeHtml(key)}">Edit</button>
      <button class="action danger" data-remove="${escapeHtml(key)}">Delete</button>` : "");
  },

  /**
   * The same for a gateway - port, base id, protocol, how many devices talk through it.
   *
   * The bus headings and the wireless gateway rows used to carry a button which jumped
   * straight into Home Assistant. That is a page nobody asked for: it leaves the panel, and in
   * the standalone runtime it leads nowhere at all. They open this popup now, like every other
   * "details" of the ui - and the jump into Home Assistant is one button *inside* it, offered
   * where that page exists (canOpenInHa).
   */
  _renderGatewayDetails(ctx) {
    return renderGatewayDetails((ctx.state.integrationInfo || {}).gateways,
      ctx.state.gatewayDetails, ctx.state.configuredDevices, icon);
  },

  /** The "last seen" of the table as plain text - the popup has no room for a badge. */
  _lastSeenText(device) {
    const activity = activityOf(device);
    if (!activity || !activity.last_seen) return "never reported yet";
    const silent = activity.silent_since_seconds;
    if (silent === null || silent === undefined) return formatDateTime(activity.last_seen);
    return silent < 90 ? "just now"
      : silent < 3600 ? `${Math.round(silent / 60)} min ago`
      : silent < 86400 ? `${Math.round(silent / 3600)} h ago`
      : `${Math.round(silent / 86400)} d ago`;
  },

  _renderTable(ctx, devices) {
    return `
      <div class="table-wrapper">
        <table>
          <thead><tr>
            ${this._sortableHeader(ctx, "address", "Address")}
            ${this._sortableHeader(ctx, "name", "Name")}
            ${this._sortableHeader(ctx, "platform", "Platform")}
            ${this._sortableHeader(ctx, "eep", "EEP")}
            ${this._sortableHeader(ctx, "sender", "Sender")}
            ${this._sortableHeader(ctx, "area", "Area")}
            ${this._sortableHeader(ctx, "gateway_name", "Gateway")}
            ${this._sortableHeader(ctx, "count", "Telegrams", "num")}
            ${this._sortableHeader(ctx, "last_seen", "Last reported")}
            ${this._sortableHeader(ctx, "source", "Source")}
            <th></th>
          </tr></thead>
          <tbody>${devices.map((device) => this._deviceRow(device)).join("")}</tbody>
        </table>
      </div>`;
  },

  /**
   * Hierarchical view like the EnOcean Device Manager: one section per bus (gateway) with the
   * physical bus devices and their channels, and a section for all radio devices including
   * the wireless gateways.
   */
  _renderHierarchy(ctx, devices) {
    const gateways = ((ctx.state.integrationInfo || {}).gateways || []);
    const members = ((ctx.state.busMembers || {}).members || []);
    this._buildTaughtInIndex(ctx);
    const isBusGateway = (gw) => isBusGatewayType(gw.type);
    // Only a FAM14 can write into the memory of the actuators - an FGW14-USB puts telegrams on
    // the bus but cannot read or program a device. The target list nevertheless includes bus
    // gateways: selecting one restores the local sender addresses (00-00-B0-xx) as the default.
    const canProgram = (gw) => String(gw.type) === "fam14";
    const programTargets = gateways;
    // bus positions which are gateway modules themselves: they stay in the list (they belong
    // to this bus) but they are added as gateway, not as device. Only one FAM14 exists per
    // bus, but there can be several FGW14/FGW14-USB.
    const isGatewayModule = (member) => member.is_fam
      || ["FAM14", "FGW14_USB", "FTD14"].includes(String(member.device_class || ""));

    // everything with a 00-00-.. address lives on the RS485 bus: its external address is the
    // base id of the FAM14 plus the local id. That includes the FTS14EM inputs (00-00-1x-..),
    // not only the bus positions 00-00-00-01..FF.
    const isLocal = (address) => String(address || "").toUpperCase().startsWith("00-00-");
    const isPositionAddress = (address) => String(address || "").toUpperCase().startsWith("00-00-00-");
    const localOf = (position) => `00-00-00-${Number(position).toString(16).toUpperCase().padStart(2, "0")}`;

    const sections = [];

    // devices of bus gateways which are configured (e.g. in the yaml) but not set up in home
    // assistant. If exactly one bus is live, they are shown at their bus position there
    // instead of a second listing - the same physical device must not appear twice.
    const busGateways = gateways.filter(isBusGateway);
    const liveBusGatewayIds = new Set(busGateways.map((gw) => String(gw.id)));
    const orphanBusDevices = devices.filter((d) => isLocal(d.address) && !liveBusGatewayIds.has(String(d.gateway_id)));
    const adoptedOrphans = new Set();
    const orphanAt = (position) => (busGateways.length === 1
      ? orphanBusDevices.filter((d) => d.address === localOf(position)) : []);

    // sensors found in the device memories which are not configured yet: through their key
    // function the EEP is known, so they can be registered in home assistant with one click
    const knownAddresses = new Set();
    for (const d of devices) {
      knownAddresses.add(String(d.address).toUpperCase());
      if (d.external_address) knownAddresses.add(String(d.external_address).toUpperCase());
      if ((d.sender || {}).id) knownAddresses.add(String(d.sender.id).toUpperCase());
    }
    const detectedSensors = new Map();
    for (const member of members) {
      for (const sensor of (member.taught_in || [])) {
        if (sensor.role === "ha_sender") continue;
        const id = String(sensor.sensor_id).toUpperCase();
        if (knownAddresses.has(id)) continue;
        if (!detectedSensors.has(id)) {
          detectedSensors.set(id, { ...sensor, sensor_id: id, gateway_id: member.gateway_id, locations: [] });
        }
        detectedSensors.get(id).locations.push(
          `${member.device_class || `pos ${member.bus_address}`}${sensor.channel ? ` ch${sensor.channel}` : ""}`);
      }
    }
    const detectedFor = (predicate) => [...detectedSensors.values()].filter(predicate)
      .sort((a, b) => a.sensor_id.localeCompare(b.sensor_id));

    // only one operation at a time may talk on a bus. While one runs the buttons are disabled
    // and say what is going on - a scan, a teach-in or the base id request of a FAM14.
    const busyLabel = (gw) => {
      const reason = ((ctx.state.busMembers || {}).busy_with || {})[String(gw.id)];
      return reason ? reason : "scanning bus";
    };

    for (const gw of busGateways) {
      const gwMembers = members.filter((m) => String(m.gateway_id) === String(gw.id));
      const gwDevices = devices.filter((d) => String(d.gateway_id) === String(gw.id) && isLocal(d.address));
      const deviceAt = (position) => gwDevices.filter((d) => d.address === localOf(position));
      const covered = new Set();

      const rows = [];
      const parents = gwMembers.filter((m) => !m.parent_bus_address);
      for (const parent of parents) {
        const channels = parent.channel_count || 1;
        const range = channels > 1 ? `${parent.bus_address}-${parent.bus_address + channels - 1}` : `${parent.bus_address}`;
        // the configured device of this position - its popup is what "details" opens here,
        // the same one the row of that device offers (a further channel has its own row)
        const [parentDevice] = deviceAt(parent.bus_address);
        rows.push(`
          <tr class="bus-device-row">
            <td colspan="12">
              <b>Pos. ${escapeHtml(range)}</b>
              ${parent.device_class ? `&nbsp; ${escapeHtml(parent.device_class)}` : `&nbsp; <span class="hint">not identified yet</span>`}
              ${parent.description ? `<span class="hint-inline">&mdash; ${escapeHtml(parent.description)}</span>` : ""}
              ${parent.is_fam ? `<span class="tag role">bus gateway</span>` : ""}
              ${parent.pct14_function_group ? `<span class="hint-inline">teach-in: PCT14 group ${escapeHtml(parent.pct14_function_group)},
                 function ${escapeHtml(parent.pct14_key_function)}</span>` : ""}
              ${parentDevice ? `<button class="action small"
                 data-device-details="${escapeHtml(parentDevice.platform)}|${escapeHtml(parentDevice.address)}|${escapeHtml(parentDevice.gateway_id)}"
                 title="Everything about this device - and the way into its Home Assistant device page.">details</button>` : ""}
              ${(parent.taught_in || []).length
                ? `<button class="action small" data-memory-details="${escapeHtml(gw.id)}|${escapeHtml(parent.bus_address)}"
                     title="${parent.scanned_at ? `read from the device memory on ${escapeHtml(formatDateTime(parent.scanned_at))}`
                       : "read from the device memory"}">
                     memory: ${escapeHtml((parent.taught_in || []).length)} sender${(parent.taught_in || []).length === 1 ? "" : "s"}</button>`
                : parent.memory_rows_read
                  ? `<span class="hint-inline">memory: ${escapeHtml(parent.memory_rows_read)}/${escapeHtml(parent.memory_size || "?")} rows read</span>` : ""}
            </td>
          </tr>`);

        for (let position = parent.bus_address; position < parent.bus_address + channels; position++) {
          covered.add(position);
          if (isGatewayModule(parent)) {
            // a gateway module occupies this position - offer to add it as gateway
            rows.push(`
              <tr class="channel-row" data-address="${escapeHtml(localOf(position))}">
                <td class="mono"><span class="tree">└</span>${escapeHtml(localOf(position))}</td>
                <td colspan="10"><span class="hint">bus gateway module - part of this bus, added as
                  gateway (not as device)</span></td>
                <td class="actions">${parent.is_fam ? "-" : `<button class="action small primary"
                  data-add-gateway-type="${parent.device_class === "FTD14" ? "ftd14" : "fgw14usb"}">+ add gateway</button>`}</td>
              </tr>`);
            continue;
          }
          let configured = deviceAt(position);
          let adoptedHint = "";
          if (!configured.length) {
            const foreign = orphanAt(position);
            if (foreign.length) {
              configured = foreign;
              foreign.forEach((device) => adoptedOrphans.add(device));
              adoptedHint = `<span class="tag unknown">gateway ${escapeHtml(foreign[0].gateway_name
                || foreign[0].gateway_id)} - not set up</span>`;
            }
          }
          if (configured.length) {
            const taughtIn = (parent.taught_in || []).map((s) => String(s.sensor_id).toUpperCase());
            rows.push(...configured.map((device) => {
              const senderId = ((device.sender || {}).id || "").toUpperCase();
              let badge = adoptedHint;
              if (senderId && parent.taught_in) {
                badge += taughtIn.includes(senderId)
                  ? `<span class="tag taught">&#10003; taught in</span>`
                  : `<span class="tag unknown">&#10007; not taught in</span>`;
              }
              return this._deviceRow(device, true, badge);
            }));
          } else if (!parent.is_fam) {
            rows.push(`
              <tr class="channel-row unknown-row" data-address="${escapeHtml(localOf(position))}">
                <td class="mono"><span class="tree">└</span>${escapeHtml(localOf(position))}</td>
                <td colspan="10"><span class="hint">channel not configured</span></td>
                <td class="actions"><button class="action small primary"
                    data-add-bus="${escapeHtml(localOf(position))}|${escapeHtml(parent.suggested_eep || "")}|${escapeHtml(parent.suggested_platform || "")}|${escapeHtml(gw.id)}"
                    >+ add device</button></td>
              </tr>`);
          }
        }
      }

      // configured bus devices whose position was not seen on the bus (yet)
      const orphans = gwDevices.filter((d) => isPositionAddress(d.address)
        && !covered.has(parseInt(d.address.split("-")[3], 16)));
      if (orphans.length) {
        rows.push(`<tr class="bus-device-row"><td colspan="12"><span class="hint">
          configured but not seen on the bus yet</span></td></tr>`);
        rows.push(...orphans.map((device) => this._deviceRow(device, true)));
      }

      // wired inputs like the FTS14EM buttons: they belong to this bus but occupy no
      // position - their external address is the base id of the FAM14 plus the local id
      const wiredInputs = gwDevices.filter((d) => !isPositionAddress(d.address));
      const foreignWired = busGateways.length === 1
        ? orphanBusDevices.filter((d) => !isPositionAddress(d.address)) : [];
      foreignWired.forEach((device) => adoptedOrphans.add(device));
      if (wiredInputs.length || foreignWired.length) {
        rows.push(`<tr class="bus-device-row"><td colspan="12"><span class="hint">
          wired bus inputs (e.g. FTS14EM) - external address = base id of the FAM14 + local id</span></td></tr>`);
        rows.push(...wiredInputs.map((device) => this._deviceRow(device, true)));
        rows.push(...foreignWired.map((device) => this._deviceRow(device, true,
          `<span class="tag unknown">gateway ${escapeHtml(device.gateway_name || device.gateway_id)} - not set up</span>`)));
      }

      // wired inputs (e.g. FTS14EM) found in the device memories of this bus
      const busDetected = detectedFor((s) => String(s.gateway_id) === String(gw.id)
        && s.sensor_id.startsWith("00-00-"));
      if (busDetected.length) {
        rows.push(`<tr class="bus-device-row"><td colspan="12"><span class="hint">
          taught-in senders found in the device memories - not configured yet</span></td></tr>`);
        rows.push(...busDetected.map((sensor) => this._detectedSensorRow(sensor)));
      }

      sections.push(`
        <h3 class="bus-heading">${escapeHtml(gw.name)}
          ${gw.simulated ? `<span class="tag simulated" title="No hardware: this bus is simulated">simulated</span>` : ""}
          <span class="hint-inline">RS485 bus,
          ${gwMembers.length} position${gwMembers.length === 1 ? "" : "s"} detected</span>
          <button class="action small" data-gateway-details="${escapeHtml(gw.id)}"
            title="Everything about this gateway: connection, port, base id, protocol - and the way into its Home Assistant device page.">details</button>
          ${!canProgram(gw)
            /* only a FAM14 may lock the bus and read or write the device memories - an FGW14-USB
               forwards status and commands only (issue #248) */
            ? `<span class="hint-inline" title="Scanning the bus and teaching in need the FAM14 of this bus - add it as a gateway to use them.">status &amp; commands only - no bus scan or teach-in via this gateway</span>`
            : ((ctx.state.busMembers || {}).scans_running || {})[String(gw.id)]
            ? `<button class="action small" disabled title="While this runs no other telegram may go over the bus - the buttons come back afterwards.">${escapeHtml(busyLabel(gw))}&hellip;</button>`
            : `<button class="action small primary" data-bus-scan="${escapeHtml(gw.id)}"
                 data-busy-block="bus">scan bus &amp; read memory</button>
               <button class="action small" data-teach-in="${escapeHtml(gw.id)}"
                 data-busy-block="bus">check &amp; teach in configured senders</button>`}
          ${/* deliberately offered whether or not something is known to run: a scan whose
                connection hangs leaves the bus locked while this page shows nothing at all,
                and then this is the only way back - see lib/bus_scan.BUS_CANCEL_TITLE */
             renderBusCancel(gw.id)}
          ${canProgram(gw) && programTargets.length ? `
            <span class="program-gateway"
              title="Writes the sender addresses of the chosen gateway into every actuator of this bus. Wireless gateways use their base id; bus gateways use local addresses 00-00-B0-xx. Only a FAM14 can write it.">
              <label>program senders of
                <select id="program-target-${escapeHtml(gw.id)}">
                  ${programTargets.map((target) => gatewayOption(target)).join("")}
                </select>
              </label>
              <button class="action small" data-program-gateway="${escapeHtml(gw.id)}"
                data-busy-block="bus">program</button>
              <button class="action small" data-default-controller="${escapeHtml(gw.id)}"
                data-busy-block="bus">set as default controller</button>
            </span>` : ""}
          <button type="button" class="action small bus-group-toggle" data-toggle-bus="${escapeHtml(gw.id)}"
            aria-expanded="${ctx.state.collapsedBuses?.[String(gw.id)] ? "false" : "true"}">
            ${ctx.state.collapsedBuses?.[String(gw.id)] ? "show bus devices" : "hide bus devices"}
          </button>
        </h3>
        <div class="bus-group-content" data-bus-content="${escapeHtml(gw.id)}"
             ${ctx.state.collapsedBuses?.[String(gw.id)] ? "hidden" : ""}>
          ${renderBusScans([((ctx.state.busMembers || {}).scan_progress || {})[String(gw.id)]])}
          ${this._renderWriteProgress(ctx, gw)}
          ${this._renderProgrammed(ctx, gw)}
          ${rows.length ? `<div class="table-wrapper"><table>
            <thead><tr>${this.TABLE_HEAD}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`
            : `<div class="empty">No bus positions detected yet - they appear within a minute of polling.</div>`}
        </div>`);
    }

    // bus devices of not-set-up gateways which could not be shown at a live bus position
    const remainingOrphans = orphanBusDevices.filter((device) => !adoptedOrphans.has(device));
    if (remainingOrphans.length) {
      const byGatewayName = new Map();
      for (const device of remainingOrphans) {
        const key = device.gateway_name || `Gateway ${device.gateway_id}`;
        if (!byGatewayName.has(key)) byGatewayName.set(key, []);
        byGatewayName.get(key).push(device);
      }
      for (const [name, list] of byGatewayName) {
        sections.push(`
          <h3 class="bus-heading">${escapeHtml(name)} <span class="hint-inline">configured but not set up
            in Home Assistant - add the gateway to make these devices work</span></h3>
          <div class="table-wrapper"><table>
            <thead><tr>${this.TABLE_HEAD}</tr></thead>
            <tbody>${list.map((device) => this._deviceRow(device, true)).join("")}</tbody></table></div>`);
      }
    }

    // radio devices: wireless gateways plus every configured device with a wireless address
    const radioGateways = gateways.filter((gw) => !isBusGateway(gw));
    const radioDevices = devices.filter((d) => !isLocal(d.address));
    const radioRows = [];
    for (const gw of radioGateways) {
      radioRows.push(`
        <tr class="bus-device-row">
          <td colspan="12"><b>${escapeHtml(gw.name)}</b>
            ${gw.simulated ? `<span class="tag simulated" title="No hardware: this gateway is simulated">simulated</span>` : ""}
            <span class="hint-inline">wireless gateway, ${escapeHtml(gw.type)}, base id ${escapeHtml(gw.base_id)}</span>
            <span class="pill ${gw.connected ? "on" : "off"}">${gw.connected ? "connected" : "disconnected"}</span>
            <button class="action small" data-gateway-details="${escapeHtml(gw.id)}"
            title="Everything about this gateway: connection, port, base id, protocol - and the way into its Home Assistant device page.">details</button></td>
        </tr>`);
    }
    if (radioDevices.length) {
      radioRows.push(`<tr class="bus-device-row"><td colspan="12"><span class="hint">wireless devices
        (received by any gateway)</span></td></tr>`);
      radioRows.push(...radioDevices.map((device) => this._deviceRow(device, true)));
    }
    // wireless sensors found in the device memories of the bus scan
    const radioDetected = detectedFor((s) => !s.sensor_id.startsWith("00-00-"));
    if (radioDetected.length) {
      radioRows.push(`<tr class="bus-device-row"><td colspan="12"><span class="hint">taught-in senders
        found in the device memories - the EEP is derived from their key function</span></td></tr>`);
      radioRows.push(...radioDetected.map((sensor) => this._detectedSensorRow(sensor)));
    }
    sections.push(`
      <h3 class="bus-heading">Radio <span class="hint-inline">${radioGateways.length} gateway${radioGateways.length === 1 ? "" : "s"},
        ${radioDevices.length} sensor${radioDevices.length === 1 ? "" : "s"} / actuator${radioDevices.length === 1 ? "" : "s"}${radioDetected.length
          ? `, ${radioDetected.length} detected in memories` : ""}</span></h3>
      ${radioRows.length ? `<div class="table-wrapper"><table>
          <thead><tr>${this.TABLE_HEAD}</tr></thead><tbody>${radioRows.join("")}</tbody></table></div>`
        : `<div class="empty">No radio devices configured.</div>`}`);

    return sections.join("");
  },

  /**
   * Addresses which send telegrams but are not configured yet - the same data as the
   * 'Unknown devices' page, as a block of the device list so that everything which exists on
   * the bus and in the air is visible in one place.
   *
   * Senders which were already found in the device memories are skipped: they are listed at
   * their bus position above, with the far better EEP from their key function.
   */
  _renderUnknownSection(ctx) {
    const recording = !(ctx.state.logInfo && ctx.state.logInfo.enabled === false);
    if (!recording) {
      return `
        <h3 class="bus-heading">Unknown devices <span class="hint-inline">telegram recording is
          disabled - enable it to detect devices which are not configured yet</span></h3>`;
    }

    // the backend delivers them filtered, sorted and enriched (candidates + yaml snippet),
    // see telegram_suggestions.py - nothing is derived here
    const unknown = ((ctx.state.statistics || {}).unknown_devices || [])
      .filter((device) => matchesFilter(ctx.state.configFilter,
        [device.address, ...Object.keys(device.msg_types || {}),
         ...(device.suggestions || []).map((candidate) => candidate.eep)]));

    const heading = `
      <h3 class="bus-heading">Unknown devices <span class="hint-inline">addresses which send
        telegrams but are not configured yet${unknown.length ? `, ${unknown.length} found` : ""}</span>
        ${unknown.length ? `<button class="action small" id="copy-unknown-yaml"
          title="configuration.yaml snippet for all of them">copy all as yaml</button>` : ""}</h3>`;

    if (!unknown.length) {
      return `${heading}
        <div class="empty">${(ctx.state.statistics || {}).devices?.length
          ? "Every recorded telegram belongs to a configured device."
          : "No telegrams recorded yet - press a button on a device to make it appear here."}</div>`;
    }

    const rows = unknown.map((device) => {
      const best = device.suggested || {};
      return `
        <tr class="channel-row unknown-row" data-address="${escapeHtml(device.address)}">
          <td class="mono">${escapeHtml(device.address)}
            ${device.local_address && device.local_address !== device.address
              ? `<span class="hint">bus ${escapeHtml(device.local_address)}</span>` : ""}</td>
          <td><span class="hint">${escapeHtml(Object.keys(device.msg_types || {}).join(", "))}</span>
            ${device.last_data ? `<span class="hint">data ${escapeHtml(device.last_data)}</span>` : ""}</td>
          <td colspan="2">${this._renderEepCandidates(device)}</td>
          <td colspan="3">${this._renderDeviceCandidates(device)}</td>
          <td>${escapeHtml((device.gateway_ids || []).join(", ") || "-")}</td>
          <td class="num">${formatNumber(device.count)}</td>
          <td class="mono">${escapeHtml(formatDateTime(device.last_seen))}</td>
          <td><span class="tag role">telegram</span></td>
          <td class="actions"><button class="action small" data-unknown-details="${escapeHtml(device.address)}"
              title="Show the observed telegrams, possible EEPs and matching devices">identify&hellip;</button>
            <button class="action small" data-unknown-yaml="${encodeURIComponent(device.yaml || '')}"
              >copy yaml</button></td>
        </tr>`;
    }).join("");
    this._unknownYaml = unknown.map((device) => device.yaml || "").join("");

    return `${heading}
      <div class="table-wrapper"><table>
        <thead><tr>${this.UNKNOWN_TABLE_HEAD}</tr></thead><tbody>${rows}</tbody></table></div>
      <div class="footnote">The candidates come from the backend: a 4BS teach-in telegram states
        the EEP (<span class="tag taught">confirmed</span>), otherwise the message type limits
        the possible profiles and the data bytes decide between them - a candidate whose decoded
        values are out of range is dropped. The device suggestions are the models of the central
        device catalog which speak that EEP. Devices found in the memory of a bus actuator are
        listed at their bus position above instead, their key function reveals the EEP reliably.</div>`;
  },

  /** Column "possible EEPs": what the backend derived from the telegrams. */
  _renderEepCandidates(device) {
    const candidates = device.suggestions || [];
    if (!candidates.length) {
      return `<span class="hint">no candidate - waiting for a telegram with data</span>`;
    }
    return candidates.map((candidate) => `
      <div class="candidate">
        <span class="mono">${escapeHtml(candidate.eep)}</span>
        <span class="tag ${candidate.confidence === "confirmed" ? "taught"
          : candidate.confidence === "likely" ? "role" : "unknown"}"
          >${escapeHtml(candidate.confidence)}</span>
        <span class="hint">${escapeHtml(candidate.reason)}</span>
      </div>`).join("");
  },

  /** Column "possible devices": the models of the catalog which speak those EEPs. */
  /** at most this many device models per EEP - the rest is summarized as '+N' */
  MAX_MODELS_PER_EEP: 6,

  _renderDeviceCandidates(device) {
    const withDevices = (device.suggestions || [])
      .filter((candidate) => (candidate.devices || []).length);
    if (!withDevices.length) {
      return `<span class="hint">${(device.suggestions || []).length
        ? "no device of the catalog uses these profiles" : "-"}</span>`;
    }

    // one line per EEP: "<eep>: model model model" - the EEPs are aligned in a grid column so
    // the models of the different profiles stay readable next to each other
    return `<div class="eep-devices">${withDevices.map((candidate) => {
      const models = candidate.devices;
      const shown = models.slice(0, this.MAX_MODELS_PER_EEP);
      const rest = models.length - shown.length;
      return `
        <span class="mono eep-devices-key">${escapeHtml(candidate.eep)}</span>
        <span class="eep-devices-value">
          ${shown.map((model) => `<span class="chip"
            title="${escapeHtml([model.hw_type, model.brand, model.description, model.platform]
              .filter(Boolean).join(" - "))}">${escapeHtml(model.hw_type)}</span>`).join("")}
          ${rest > 0 ? `<span class="hint" title="${escapeHtml(models.map((m) => m.hw_type).join(", "))}"
            >+${rest} more</span>` : ""}
        </span>`;
    }).join("")}</div>`;
  },

  /**
   * Side panel with the memory content (taught-in senders) of one bus device. Docked on the
   * right so the device table itself stays compact.
   */
  _renderMemoryPanel(ctx) {
    const selected = ctx.state.memoryPanel;
    if (!selected) return "";
    const members = ((ctx.state.busMembers || {}).members || []);
    const member = members.find((m) => String(m.gateway_id) === String(selected.gatewayId)
      && String(m.bus_address) === String(selected.busAddress));
    if (!member) return "";

    const devices = ctx.state.configuredDevices || [];
    const knownAddresses = new Set();
    for (const d of devices) {
      knownAddresses.add(String(d.address).toUpperCase());
      if (d.external_address) knownAddresses.add(String(d.external_address).toUpperCase());
      if ((d.sender || {}).id) knownAddresses.add(String(d.sender.id).toUpperCase());
    }

    const sensors = [...(member.taught_in || [])].sort((a, b) =>
      (a.channel || 0) - (b.channel || 0) || (a.memory_line || 0) - (b.memory_line || 0));
    const lines = sensors.map((sensor) => {
      const configured = knownAddresses.has(String(sensor.sensor_id).toUpperCase());
      return `
        <div class="sensor-line">
          <div>
            <span class="mono">${escapeHtml(sensor.sensor_id)}</span>
            ${sensor.channel ? `<span class="tag role">ch ${escapeHtml(sensor.channel)}</span>` : ""}
            ${sensor.role === "ha_sender" ? `<span class="tag source-ui">HA sender</span>` : ""}
            ${configured ? `<span class="tag taught">&#10003; configured</span>`
              : sensor.role !== "ha_sender" && sensor.suggested_platform
                ? `<button class="action small primary"
                     data-add-bus="${escapeHtml(sensor.sensor_id)}|${escapeHtml(sensor.suggested_eep || "")}|${escapeHtml(sensor.suggested_platform || "")}|${escapeHtml(member.gateway_id)}"
                     >+ add</button>` : ""}
          </div>
          <div class="hint">${escapeHtml(sensor.key_function_name)} &middot; group ${escapeHtml(sensor.function_group)}
            &middot; line ${escapeHtml(sensor.memory_line)} &rarr; ${escapeHtml(sensor.target_address)}
            ${sensor.suggested_eep ? `&middot; EEP ${escapeHtml(sensor.suggested_eep)}` : ""}</div>
        </div>`;
    }).join("");

    return `
      <aside class="detail-drawer">
        <button class="action small" id="memory-panel-close" style="float:right">&#10005; close</button>
        <h3>Pos. ${escapeHtml(member.bus_address)} ${escapeHtml(member.device_class || "")}</h3>
        <div class="hint">${escapeHtml(member.description || "")}
          &middot; memory ${escapeHtml(member.memory_rows_read || 0)}/${escapeHtml(member.memory_size || "?")} rows
          &middot; ${sensors.length} taught-in sender${sensors.length === 1 ? "" : "s"}</div>
        ${member.pct14_function_group ? `<div class="hint">teach-in via PCT14: group
          ${escapeHtml(member.pct14_function_group)}, function ${escapeHtml(member.pct14_key_function)}</div>` : ""}
        ${lines || `<div class="empty">No senders taught in.</div>`}
      </aside>`;
  },

  /** A taught-in sender found in a device memory which is not configured in home assistant yet. */
  _detectedSensorRow(sensor) {
    return `
      <tr class="channel-row unknown-row" data-address="${escapeHtml(sensor.sensor_id)}">
        <td class="mono"><span class="tree">└</span>${escapeHtml(sensor.sensor_id)}</td>
        <td>${escapeHtml(sensor.suggested_name || "")}
          <span class="hint">taught in at ${escapeHtml(sensor.locations.join(", "))}</span></td>
        <td>${escapeHtml(sensor.suggested_platform || "-")}</td>
        <td class="mono">${escapeHtml(sensor.suggested_eep || "-")}</td>
        <!-- Address, name, platform and EEP use four columns; the empty middle part must
             cover the six device columns through "Last reported" so the row spans the same
             twelve columns as the table and cannot create an anonymous white cell at the end. -->
        <td colspan="6"><span class="hint">${escapeHtml(sensor.key_function_name || "")}</span></td>
        <td><span class="tag role">memory</span></td>
        <td class="actions"><button class="action small primary"
          data-add-bus="${escapeHtml(sensor.sensor_id)}|${escapeHtml(sensor.suggested_eep || "")}|${escapeHtml(sensor.suggested_platform || "")}|${escapeHtml(sensor.gateway_id)}"
          >+ add device</button></td>
      </tr>`;
  },

  /**
   * Add / edit a device - as a popup, not as a card above the table.
   *
   * The form is opened from all over the page: the toolbar, an unconfigured bus channel, an
   * address which only sent telegrams, the details popup of a device. As a block at the top it
   * appeared where the user was not looking, and pressing edit on a row far down the list
   * meant scrolling up, filling the form and scrolling back to find the row again. The popup
   * opens where the eye already is and gives the page back unchanged when it closes.
   */
  _renderTypeSelection(ctx) {
    const editor = ctx.state.editor;
    if (!editor || editor.mode !== "type-select") return "";
    const devices = (ctx.state.configuredDevices || []).filter((device) =>
      this._deviceTypeKey(device) === editor.typeKey);
    const editableCount = devices.filter((device) => device.editable).length;
    return renderModal({
      icon: ["mdi:playlist-edit", "✎"], title: "Edit device type",
      subtitle: `${devices.length} instance${devices.length === 1 ? "" : "s"} found`,
      id: "device-type-selection", closeId: "type-selection-close",
      backdrop: "data-type-selection-backdrop", wide: true,
    }, icon, `
      <p>Select the instances which should receive the changes. Instances which are not selected
        remain unchanged.</p>
      <div class="multi-device-list">
        ${devices.length ? devices.map((device) => `
          <label class="multi-device-row">
            <input type="checkbox" data-type-instance="${escapeHtml(this._deviceKey(device))}"
              ${device.editable ? "" : "disabled"}
              ${editor.selectedKeys && editor.selectedKeys.has(this._deviceKey(device)) ? "checked" : ""}>
            <span>
              <b>${escapeHtml(device.name || "(unnamed device)")}</b>
              <span class="multi-device-meta">
                <span>Name: ${escapeHtml(device.name || "(unnamed)")}</span>
                <span>Gateway: ${escapeHtml(device.gateway_name || device.gateway_id)}</span>
                <span>Address: ${escapeHtml(device.address)}</span>
                ${device.editable ? "" : "<span>Source: configuration.yaml</span>"}
              </span>
            </span>
          </label>`).join("") : `<div class="empty">No editable instances of this type found.</div>`}
      </div>
      <div class="form-actions">
        <button class="action primary" id="type-selection-next" ${editableCount ? "" : "disabled"}>Continue to edit</button>
        <button class="action" id="type-selection-cancel">Cancel</button>
      </div>`);
  },

  _renderEditor(ctx) {
    const editor = ctx.state.editor;
    if (!editor) return "";
    if (editor.mode === "type-select") return this._renderTypeSelection(ctx);

    const descriptor = ctx.state.deviceForm || { platforms: [], gateways: [] };
    const platform = descriptor.platforms.find((p) => p.platform === editor.platform) || descriptor.platforms[0];
    // no fields, no form - but it stays a popup, otherwise there is nothing to press to
    // get rid of it
    if (!platform) {
      return renderModal({
        icon: ["mdi:alert-outline", "!"], title: "Add device",
        closeId: "editor-close", backdrop: "data-editor-backdrop",
      }, icon, `
        <div class="notice warn">The backend did not deliver any form definition.</div>
        <div class="form-actions"><button id="editor-cancel" class="action">Close</button></div>`);
    }

    const gateways = descriptor.gateways || [];

    return renderModal({
      icon: ["mdi:playlist-plus", "+"],
      title: editor.mode === "add" ? "Add device"
        : editor.mode === "multi" ? "Edit device type" : `Edit ${editor.values.id || ""}`,
      subtitle: platform.label || editor.platform,
      id: "device-editor", closeId: "editor-close", backdrop: "data-editor-backdrop",
      wide: true,
    }, icon, `
        <div class="form-grid">
          <div class="field">
            <label for="editor-gateway">Gateway *</label>
            <select id="editor-gateway" ${editor.mode !== "add" ? "disabled" : ""}>
              ${gateways.map((gw) => `<option value="${gw.id}" ${gw.id === editor.gatewayId ? "selected" : ""}>
                 ${escapeHtml(gw.name)}</option>`).join("")}
            </select>
            <span class="field-help">Base id ${escapeHtml((gateways.find((g) => g.id === editor.gatewayId) || {}).base_id || "-")}</span>
          </div>
          <div class="field">
            <label for="editor-platform">Type *</label>
            <select id="editor-platform" ${editor.mode !== "add" ? "disabled" : ""}>
              ${descriptor.platforms.map((p) => `<option value="${escapeHtml(p.platform)}"
                 ${p.platform === editor.platform ? "selected" : ""}>${escapeHtml(p.label)}</option>`).join("")}
            </select>
            <span class="field-help">${escapeHtml(platform.help || "")}</span>
          </div>
          ${(platform.device_types || []).length && editor.mode !== "multi" ? `
          <div class="field">
            <label for="editor-device-type">Device</label>
            <select id="editor-device-type">
              <option value="">&mdash; select a device (optional) &mdash;</option>
              ${platform.device_types.map((t) => `<option value="${escapeHtml(t.value)}"
                 ${t.value === editor.deviceType ? "selected" : ""}>${escapeHtml(t.label)}</option>`).join("")}
            </select>
            <span class="field-help">${this._deviceTypeHint(platform, editor.deviceType)
              || "Selecting a device prefills its EEP and sender EEP - all values stay editable."}</span>
          </div>` : ""}
        </div>
        <div class="form-grid" id="device-fields">
          ${renderFields(editor.mode === "multi" ? this._multiFormFields(platform.fields) : platform.fields,
            editor.values || {})}
        </div>
        ${editor.telegramPreview?.found ? `<div class="notice info editor-telegram-preview">
          <strong>Latest telegram for this address (${escapeHtml(editor.telegramPreview.eep)})</strong>
          <div class="multi-device-meta">${Object.entries(editor.telegramPreview.decoded || {})
            .map(([key, value]) => `<span><b>${escapeHtml(key)}:</b> ${escapeHtml(String(value))}</span>`)
            .join("")}</div>
        </div>` : editor.telegramPreviewLoading ? `<div class="notice editor-telegram-preview">
          Reading latest telegram&hellip;
        </div>` : ""}
        ${editor.error ? `<div class="form-error">${escapeHtml(editor.error)}</div>` : ""}
        <div class="form-actions">
          <button id="editor-save" class="action primary">${editor.mode === "add" ? "Create device" : "Save"}</button>
          <button id="editor-cancel" class="action">Cancel</button>
          <span class="field-help">The values are validated by the integration - exactly like in the yaml.</span>
        </div>`);
  },

  _sortableHeader(ctx, column, label, extraClass = "") {
    const active = (ctx.state.configSort || "address") === column;
    const arrow = active ? (ctx.state.configSortDescending ? " &#9660;" : " &#9650;") : "";
    return `<th data-sort="${column}" class="${extraClass} ${active ? "sorted" : ""}">${label}${arrow}</th>`;
  },

  /**
   * Relations from the read device memories: which sensor is taught into which bus channel.
   * Returns pairs of upper case addresses [sensorId, targetLocalAddress].
   */
  _teachInRelations(ctx) {
    const pairs = [];
    for (const member of ((ctx.state.busMembers || {}).members || [])) {
      for (const sensor of (member.taught_in || [])) {
        pairs.push([String(sensor.sensor_id).toUpperCase(), String(sensor.target_address).toUpperCase()]);
      }
    }
    return pairs;
  },

  /** Click on a row: highlight everything related to it through the teach-in memory. */
  _toggleRelations(ctx, root, row) {
    const wasOrigin = row.classList.contains("relation-origin");
    root.querySelectorAll("tr.relation-origin, tr.relation-target").forEach((element) => {
      element.classList.remove("relation-origin", "relation-target");
    });
    if (wasOrigin) return;      // second click clears the highlighting

    const own = new Set(["data-address", "data-external", "data-sender"]
      .map((attribute) => (row.getAttribute(attribute) || "").toUpperCase()).filter(Boolean));

    const related = new Set();
    for (const [sensorId, target] of this._teachInRelations(ctx)) {
      if (own.has(sensorId)) related.add(target);       // this row is a sender -> its targets
      if (own.has(target)) related.add(sensorId);       // this row is an actuator -> its senders
    }
    if (!related.size) return;

    row.classList.add("relation-origin");
    root.querySelectorAll("tr[data-address], tr[data-external], tr[data-sender]").forEach((candidate) => {
      if (candidate === row) return;
      for (const attribute of ["data-address", "data-external", "data-sender"]) {
        const value = (candidate.getAttribute(attribute) || "").toUpperCase();
        if (value && related.has(value)) {
          candidate.classList.add("relation-target");
          return;
        }
      }
    });
  },

  /**
   * While a bus is read the page needs a faster heartbeat than its refresh interval: a scan
   * takes minutes and reports new counters every second. Only the progress rows are patched -
   * the tables around them keep their dom, so nothing jumps while the user reads them and an
   * open form is not touched.
   *
   * Several buses can be scanned at the same time (one scan per gateway, each bus is its own
   * connection); every one of them has its own row under its own heading, so they are read
   * below each other. As soon as the set of running scans changes - one finished, another
   * started - the page is loaded and rendered again: what a finished scan found belongs into
   * the tables.
   */
  _pollBusScans(ctx) {
    clearTimeout(this._scanTimer);
    const busMembers = ctx.state.busMembers || {};
    const running = Object.values(busMembers.scans_running || {}).some(Boolean)
      || Object.keys(busMembers.scan_progress || {}).length > 0
      // a teach-in writes for a while too, and its counters have to move on the page
      || Object.keys(busMembers.teach_in_progress || {}).length > 0;
    if (!running) return;

    this._scanTimer = setTimeout(async () => {
      // The page can be replaced while the timer is waiting. The scan patcher itself
      // decides whether the current page contains scan rows; do not depend on a removed
      // toolbar control from an older UI layout.
      if (!ctx.root) return;
      const bus = await ctx.api.call(WS.BUS_MEMBERS);
      if (!bus) {
        this._pollBusScans(ctx);        // the request failed - keep watching
        return;
      }
      ctx.state.busMembers = bus;
      // while something is being written the counters live in a rendered block, not in a
      // patchable scan row - so that case is rendered again instead of patched
      if (!Object.keys(bus.teach_in_progress || {}).length
          && applyBusScans(ctx.root, Object.values(bus.scan_progress || {}))) {
        this._pollBusScans(ctx);
        return;
      }
      await this.load(ctx);
      ctx.requestContentRender();
    }, 1500);
  },

  /** The page is left: the poll must not outlive its dom. */
  leave() {
    clearTimeout(this._scanTimer);
  },

  /**
   * What is already in the actuators of this bus, per gateway.
   *
   * The answer to the question the programming raises - did it work, and can the installation
   * be operated with that gateway? Read out of the memory images of the last bus scan, so a
   * bus which was never read says so instead of showing zeros: "not programmed" and "not
   * looked at" are different answers, and only one of them is a reason to press a button.
   */
  _renderProgrammed(ctx, gw) {
    const summary = ((ctx.state.busMembers || {}).programmed || {})[String(gw.id)] || [];
    if (!summary.length) return "";

    return `<div class="programmed">
      <span class="programmed-label">senders in the actuators:</span>
      ${summary.map((entry) => {
        const tone = entry.programmed === entry.total ? "good"
          : entry.programmed ? "warn" : (entry.unknown === entry.total ? "" : "warn");
        const title = entry.is_this_bus
          ? "The sender addresses Home Assistant uses on this bus. Without them an actuator does not react to a command."
          : `The sender addresses of ${entry.name} (base id ${entry.base_id}). They have to be in the actuator before the installation can be operated with that gateway - and only a FAM14 can write them.`;
        return `<span class="tag ${tone}" title="${escapeHtml(title)}">
          ${escapeHtml(entry.name)}${entry.is_this_bus ? " (this bus)" : ""}:
          ${entry.programmed}/${entry.total}${entry.unknown
            ? ` <span class="hint-inline">${entry.unknown} unknown</span>` : ""}</span>`;
      }).join(" ")}
      ${summary.some((entry) => entry.unknown)
        ? `<span class="hint-inline">unknown = the memory of that actuator was not read yet,
             scan the bus to find out</span>` : ""}
    </div>`;
  },

  /** A running teach-in / programming run - the same shape as a bus scan row. */
  _renderWriteProgress(ctx, gw) {
    const write = ((ctx.state.busMembers || {}).teach_in_progress || {})[String(gw.id)];
    if (!write) return "";
    const percent = Math.max(0, Math.min(100, Math.round(write.percent || 0)));
    const current = Math.min((write.done || 0) + 1, write.total || 0) || "?";
    return `
      <div class="bus-scans"><div class="bus-scan">
        <div class="bus-scan-head">
          <span class="bus-scan-name">${escapeHtml(write.reason || "writing")}</span>
          <span class="bus-scan-step">actuator ${current}/${write.total || "?"}${write.address
            ? ` &middot; ${escapeHtml(write.address)}` : ""}${write.written
            ? ` &middot; ${write.written} written` : ""}${write.failed
            ? ` &middot; ${write.failed} refused` : ""}</span>
          <span class="bus-scan-percent">${percent}%</span>
          ${renderBusCancel(gw.id, "cancel")}
        </div>
        <div class="bus-scan-bar"><i style="width:${Math.max(percent, 2)}%"></i></div>
      </div></div>`;
  },

  afterRender(ctx, root) {
    // Keep deletion available even if an optional bus-status widget is incomplete during HA
    // startup. The confirmation must be wired before the rest of this page is initialized.
    root.querySelectorAll("button[data-remove]").forEach((button) => {
      button.addEventListener("click", async () => {
        const [platform, address, gatewayId] = button.dataset.remove.split("|");
        if (!confirm(`Remove ${platform} ${address} from the configuration?`)) return;
        const result = await ctx.api.call(WS.DEVICE_REMOVE, {
          gateway_id: Number(gatewayId), platform, address,
        });
        if (result) {
          ctx.state.deviceDetails = null;
          // The backend keeps the telegram history and marks the removed address unknown.
          // Reload statistics now so it appears in Unknown Devices immediately.
          await this.load(ctx);
          ctx.requestRender();
        } else {
          alert(ctx.api.failureMessage(`Could not remove ${platform} ${address}.`));
        }
      });
    });

    this._pollBusScans(ctx);

    root.querySelectorAll("button[data-toggle-bus]").forEach((button) => {
      button.addEventListener("click", () => {
        const gatewayId = String(button.dataset.toggleBus);
        const collapsed = ctx.state.collapsedBuses || (ctx.state.collapsedBuses = {});
        collapsed[gatewayId] = !collapsed[gatewayId];
        ctx.requestContentRender(true);
      });
    });

    // "the bus hangs" - cancel the running operation and hand the bus back. Same handler as
    // the one in the banner of the panel, so both do exactly the same thing.
    bindBusCancel(root, ctx.api, async () => {
      await ctx.refreshActivity?.();
      await this.load(ctx);
      ctx.requestContentRender();
    });

    // memory details of a bus device open in the side panel on the right
    root.querySelectorAll("button[data-memory-details]").forEach((button) => {
      button.addEventListener("click", () => {
        const [gatewayId, busAddress] = button.dataset.memoryDetails.split("|");
        const current = ctx.state.memoryPanel;
        ctx.state.memoryPanel = (current && String(current.gatewayId) === gatewayId
          && String(current.busAddress) === busAddress) ? null : { gatewayId, busAddress };
        ctx.requestContentRender(true);
      });
    });
    root.querySelector("#memory-panel-close")?.addEventListener("click", () => {
      ctx.state.memoryPanel = null;
      ctx.requestContentRender(true);
    });

    // click on a device row highlights its teach-in relations (green)
    root.querySelectorAll("tr[data-address]").forEach((row) => {
      row.addEventListener("click", (event) => {
        if (event.target.closest("button, a, input, select")) return;
        this._toggleRelations(ctx, root, row);
      });
    });

    // start the active bus scan of a gateway (discovery + memory of every device)
    root.querySelectorAll("button[data-bus-scan]").forEach((button) => {
      button.addEventListener("click", async () => {
        button.disabled = true;
        button.textContent = "scanning bus…";
        const result = await ctx.api.call(WS.BUS_READ_MEMORY, { gateway_id: Number(button.dataset.busScan) });
        if (!result) {
          button.disabled = false;
          button.textContent = "scan bus & read memory";
          alert((ctx.api.lastError || {}).message || "Could not start the scan.");
          ctx.api.lastError = null;
          return;
        }
        // the progress line under the heading takes over from here (_pollBusScans); the flag
        // is set right away so the poll starts even if the backend has not published the
        // first counters of this scan yet
        const busMembers = ctx.state.busMembers || {};
        ctx.state.busMembers = { ...busMembers,
          scans_running: { ...(busMembers.scans_running || {}), [button.dataset.busScan]: true } };
        ctx.requestContentRender();
        // and the banner of the panel says on every page that this bus is busy now
        await ctx.refreshActivity?.();
      });
    });

    // a bus position is a gateway module: open the gateway wizard on the overview, prefilled
    root.querySelectorAll("button[data-add-gateway-type]").forEach((button) => {
      button.addEventListener("click", () => {
        ctx.openAdd({ wizard: "gateway", gatewayType: button.dataset.addGatewayType });
      });
    });

    // verify and teach in the configured home assistant sender ids (standard procedure)
    root.querySelectorAll("button[data-teach-in]").forEach((button) => {
      button.addEventListener("click", async () => {
        if (!confirm("Verify all configured sender ids of this bus and write the missing ones "
                     + "into the actuators (including climate thermostat and cooling senders)?\n\n"
                     + "The bus is locked for a few seconds while writing.")) return;
        button.disabled = true;
        button.textContent = "teaching in…";
        const result = await ctx.api.call(WS.BUS_TEACH_IN, { gateway_id: Number(button.dataset.teachIn) });
        button.disabled = false;
        button.textContent = "check & teach in configured senders";
        if (!result) {
          alert((ctx.api.lastError || {}).message || "Teach-in failed.");
          ctx.api.lastError = null;
          return;
        }
        const lines = (result.results || []).map((r) =>
          `${r.address}  ${r.sender_id}  ->  ${r.result}${r.message ? ` (${r.message})` : ""}`);
        alert(lines.length ? `Teach-in results:\n\n${lines.join("\n")}`
                           : "No bus device with a configured sender found.");
        await this.load(ctx);
        ctx.requestContentRender();
      });
    });

    // write the senders of another gateway into the actuators of this bus (FAM14 only)
    root.querySelectorAll("button[data-program-gateway]").forEach((button) => {
      button.addEventListener("click", async () => {
        const gatewayId = button.dataset.programGateway;
        const select = root.getElementById(`program-target-${gatewayId}`);
        const target = select ? select.value : null;
        if (!target) return;
        const name = select.options[select.selectedIndex].textContent.trim();
        if (!confirm(`Write the sender addresses of "${name}" into every actuator of this bus?\n\n`
                     + "Each actuator gets the base id of that gateway plus the last byte of its own "
                     + "address, so the installation can be operated with that gateway afterwards. "
                     + "The existing entries stay - nothing is removed.\n\n"
                     + "The bus is locked while writing.")) return;
        button.disabled = true;
        button.textContent = "programming…";
        // Use the same backend operation as the per-device gateway picker. Besides writing
        // missing actuator memory entries, it stores the matching sender ids in HA, so the
        // bulk action cannot leave the UI configured for the old gateway.
        const result = await ctx.api.call(WS.DEVICE_SENDER_GATEWAY,
          { gateway_id: Number(gatewayId), target_gateway_id: Number(target) });
        button.disabled = false;
        button.textContent = "program";
        if (!result) {
          alert((ctx.api.lastError || {}).message || "The senders could not be programmed.");
          ctx.api.lastError = null;
          return;
        }
        const busResult = (result.buses || [])[0] || {};
        const results = [...(busResult.results || []), ...(busResult.skipped || [])];
        const lines = results.map((r) =>
          `${r.address}  ${r.sender_id || "-"}  ->  ${r.result}${r.message ? ` (${r.message})` : ""}`);
        const failed = results.filter((r) =>
          ["error", "unsupported", "out_of_range"].includes(r.result));
        const written = results.filter((r) => r.result === "written").length;
        const already = results.filter((r) => r.result === "already_taught_in").length;
        const summary = `Completed: ${written} written, ${already} already present, `
          + `${failed.length} failed/skipped.`;
        const warning = failed.length
          ? "WARNING: Not all senders were programmed. Check the entries below.\n"
          : "";
        alert(lines.length
          ? `${warning}Senders of ${result.target_gateway_name} (base id ${result.base_id})\n${summary}`
            + `\n\n${lines.join("\n")}`
          : "No configured bus actuator found on this bus.");
        await this.load(ctx);
        ctx.requestContentRender();
      });
    });

    // Make the selected gateway the default "switched by" controller for every actuator on
    // this bus. The backend verifies every memory first and teaches only missing senders.
    root.querySelectorAll("button[data-default-controller]").forEach((button) => {
      button.addEventListener("click", async () => {
        const gatewayId = button.dataset.defaultController;
        const select = root.getElementById(`program-target-${gatewayId}`);
        const target = select ? select.value : null;
        if (!target) return;
        const name = select.options[select.selectedIndex].textContent.trim();
        if (!confirm(`Set "${name}" as the default controller for every actuator on this bus?\n\n`
                     + "Each actuator is checked first. Missing sender entries are taught in "
                     + "through the FAM14, and Home Assistant uses this gateway afterwards.")) return;
        button.disabled = true;
        button.textContent = "setting default…";
        const result = await ctx.api.call(WS.DEVICE_SENDER_GATEWAY,
          { gateway_id: Number(gatewayId), target_gateway_id: Number(target) });
        button.disabled = false;
        button.textContent = "set as default controller";
        if (!result) {
          alert((ctx.api.lastError || {}).message || "The default controller could not be set.");
          ctx.api.lastError = null;
          return;
        }
        const busResult = (result.buses || [])[0] || {};
        const results = [...(busResult.results || []), ...(busResult.skipped || [])];
        const failed = results.filter((entry) =>
          ["error", "unsupported", "out_of_range", "yaml"].includes(entry.result));
        const written = results.filter((entry) => entry.result === "written").length;
        const already = results.filter((entry) => entry.result === "already_taught_in").length;
        const warning = failed.length
          ? "WARNING: The default could not be applied to every actuator.\n"
          : "";
        alert(`${warning}Default controller: ${result.target_gateway_name}\n`
          + `Checked: ${results.length}, taught in: ${written}, already present: ${already}, `
          + `failed/skipped: ${failed.length}`
          + (results.length ? `\n\n${results.map((entry) =>
            `${entry.address}  ${entry.sender_id || "-"}  -> ${entry.result}`
            + (entry.message ? ` (${entry.message})` : "")).join("\n")}` : ""));
        await this.load(ctx);
        ctx.requestContentRender();
      });
    });

    // which gateway switches an actuator - one picker per row (lib/sender_gateway.js)
    bindSenderPickers(ctx, root, async () => {
      await this.load(ctx);
      ctx.requestContentRender();
    });

    // remove one taught-in sender from the memory of an actuator
    root.querySelectorAll("button[data-delete-memory]").forEach((button) => {
      button.addEventListener("click", async (event) => {
        event.stopPropagation();        // the row itself highlights relations on a click
        const [gatewayId, busAddress, memoryLine, sensorId] =
          button.dataset.deleteMemory.split("|");
        if (!confirm(`Remove the sender ${sensorId} from the memory of this actuator?\n\n`
                     + "Whatever switches with that address stops switching this device. The "
                     + "line is only cleared if it really still holds this sender.\n\n"
                     + "The bus is locked for a moment.")) return;
        button.disabled = true;
        const result = await ctx.api.call(WS.BUS_DELETE_MEMORY_LINE, {
          gateway_id: Number(gatewayId), bus_address: Number(busAddress),
          memory_line: Number(memoryLine), sensor_id: sensorId,
        });
        button.disabled = false;
        if (!result) {
          alert((ctx.api.lastError || {}).message || "The entry could not be removed.");
          ctx.api.lastError = null;
          return;
        }
        await this.load(ctx);
        ctx.requestContentRender();
      });
    });

    // take over an unconfigured bus channel: open the editor prefilled
    const copyAllYaml = root.getElementById("copy-unknown-yaml");
    if (copyAllYaml) {
      copyAllYaml.addEventListener("click", () => {
        navigator.clipboard.writeText(this._unknownYaml || "");
        copyAllYaml.textContent = "copied";
        setTimeout(() => (copyAllYaml.textContent = "copy all as yaml"), 1500);
      });
    }

    root.querySelectorAll("button[data-unknown-yaml]").forEach((button) => {
      button.addEventListener("click", () => {
        navigator.clipboard.writeText(decodeURIComponent(button.dataset.unknownYaml));
        button.textContent = "copied";
        setTimeout(() => (button.textContent = "copy yaml"), 1500);
      });
    });

    root.querySelectorAll("button[data-unknown-details]").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        ctx.state.unknownDetails = button.dataset.unknownDetails;
        ctx.state.deviceDetails = null;
        ctx.state.gatewayDetails = null;
        ctx.requestContentRender(true);
      });
    });

    root.querySelectorAll("button[data-add-candidate]").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        const [address, eep, platform, model] = button.dataset.addCandidate.split("|");
        ctx.state.unknownDetails = null;
        ctx.openAdd({ address, wizard: "manual", suggestion: { eep, platform, name: model || "" } });
      });
    });

    root.querySelectorAll("button[data-add-bus]").forEach((button) => {
      button.addEventListener("click", () => {
        const [address, eep, platform, gatewayId] = button.dataset.addBus.split("|");
        ctx.openAdd({ address, gatewayId, wizard: "series14",
                      suggestion: { eep: eep || "", platform: platform || "light" } });
      });
    });

    root.querySelectorAll("[data-ha-device]").forEach((element) => {
      element.addEventListener("click", (event) => {
        event.stopPropagation();
        openInHomeAssistant(ctx, element.dataset.haDevice);
      });
    });

    // everything about one device in one popup - the same one the simple view uses
    root.querySelectorAll("button[data-device-details]").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();                  // the row itself toggles the relations
        ctx.state.gatewayDetails = null;
        ctx.state.deviceDetails = button.dataset.deviceDetails;
        ctx.requestContentRender(true);
      });
    });
    // ...and the same for a gateway: the bus headings and the wireless gateway rows
    root.querySelectorAll("button[data-gateway-details]").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        ctx.state.deviceDetails = null;
        ctx.state.gatewayDetails = button.dataset.gatewayDetails;
        ctx.requestContentRender(true);
      });
    });
    bindDetails(root, () => {
      ctx.state.deviceDetails = null;
      ctx.state.gatewayDetails = null;
      ctx.state.unknownDetails = null;
      ctx.requestContentRender(true);
    });

    root.querySelectorAll("button[data-edit-type]").forEach((button) => {
      button.addEventListener("click", (event) => {
        event.stopPropagation();
        const typeKey = button.dataset.editType;
        const selectedKeys = new Set((ctx.state.configuredDevices || [])
          .filter((device) => device.editable && this._deviceTypeKey(device) === typeKey)
          .map((device) => this._deviceKey(device)));
        ctx.state.editor = { mode: "type-select", typeKey, selectedKeys };
        ctx.state.deviceDetails = null;
        ctx.requestContentRender(true);
      });
    });

    root.querySelectorAll("th[data-sort]").forEach((header) => {
      header.addEventListener("click", () => {
        const column = header.dataset.sort;
        if ((ctx.state.configSort || "address") === column) {
          ctx.state.configSortDescending = !ctx.state.configSortDescending;
        } else {
          ctx.state.configSort = column;
          // newest first is the useful default for the activity columns
          ctx.state.configSortDescending = column === "count" || column === "last_seen";
        }
        ctx.requestContentRender(true);
      });
    });

    root.querySelectorAll("button[data-edit]").forEach((button) => {
      button.addEventListener("click", () => {
        const [platform, address, gatewayId] = button.dataset.edit.split("|");
        const device = (ctx.state.configuredDevices || []).find(
          (d) => d.platform === platform && d.address === address && String(d.gateway_id) === gatewayId);
        ctx.state.editor = {
          mode: "edit", platform, gatewayId: Number(gatewayId),
          values: device ? device.config : {}, originalAddress: address, error: null,
        };
        ctx.state.deviceDetails = null;           // the form replaces the popup
        ctx.requestContentRender(true);
      });
    });

    const editor = ctx.state.editor;
    if (!editor) return;

    if (editor.mode === "type-select") {
      root.querySelectorAll("input[data-type-instance]").forEach((input) => {
        input.addEventListener("change", () => {
          if (!editor.selectedKeys) editor.selectedKeys = new Set();
          if (input.checked) editor.selectedKeys.add(input.dataset.typeInstance);
          else editor.selectedKeys.delete(input.dataset.typeInstance);
        });
      });
      const closeTypeSelection = () => {
        ctx.state.editor = null;
        ctx.requestContentRender(true);
      };
      bindModal(root, closeTypeSelection, {
        closeId: "type-selection-close", doneId: "type-selection-cancel",
        backdrop: "[data-type-selection-backdrop]",
      });
      root.getElementById("type-selection-next")?.addEventListener("click", () => {
        const selected = (ctx.state.configuredDevices || []).filter((device) =>
          device.editable && editor.selectedKeys && editor.selectedKeys.has(this._deviceKey(device)));
        if (!selected.length) {
          alert("Select at least one device instance.");
          return;
        }
        const descriptor = ctx.state.deviceForm || { platforms: [] };
        const platform = descriptor.platforms.find((entry) => entry.platform === selected[0].platform);
        editor.mode = "multi";
        editor.platform = selected[0].platform;
        editor.gatewayId = selected[0].gateway_id;
        editor.selectedKeys = new Set(selected.map((device) => this._deviceKey(device)));
        editor.values = this._multiValues(platform || {}, selected);
        editor.error = null;
        ctx.requestContentRender(true);
      });
      return;
    }

    const platformSelect = root.getElementById("editor-platform");
    if (platformSelect) {
      platformSelect.addEventListener("change", (event) => {
        // keep the values which exist in both platforms (address, name, area, eep)
        editor.values = { ...readFields(root.getElementById("device-fields")) };
        editor.platform = event.target.value;
        editor.deviceType = null;       // templates belong to one platform
        editor.error = null;
        ctx.requestContentRender(true);
      });
    }
    const gatewaySelect = root.getElementById("editor-gateway");
    if (gatewaySelect) {
      gatewaySelect.addEventListener("change", (event) => {
        editor.gatewayId = Number(event.target.value);
        editor.values = { ...readFields(root.getElementById("device-fields")) };
        ctx.requestContentRender(true);
      });
    }

    // device template: prefills EEP + sender EEP of the selected device (from the backend
    // catalog). Values stay editable - the template only fills, it does not lock anything.
    const deviceTypeSelect = root.getElementById("editor-device-type");
    if (deviceTypeSelect) {
      deviceTypeSelect.addEventListener("change", (event) => {
        editor.values = { ...readFields(root.getElementById("device-fields")) };
        editor.deviceType = event.target.value || null;

        const descriptor = ctx.state.deviceForm || { platforms: [] };
        const platform = descriptor.platforms.find((p) => p.platform === editor.platform) || {};
        const template = (platform.device_types || []).find((t) => t.value === editor.deviceType);
        if (template) {
          editor.values.eep = template.eep;
          if (template.sender_eep) {
            editor.values.sender = { ...(editor.values.sender || {}), eep: template.sender_eep };
          }
          if (!editor.values.name) editor.values.name = template.hw_type;
        }
        editor.error = null;
        ctx.requestContentRender(true);
      });
    }

    // Decode the latest matching telegram in the backend with the currently selected EEP.
    const requestTelegramPreview = async () => {
      const addressField = root.querySelector('#device-fields [data-field="id"]');
      const address = String(addressField?.value || editor.values?.id || "").trim();
      const eep = String(editor.values?.eep || "").trim();
      const key = `${address.toUpperCase()}|${eep.toUpperCase()}`;
      if (!address || !eep || editor.telegramPreviewKey === key || editor.telegramPreviewLoading) return;
      editor.telegramPreviewKey = key;
      editor.telegramPreviewLoading = true;
      editor.telegramPreview = null;
      const result = await ctx.api.call(WS.LOG_PREVIEW, { address, eep });
      if (ctx.state.editor !== editor || editor.telegramPreviewKey !== key) return;
      editor.telegramPreviewLoading = false;
      editor.telegramPreview = result;
      ctx.requestContentRender(true);
    };
    const addressField = root.querySelector('#device-fields [data-field="id"]');
    addressField?.addEventListener("input", () => {
      editor.values = { ...editor.values, id: addressField.value };
      editor.telegramPreviewKey = null;
      editor.telegramPreviewLoading = false;
      requestTelegramPreview();
    });
    const eepField = root.querySelector('#device-fields [data-field="eep"]');
    eepField?.addEventListener("change", () => {
      editor.values = { ...editor.values, eep: eepField.value };
      editor.telegramPreviewKey = null;
      editor.telegramPreviewLoading = false;
      requestTelegramPreview();
    });
    requestTelegramPreview();

    // the ways out of the popup: Cancel, the × of its head, a click next to the card. The
    // typed values are dropped in all three - the form is not saved on the way out
    const closeEditor = () => {
      ctx.state.editor = null;
      ctx.requestContentRender(true);
    };
    bindModal(root, closeEditor, {
      closeId: "editor-close", doneId: "editor-cancel", backdrop: "[data-editor-backdrop]",
    });

    if (editor.mode === "multi") {
      root.querySelectorAll("#device-fields [data-field]").forEach((input) => {
        input.addEventListener("input", () => { input.dataset.dirty = "true"; });
        input.addEventListener("change", () => { input.dataset.dirty = "true"; });
      });
    }

    root.getElementById("editor-save")?.addEventListener("click", async () => {
      const device = readFields(root.getElementById("device-fields"));
      if (editor.mode === "multi") {
        const changes = this._readMultiChanges(root.getElementById("device-fields"), editor);
        const selected = (ctx.state.configuredDevices || []).filter((entry) =>
          editor.selectedKeys && editor.selectedKeys.has(this._deviceKey(entry)));
        if (!Object.keys(changes).length) {
          alert("No fields were changed.");
          return;
        }
        let failed = null;
        for (const entry of selected) {
          const result = await ctx.api.call(WS.DEVICE_UPDATE, {
            gateway_id: entry.gateway_id, platform: entry.platform, address: entry.address,
            device: this._mergeDevicePatch(entry.config, changes),
          });
          if (!result) {
            failed = (ctx.api.lastError || {}).message || `Could not update ${entry.address}.`;
            break;
          }
          ctx.api.lastError = null;
        }
        if (!failed) {
          ctx.state.editor = null;
          await this.load(ctx);
          ctx.requestRender();
        } else {
          editor.error = failed;
          ctx.api.lastError = null;
          ctx.requestContentRender(true);
        }
        return;
      }
      const payload = {
        gateway_id: editor.gatewayId,
        platform: editor.platform,
        device,
      };
      const result = editor.mode === "add"
        ? await ctx.api.call(WS.DEVICE_ADD, payload)
        : await ctx.api.call(WS.DEVICE_UPDATE, { ...payload, address: editor.originalAddress });

      if (result) {
        ctx.state.editor = null;
        ctx.api.lastError = null;
        await this.load(ctx);
        ctx.requestRender();
      } else {
        editor.values = device;
        editor.error = (ctx.api.lastError || {}).message || "Could not save the device.";
        ctx.api.lastError = null;
        ctx.requestContentRender(true);
      }
    });
  },

  /** Target of ctx.openAdd: preserve the existing descriptor form with wizard prefill. */
  openAdd(ctx, options) {
    const suggestion = options.suggestion || {};
    const values = {};
    if (options.address) {
      values.id = options.address;
      values.eep = suggestion.eep || "";
    }
    if (suggestion.name) values.name = suggestion.name;
    ctx.state.editor = {
      mode: "add",
      platform: suggestion.platform || "binary_sensor",
      gatewayId: options.gatewayId !== null && options.gatewayId !== undefined
        ? options.gatewayId : this._defaultGatewayId(ctx),
      ...(suggestion.name && suggestion.eep ? { deviceType: `${suggestion.name}|${suggestion.eep}` } : {}),
      values,
      error: null,
    };
    ctx.requestContentRender(true);
  },

  _defaultGatewayId(ctx) {
    const gateways = (ctx.state.deviceForm || {}).gateways || [];
    return gateways.length ? gateways[0].id : null;
  },

  /** Teach-in hint of the selected device template (PCT14 function group / key function). */
  _deviceTypeHint(platform, deviceType) {
    if (!deviceType) return "";
    const template = (platform.device_types || []).find((t) => t.value === deviceType);
    if (!template) return "";
    const parts = [];
    if (template.pct14_function_group) {
      parts.push(`teach-in: PCT14 group ${template.pct14_function_group}, function ${template.pct14_key_function}`);
    }
    if (template.address_count > 1) parts.push(`occupies ${template.address_count} addresses`);
    return parts.join(" - ");
  },

  _deviceKey(device) {
    return `${device.platform}|${device.address}|${device.gateway_id}`;
  },

  /** A type is the device profile, not the user-editable name or address. */
  _deviceTypeKey(device) {
    const ctx = this._typeContext || {};
    const sender = device.sender || {};
    const config = device.config || {};
    const model = config.device_type || this._busDeviceType(ctx, device)
      || this._catalogDeviceType(ctx, device) || "";
    return model || [device.platform, device.eep || "", sender.eep || ""].join("|");
  },

  _busDeviceType(ctx, device) {
    if (!String(device.address || "").toUpperCase().startsWith("00-00-00-")) return "";
    const position = parseInt(String(device.address).split("-").pop(), 16);
    if (!Number.isFinite(position)) return "";
    const members = ((ctx.state || {}).busMembers || {}).members || [];
    const candidates = members.filter((member) => String(member.gateway_id) === String(device.gateway_id)
      && member.device_class && !member.is_fam
      && position >= Number(member.bus_address || 0)
      && position < Number(member.bus_address || 0) + Number(member.channel_count || 1));
    return candidates.length ? String(candidates[0].device_class) : "";
  },

  _catalogDeviceType(ctx, device) {
    const name = String(device.name || "").toLowerCase();
    if (!name) return "";
    const platform = ((ctx.state || {}).deviceForm || {}).platforms || [];
    const templates = platform.find((entry) => entry.platform === device.platform)?.device_types || [];
    const match = templates.filter((template) => template.hw_type
      && name.includes(String(template.hw_type).toLowerCase()))
      .sort((left, right) => String(right.hw_type).length - String(left.hw_type).length)[0];
    return match ? String(match.hw_type) : "";
  },

  _sameValue(left, right) {
    if (left === undefined || left === null || left === "") left = null;
    if (right === undefined || right === null || right === "") right = null;
    return JSON.stringify(left) === JSON.stringify(right);
  },

  _mixedFieldValue(field, devices) {
    const values = devices.map((device) => (device.config || {})[field.name]);
    if (field.type === "group") {
      const group = {};
      for (const child of field.fields || []) {
        const childValue = this._mixedFieldValue(child, values.map((value) => ({
          config: value && typeof value === "object" ? value : {},
        })));
        if (childValue !== undefined) group[child.name] = childValue;
      }
      return Object.keys(group).length ? group : undefined;
    }
    const first = values[0];
    return values.every((value) => this._sameValue(value, first)) ? first : MIXED_VALUE;
  },

  _multiValues(platform, devices) {
    const values = {};
    for (const field of platform.fields || []) {
      const value = this._mixedFieldValue(field, devices);
      if (value !== undefined) values[field.name] = value;
    }
    return values;
  },

  _multiFormFields(fields) {
    return (fields || []).map((field) => field.type === "group"
      ? { ...field, fields: this._multiFormFields(field.fields) }
      : field.name === "id" ? { ...field, disabled: true,
        help: "The address identifies each instance and is not changed in a type edit." } : field);
  },

  _valueAt(values, path) {
    return path.reduce((current, key) => current === undefined || current === null
      ? undefined : current[key], values);
  },

  _putValue(values, path, value) {
    let target = values;
    path.slice(0, -1).forEach((key) => {
      target[key] = target[key] || {};
      target = target[key];
    });
    target[path[path.length - 1]] = value;
  },

  _readMultiChanges(root, editor) {
    const current = readFields(root);
    const changes = {};
    root.querySelectorAll("[data-field]").forEach((input) => {
      const path = input.dataset.field.split(".");
      if (path[0] === "id") return;
      const oldValue = this._valueAt(editor.values || {}, path);
      const newValue = this._valueAt(current, path);
      const dirty = input.dataset.dirty === "true";
      if (!dirty && (input.dataset.mixed === "true" || this._sameValue(oldValue, newValue))) return;
      this._putValue(changes, path, newValue === undefined ? null : newValue);
    });
    return changes;
  },

  _mergeDevicePatch(existing, changes) {
    const merge = (left, right) => {
      const result = { ...(left && typeof left === "object" && !Array.isArray(left) ? left : {}) };
      for (const [key, value] of Object.entries(right || {})) {
        result[key] = value && typeof value === "object" && !Array.isArray(value)
          ? merge(result[key], value) : value;
      }
      return result;
    };
    return merge(existing || {}, changes);
  },

  _filtered(ctx) {
    return (ctx.state.configuredDevices || []).filter((device) => {
      if (ctx.state.onlySilent && activityOf(device)) return false;
      return matchesFilter(ctx.state.configFilter, [
        device.address, device.external_address, device.name, device.eep, device.platform,
        device.area, device.gateway_name, device.source,
      ]);
    });
  },
};
