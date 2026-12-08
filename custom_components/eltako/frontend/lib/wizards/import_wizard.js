/**
 * G3 "Import files" and G4 "Restore a backup" (spec §5.7). One or more .xml (PCT14), .eodm or
 * YAML files → per-file preview (eltako/config/import with dry_run) → confirm → import.
 * Nothing is written before the confirm button, whose label names the effect.
 *
 * G4 adds the mode: Extend (default) or Delete first. Delete first runs eltako/config/remove_all
 * (devices and gateways created in the web UI; configuration.yaml stays untouched) only after
 * the "I understand" checkbox, and offers to download a backup before.
 *
 * Interim limits of part 1 (backend of v2.2.x): the preview is per gateway, not per device
 * (no New/Changed/Conflict per row), and every file is imported with its own call.
 */
import { WS } from "../api.js";
import { escapeHtml, icon } from "../utils.js";
import { renderWizardFrame } from "./wizard_shell.js";
import { IMPORT_ACCEPT } from "./catalog.js";

const STRINGS = {
  importTitle: "Import a PCT14 project or configuration",
  restoreTitle: "Restore a backup",
  importSteps: ["Choose files", "Check preview", "Import"],
  restoreSteps: ["Choose files", "Mode", "Check preview", "Restore"],
  dropTitle: "Drop the files here",
  dropImport: "PCT14 export (.xml, one per FAM14 bus – several at once are fine, e.g. EG, 1.OG, 2.OG), "
    + "EnOcean Device Manager (.eodm) or YAML. Nothing is changed yet – you see a preview first.",
  dropRestore: "One or more backups exported by this integration (YAML), or .eodm / PCT14 files. "
    + "Nothing is changed yet – you see a preview first.",
  choose: "Choose files …",
  reading: "Reading the files …",
  noFiles: "No file chosen yet.",
  readError: "Cannot read this file",
  modeTitle: "What should happen with the current configuration?",
  extend: "Extend (recommended)",
  extendHint: "Keeps everything that is configured and adds what is new. Gateways which already exist are skipped.",
  replace: "Delete first, then restore",
  replaceHint: "Removes every device and gateway created in the web UI first. Devices in configuration.yaml "
    + "and the memories of the actuators stay untouched.",
  understand: "I understand that the devices and gateways of the web UI are removed first.",
  backupFirst: "Download a backup first",
  previewFile: "File",
  previewGateway: "Gateway",
  previewDevices: "Devices",
  previewState: "Becomes",
  stateNew: "new",
  stateSkipped: "already configured – skipped",
  notes: "Notes",
  unknown: "unknown addresses kept as unknown",
  importButton: (n) => `Import ${n} device${n === 1 ? "" : "s"}`,
  restoreButton: (n) => `Restore ${n} device${n === 1 ? "" : "s"}`,
  nothingToDo: "Nothing to import – every gateway in these files is already configured.",
  next: "Continue",
  back: "Back",
  cancel: "Cancel",
  done: "Done",
  working: "Importing …",
  doneTitle: (g, d, u) => `Imported ${g} gateway(s), ${d} device(s) and ${u} unknown address(es).`,
  nextSteps: "Next: Home Assistant's sender addresses still have to be taught into the bus actuators – "
    + "use “Check & teach in configured senders” on the Devices page (or step 2 of the setup guide).",
  noteImport: "Nothing is written into any device during the import.",
  noteRestore: "Nothing is changed before you confirm on the preview.",
  failed: "The import stopped",
};

const steps = (mode) => (mode === "restore" ? STRINGS.restoreSteps : STRINGS.importSteps);

/** step indices per mode */
const STEP = {
  import: { files: 0, preview: 1, done: 2 },
  restore: { files: 0, mode: 1, preview: 2, done: 3 },
};

function totals(files) {
  let devices = 0; let gateways = 0; let unknown = 0;
  for (const file of files) {
    if (!file.preview) continue;
    unknown += file.preview.unknown_count || 0;
    for (const gateway of file.preview.gateways || []) {
      if (gateway.already_configured) continue;
      gateways += 1;
      devices += gateway.device_count || 0;
    }
  }
  return { devices, gateways, unknown };
}

export const IMPORT_VIEW = {
  render(w) {
    const s = w.s;
    s.files = s.files || [];
    s.step = s.step || 0;
    const restore = s.mode === "restore";
    const at = STEP[s.mode];
    let body = "";
    let actions = "";
    if (s.step === at.files) {
      body = this.filesStep(s);
      const ready = s.files.length && s.files.every((file) => file.preview) && !s.reading;
      actions = `<button class="action" data-wz-action="close">${STRINGS.cancel}</button>
        <button class="action primary" data-wz-action="next" ${ready ? "" : "disabled"}>${STRINGS.next}</button>`;
    } else if (restore && s.step === at.mode) {
      body = this.modeStep(s);
      const ok = s.replace ? !!s.understood : true;
      actions = `<button class="action" data-wz-action="close">${STRINGS.cancel}</button>
        <button class="action primary" data-wz-action="next" ${ok ? "" : "disabled"}>${STRINGS.next}</button>`;
    } else if (s.step === at.preview) {
      body = this.previewStep(s);
      const sum = totals(s.files);
      const label = restore ? STRINGS.restoreButton(sum.devices) : STRINGS.importButton(sum.devices);
      const possible = sum.gateways > 0 || sum.unknown > 0 || (restore && s.replace);
      actions = `<button class="action" data-wz-action="close">${STRINGS.cancel}</button>
        <button class="action ${restore && s.replace ? "danger" : "primary"}" data-wz-action="apply"
                data-busy-block="bus" ${possible && !s.working ? "" : "disabled"}>
          ${s.working ? STRINGS.working : escapeHtml(label)}</button>`;
    } else {
      body = this.doneStep(s);
      actions = `<button class="action primary" data-wz-action="close">${STRINGS.done}</button>`;
    }
    return renderWizardFrame({
      title: restore ? STRINGS.restoreTitle : STRINGS.importTitle,
      steps: steps(s.mode), current: s.step, back: s.step > 0 && s.step < at.done && !s.working,
      body, note: escapeHtml(restore ? STRINGS.noteRestore : STRINGS.noteImport), actions,
    });
  },

  filesStep(s) {
    const list = s.files.length ? `
      <table class="wz-table"><thead><tr><th>${STRINGS.previewFile}</th><th>Format</th><th>${STRINGS.previewDevices}</th></tr></thead>
      <tbody>${s.files.map((file) => `<tr>
        <td class="mono">${escapeHtml(file.name)}</td>
        <td>${file.error ? `<span class="tag">${escapeHtml(STRINGS.readError)}</span>` : escapeHtml((file.preview || {}).format || "…")}</td>
        <td>${file.error ? escapeHtml(file.error) : file.preview
          ? (file.preview.gateways || []).reduce((n, g) => n + (g.device_count || 0), 0) : "…"}</td>
      </tr>`).join("")}</tbody></table>` : `<div class="hint">${STRINGS.noFiles}</div>`;
    return `
      <div class="wz-drop ${s.dragOver ? "over" : ""}" data-wz-drop>
        <div style="font-size:1.8rem">${icon("mdi:file-upload-outline", "⇪")}</div>
        <h3>${STRINGS.dropTitle}</h3>
        <p>${escapeHtml(s.mode === "restore" ? STRINGS.dropRestore : STRINGS.dropImport)}</p>
        <label class="action primary" style="cursor:pointer">${STRINGS.choose}
          <input type="file" multiple accept="${IMPORT_ACCEPT}" data-wz-field="files" hidden /></label>
      </div>
      ${s.reading ? `<div class="hint">${STRINGS.reading}</div>` : ""}
      ${list}`;
  },

  modeStep(s) {
    return `
      <div class="wz-section-label">${STRINGS.modeTitle}</div>
      <label class="wz-panel ${!s.replace ? "ok" : ""}" style="display:flex;gap:10px;cursor:pointer">
        <input type="radio" name="wz-mode" value="extend" data-wz-field="mode_choice" ${!s.replace ? "checked" : ""} />
        <span><b>${STRINGS.extend}</b><br><small class="hint">${STRINGS.extendHint}</small></span></label>
      <label class="wz-panel ${s.replace ? "warn" : ""}" style="display:flex;gap:10px;cursor:pointer">
        <input type="radio" name="wz-mode" value="replace" data-wz-field="mode_choice" ${s.replace ? "checked" : ""} />
        <span><b>${STRINGS.replace}</b><br><small class="hint">${STRINGS.replaceHint}</small></span></label>
      ${s.replace ? `
        <label class="check"><input type="checkbox" data-wz-field="understood" ${s.understood ? "checked" : ""} />
          ${STRINGS.understand}</label>
        <div><button class="action" data-wz-action="backup">${icon("mdi:download", "⇩")} ${STRINGS.backupFirst}</button>
          ${s.backupDone ? `<span class="hint"> ✓ downloaded</span>` : ""}</div>` : ""}`;
  },

  previewStep(s) {
    const rows = s.files.flatMap((file) => (file.preview.gateways || []).map((gateway) => `<tr>
      <td class="mono">${escapeHtml(file.name)}</td>
      <td>${escapeHtml(gateway.name || gateway.device_type)} <span class="hint mono">${escapeHtml(gateway.device_type)} · ${escapeHtml(gateway.base_id || "")}</span></td>
      <td>${gateway.device_count || 0}</td>
      <td>${gateway.already_configured && !s.replace
        ? `<span class="tag">${STRINGS.stateSkipped}</span>` : `<span class="tag taught">${STRINGS.stateNew}</span>`}</td>
    </tr>`));
    const notes = s.files.flatMap((file) => (file.preview.warnings || []).map((warning) => `${file.name}: ${warning}`));
    const sum = totals(s.files);
    return `
      ${s.replace ? `<div class="wz-panel warn">${escapeHtml(STRINGS.replaceHint)}</div>` : ""}
      <table class="wz-table"><thead><tr><th>${STRINGS.previewFile}</th><th>${STRINGS.previewGateway}</th>
        <th>${STRINGS.previewDevices}</th><th>${STRINGS.previewState}</th></tr></thead>
        <tbody>${rows.join("")}</tbody></table>
      ${sum.unknown ? `<div class="hint">${sum.unknown} ${STRINGS.unknown}</div>` : ""}
      ${!sum.gateways && !sum.unknown && !s.replace ? `<div class="wz-panel warn">${STRINGS.nothingToDo}</div>` : ""}
      ${notes.length ? `<div class="wz-panel"><b>${STRINGS.notes}</b><ul>${notes.map((note) =>
        `<li>${escapeHtml(note)}</li>`).join("")}</ul></div>` : ""}
      ${s.error ? `<div class="wz-panel error"><b>${STRINGS.failed}:</b> ${escapeHtml(s.error)}</div>` : ""}`;
  },

  doneStep(s) {
    const r = s.result || {};
    return `
      <div class="wz-panel ok">${escapeHtml(STRINGS.doneTitle(r.created_gateways || 0, r.created_devices || 0,
        r.imported_unknown || 0))}</div>
      ${(r.warnings || []).length ? `<div class="wz-panel"><b>${STRINGS.notes}</b><ul>${r.warnings.map((note) =>
        `<li>${escapeHtml(note)}</li>`).join("")}</ul></div>` : ""}
      <div class="hint">${escapeHtml(STRINGS.nextSteps)}</div>`;
  },

  async readFiles(w, fileList) {
    const s = w.s;
    const ctx = w.ctx();
    s.files = Array.from(fileList || []).map((file) => ({ name: file.name, file }));
    s.reading = true;
    w.render();
    for (const entry of s.files) {
      try {
        entry.content = await entry.file.text();
        const preview = await ctx.api.call(WS.CONFIG_IMPORT, { content: entry.content, dry_run: true });
        if (preview) entry.preview = preview;
        else entry.error = (ctx.api.lastError || {}).message || "unknown error";
      } catch (err) {
        entry.error = String(err && err.message ? err.message : err);
      }
      ctx.api.lastError = null;
    }
    s.files = s.files.filter((entry) => entry.preview || entry.error);
    // a file which cannot be read is listed with its reason, but cannot be imported
    s.files.forEach((entry) => { if (entry.error) entry.preview = null; });
    s.reading = false;
    w.render();
  },

  onField(w, name, value) {
    const s = w.s;
    if (name === "files") { this.readFiles(w, value); return; }
    if (name === "mode_choice") { s.replace = value === "replace"; s.understood = false; w.render(); return; }
    if (name === "understood") { s.understood = !!value; w.render(); return; }
  },

  onDrag(w, event) {
    const zone = /** @type {Element} */ (event.target).closest && event.target.closest("[data-wz-drop]");
    if (!zone) return;
    event.preventDefault();
    if (event.type === "dragover") {
      if (!w.s.dragOver) { w.s.dragOver = true; zone.classList.add("over"); }
    } else if (event.type === "dragleave") {
      w.s.dragOver = false; zone.classList.remove("over");
    } else if (event.type === "drop") {
      w.s.dragOver = false;
      this.readFiles(w, event.dataTransfer ? event.dataTransfer.files : []);
    }
  },

  actions: {
    back(w) {
      if (w.s.step === 0) { w.go("menu"); return; }
      w.s.step -= 1; w.s.error = null; w.render();
    },
    next(w) {
      const s = w.s;
      // a file with an error stays out of the import
      if (s.step === 0) s.files = s.files.filter((file) => file.preview);
      s.step += 1; w.render();
    },
    async backup(w) {
      const ctx = w.ctx();
      const exported = await ctx.api.call(WS.CONFIG_EXPORT);
      if (!exported) { w.s.error = (ctx.api.lastError || {}).message || "Export failed"; ctx.api.lastError = null; w.render(); return; }
      const blob = new Blob([exported.content], { type: "application/yaml;charset=utf-8" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = exported.filename || "eltako-backup.yaml";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      w.s.backupDone = true;
      w.render();
    },
    async apply(w) {
      const s = w.s;
      const ctx = w.ctx();
      if (ctx.isBusy("bus")) { s.error = ctx.busyReason("bus"); w.render(); return; }
      s.working = true; s.error = null; w.render();
      const result = { created_gateways: 0, created_devices: 0, imported_unknown: 0, warnings: [] };
      try {
        if (s.mode === "restore" && s.replace) {
          const removed = await ctx.api.call(WS.CONFIG_REMOVE_ALL);
          if (!removed) throw new Error((ctx.api.lastError || {}).message || "Removing the configuration failed.");
          s.changed = true;
          result.warnings.push(`Removed ${removed.removed_devices || 0} device(s) and ${removed.removed_gateways || 0} gateway(s) first.`);
        }
        for (const file of s.files) {
          const applied = await ctx.api.call(WS.CONFIG_IMPORT, { content: file.content, dry_run: false });
          if (!applied) throw new Error(`${file.name}: ${(ctx.api.lastError || {}).message || "unknown error"}`);
          s.changed = true;
          result.created_gateways += applied.created_gateways || 0;
          result.created_devices += applied.created_devices || 0;
          result.imported_unknown += applied.imported_unknown || 0;
          result.warnings.push(...(applied.warnings || []).map((warning) => `${file.name}: ${warning}`));
        }
        s.result = result;
        s.step = STEP[s.mode].done;
      } catch (err) {
        s.error = String(err && err.message ? err.message : err);
      }
      ctx.api.lastError = null;
      s.working = false;
      w.render();
    },
  },
};
