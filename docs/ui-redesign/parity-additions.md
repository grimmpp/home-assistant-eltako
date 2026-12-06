# Parity additions (Phase 0)

Functions of v2.2.4 that the spec's parity matrix (§3) does not list. They are **must-keep**
exactly like the matrix rows (AGENT-INSTRUCTIONS §3.1). Each block is taken from
`inventory-v2.2.4.md`; the IDs in `parity-checklist.md` refer to these blocks
(`PA-<part>`). Wording is the inventory's, items are not deduplicated across parts.


## PA-1 – Shell and lib modules

- No storage keys. User-visible: automatic redirect to the panel after install. **NOT IN MATRIX.**

---

#### 14 NOT IN MATRIX (must-keep candidates)
Shell / runtime contract:
1. Simple/Expert mode switch in the nav (icons `mdi:view-grid-outline`/`mdi:tune-variant`, glyphs ▦/⚙, tooltips, `aria-pressed`), persisted in `localStorage["eltako-panel-mode"]`, defaults user/expert (HA/standalone). (Spec §2.2, no matrix row.)
2. Hash deep links `#/<id>`; bookmark wins over stored mode; cross-mode `navigate`/`setMode(mode, pageId)` switches mode automatically; unknown id → mode home; `?…` suffix ignored; back/forward via `hashchange`.
3. URL access to pages hidden by `visible()` still works (e.g. `#/tests` when `enable_test_page` is off) – decide keep or close.
4. `standaloneOnly` page filtering via `window.eltakoStandalone` (control, configurations absent in HA).
5. Nav badges: home = number of unknown devices; simulation = simulated device count.
6. Header: HA menu button / ☰ fallback firing `hass-toggle-menu` (phone navigation out of the panel); version `vX.Y.Z`; pre-release pill with exact tooltip; logo with png fallback then hide; watermark via `--eltako-watermark`.
7. Page head (`title`, `subtitle`, `renderStatus` pills – used by telegrams, radio, reception).
8. Toolbar built once per page visit (filter focus/caret preserved) and hidden for `needsRecording` pages when recording is off.
9. Global "Websocket request failed" notice showing command + message after any failed call (`api.lastError`).
10. Render error boundary "Cannot display this page" with stack trace.
11. "EnOcean telegram recording is disabled" notice with backend hint, YAML snippet and docs link.
12. Frontend version poll 5 s + automatic full reload on change.
13. Live telegram buffer 500 newest-first; pause drops telegrams entirely; `logInfo.total_count` increment; only the active page gets `onTelegram`; subscription skipped if recording disabled at panel start (no re-subscribe without reload).
14. `loadRecentTelegrams` with `limit: 500`.
15. Activity banner on every page: exact wording per job kind/reason, "since …" duration, "N things are running", per-bus scan rows (position/memory/attempt/percent bar), wait hint text, cancel per bus + "cancel & release <gateway>" when several, "releasing…" state, alerts "Nothing was running on the bus - it was already free." / "The bus could not be released.".
16. Adaptive activity poll (2 s busy / 10 s idle) and one automatic page reload when the last job finishes.
17. `data-busy-block` locking with tokens `any|bus|detection|gateway:<id>`, tooltip "Not possible right now: … Please wait until it is done.", original title restored, `cursor: wait`; re-applied after every content render.
18. `ctx.refreshActivity()`, plus `ctx.isBusy()` / `ctx.busyReason()` (exposed, currently unused – keep in ctx contract).
19. `isEditing` contract incl. the hard-coded guards `state.editor`, `state.gatewayEditor`, `state.sendForm`; scope = refresh tick + post-activity reload only.
20. Per-page refresh intervals: overview 5 s, control 3 s, devices 15 s, configurations 10 s, statistics 5 s, reception 3 s, logs 4 s, simulation 20 s; home/radio/telegrams none.
21. Scroll preservation of `<main>` and inner `.table-wrapper, .dt-log, .detail-drawer, pre` (index-keyed) and of the nav's horizontal scroll (drawer part effectively ineffective, see 1.14).
22. Drawer/popup outlet: `aside.detail-drawer` and `aside.modal-overlay` moved into `#drawer-outlet` (HA transform workaround).
23. Page lifecycle hooks: `load`, `leave`, `afterRender`, `bind`, `bindToolbar`, `onTelegram`; cleanup on disconnect.
24. `requestRender` (rAF-coalesced full) vs `requestContentRender(immediately)` (content only).
25. Shared in-memory `state` survives page switches (filters, sort, radio window, etc.).
26. All page styles injected into the shell shadow root.
Onboarding:
27. One-time auto-redirect to the panel after installation (`eltako/onboarding/consume`), waiting for HA dialogs to close, not repeated on reload/multi-tab.
Lib-level behaviour:
28. Gateway details popup (Status, Number, Model, Connection, Base id, Protocol, Baud rate, Reconnects by itself, Devices on it, Simulated, offline warning) – used in home and devices; matrix only names device details (H9).
29. Unknown-address popup details: candidate list with confidence tags, decoded preview, and one-click add per EEP **and per catalog model** (`data-add-candidate="address|eep|platform|hw_type"`) – refinement of T3/ST1.
30. "Open in Home Assistant" also in the devices page details and overview gateway list ("open device") – H10 only names home.
31. YAML-declared device note "can only be changed there" and `editable` gating of edit actions/sender picker.
32. Form engine semantics: locked (🔒, still submitted) fields, required `*`, help text, combo free text with suggestions, int_list, address uppercase, nested groups, empty values dropped so backend defaults apply, **multi-device edit with "— different values —" (MIXED_VALUE)**.
33. Sender picker details: bus actuator writes immediately on change (with confirm + revert), wireless shows "teach in" button, "own address" option, "· bus" marker with base-id tooltip, and the result report (`describeAssignResult`: updated/failed/left alone/bus errors).
34. Telegram field descriptors: conditional field sets, choice dropdowns, units, help tooltips, profile defaults.
35. Icon glyph fallback when `ha-icon` is absent (standalone runtime).
36. CSV format: `;` delimiter, quoting rules; download filenames with `timestampForFilename()`.
37. Decoded-value chips hide `false` and show "+N".
38. Theming: HA theme variables, brand tokens, dark-mode accent switch, translucent tables over watermark.
39. Mobile ≤640 px: icon-only nav except active, sticky mode switch, horizontal nav scroll.
40. Visual signals used across pages: loud `.tag.simulated` "⚗" + `tr.simulated-row` stripe (simulated never mistaken for real), source tags yaml/ui, telegram row flash, relation highlight, `.stale`.
41. API semantics: `api.call` never throws, returns null + `lastError`; WS constants defined but unused (`CONFIGURED_GATEWAYS`, `USB_PORTS`, `MANIFEST`, `STANDALONE_CONFIG_SWITCH`); raw-string commands outside `WS` (`eltako/device_tests/*`, `eltako/entities/*`).
42. Type gaps: `IntegrationInfo.prerelease` and `Page.bind` (and, uncommitted, `Page.navLabel`) missing in `types.d.ts`.


## PA-2 – home, control, configurations

#### A.16 NOT IN MATRIX (home): must-keep candidates
1. **Nav badge** = number of unknown senders (`badge()`). Contract-relevant.
2. **No-gateway state** (`_renderNoGateway`): notice `No gateway yet`, `Search devices` button, `Switch to expert mode` button. H11/H12 only partly cover this.
3. **Summary tiles** in v2.2.4: `Devices`, `Reported today`, **`Never reported`** (warn + hint `check address and type in the expert mode`), `Gateways connected n/m`. Spec §4 KPI row replaces "Never reported" with "need attention". Keep the never-reported count somewhere.
4. **Gateway details popup** (rows Status/Number/Model/Connection/Base id/Protocol/Baud rate/Reconnects by itself/Devices on it/Simulated). H15 names only the cards.
5. **Orphan gateway card → `Open expert mode`** (jump to the overview to set it up again or remove it).
6. **Add device modal itself**: gateway select, platform select, optional device template (prefills EEP, sender EEP, name), backend `fields`, server-side validation errors shown inline, "no form definition" fallback. H17 mentions only the "+ Add device" button.
7. **Sender-id auto-suggestion** `_fillSenderId` (00-00-B0-xx for bus position, base_id+n for wireless, avoids used ids). It re-suggests when the address changes.
8. **Discovered-card prefill format** (address, eep, platform, name = hw_type or `Device <addr>`), and the filter that only lists unknown devices **with** `suggested.platform`.
9. **Auto-discovery on telegram**: an unknown address triggers a debounced (2 s) statistics reload and the card appears without a reload. Suppressed while the editor is open.
10. **`onTelegram` updates sender activity separately** (`sender_activity` vs `activity`).
11. **Detection polling** fills the list during the run (`devices_added` delta), plus the final reload.
12. **Busy locking of the 4 search buttons** (`_syncDetectButton`) and **optimistic running state** while the start is pending.
13. **Plug & play refused messages** (`already_running`, switched off in settings, generic error).
14. **Detection report details**: skipped devices with reason tooltip, `senders_taught_in` count sentence, gateways added, devices added, `gateways_suggested` → "confirm in the expert mode", `Search again`. H14 says only "progress + report".
15. **`_waitForGateways`** wait text `The gateways are reloading - waiting for them to connect`, bounded to 30 s, target = counts before removal. H18 says only "waits for gateways".
16. **"Nothing to remove" alerts** of the reset (YAML-only, or no devices).
17. **YAML devices**: `from configuration.yaml` note on the card, no rename/remove/teach-in, note in the details popup, footer hint on the page.
18. **Simulated markers** (`simulated` tag + `.simulated-card` border) on device and gateway cards.
19. **Silent card style** (dashed border for never-reported devices and disconnected gateways).
20. **Per-entity chips** for all entities of a device (multi-entity devices show every value, e.g. temperature + humidity). Chips stay hidden until a value arrives. Spec 4.4 shows only one main chip + secondary values in the status line, so watch for loss.
21. **Teach-in popup choice rules** (bus device keeps its own bus gateway first; YAML, sensor or no `sender.eep` → no teach-in), bus vs wireless wording and button label, `alert(describeAssignResult)` result text (per-device `address previous -> new` list, failed actuators named).
22. **Step 4 "done" detection logic** and **preselection of the current owner gateway**. H13 names only the button.
23. **"Teach-in" result + reload** after `sender_gateway`.
24. **Close semantics**: ×, Close, backdrop. One popup at a time. `leave()` clears the details popup so it is gone on return.
25. **Rename keeps the rest of the config** and deletes `area` when emptied. The info line points to the expert mode for address/type/EEP.
26. **Standalone service fallback** `eltako/entities/call` when `hass.callService` is missing, plus the error alert `Could not switch <entity>: <msg>`.
27. **Footer hint** about configuration.yaml.

---

#### B.9 NOT IN MATRIX (control): must-keep details under C1
1. `standaloneOnly` plus visibility in **both** modes (user and expert).
2. Text filter on name/entity_id.
3. Type-bar semantics: per-kind counts, hidden empty kinds, defaults (sensors and teach-in off), `All` and `Reset`, legacy `controlShowSensors` / `controlShowTeachInButtons` honoured.
4. Row order by use (platform order before name).
5. Per-platform controls: dimmer slider 0–255, cover position slider, climate target input with min/max, HVAC mode select, select options, button Press.
6. Live state via `eltako/entities/subscribe`, plus a 3 s refresh guarded by `isEditing`.
7. Per-row **Message** cell with call errors and teach-in / send results.
8. Teach-in button only when not taught in; the `(missing)` variant with an explanatory tooltip; no confirm.
9. Sender-vs-device telegram choice, `sendable===false` suppression, values remembered across refreshes.

---

#### C.8 NOT IN MATRIX (configurations): must-keep details under K1
1. **Empty configuration** pseudo-row with `Load` (`load_empty`). K1 does not name it.
2. **Browser-managed folder mode** (File System Access API: pick, read, write, delete; descriptions parsed client-side; counts not computed).
3. **Server storage path field + `Use folder`** vs `Choose folder…`.
4. **Loading overlay** during a runtime restart, then a full page reload.
5. Per-row description + gateway/device/platform counts, plus the hint about the `description` YAML field.
6. Known-configurations count card.
7. Restart-warning confirms (texts above).

---


## PA-3 – overview, devices

#### NOT IN MATRIX: user-visible or contract-relevant functions (must-keep candidates)

**Overview**

1. **8 KPI cards**: `Gateways`, `Devices`, `Entities`, `Telegrams recorded`, `Telegrams / min`, `Addresses seen`, `Unknown addresses`, `Recording since`. They have warn states and the `recording disabled` fallback. §6 KPI tiles replace them only partly: "Recording since", "Telegrams recorded" and "Addresses seen" would be lost.
2. **Recording-disabled notice** with the `hint` and the YAML snippet (`log_enocean_telegrams`, `telegram_log_filename`).
3. **PnP switch meta**: interval text (`once a day`, `hourly`, `every N min`, …), `last run … ago`, `detection is switched off`. The switch is disabled while running. Switching on starts a run immediately; switching off does not.
4. **PnP "New gateway(s)" report lines** with pill `set up` / `entry not created`.
5. **PnP warnings block** (`N warning(s)`) and **skipped block** with reasons. O3 says "reports", so make these explicit.
6. **Optimistic PnP state**: stage `ports` shows active before the backend answers; failure falls back to an alert.
7. **Gateway tile detail rows** (12 rows incl. `Message delay`, `Reconnect timeout`, `Bus gateway ID`, `Recorded telegrams`, `Source`), the **`simulated` tag**, and the connection pill incl. `unknown`.
8. **`open device` button on gateway tiles** (HA device page). The matrix only has H10 for home.
9. **Edit/remove only for web-UI gateways**; yaml gateways show `edit in configuration.yaml`. The source comes from `gatewayForm.gateways[].source`.
10. **Gateway wizard field set**:
    - the LAN host and port fields
    - `Belongs to bus gateway` (bus/LAN types)
    - fields only in edit mode: `Auto reconnect`, `Message delay (s)`, `Reconnect timeout (s)`
    - the base id locked when inherited from the FAM14
    - the id help text in edit mode
    - the type switch keeping the typed values
    - default values (`next_free_id`, `default_base_id`, first free port)
    - a fresh form on every open
    - errors shown inline
11. **Gateway result messages** in `gatewayMessage` after save, create (with or without an HA entry), remove and repair (incl. the failure reason).
12. **Port scan keeps the wizard in sync**: it refreshes the port dropdown without discarding the typed values.
13. **Port scan details**: `interface X` hint, `base id`, `last known` / `not read`, `(not connected)` on used-by, per-port `hint` row, the `${n} port(s), ${free} free` summary, and the explanatory footnote.
14. **`gateways_without_port` notice text** (docker restart hint). O5 mentions it only loosely.
15. **Shared import/export contract**: overview and home call `devicesConfigPage._importConfigFiles` and `_exportConfiguration`. If devices_config.js is refactored, these exports (or an equivalent shared module) must remain.

**Devices**

16. **7 KPI cards**: `Devices` (gateways + sensors/actuators), `Gateways`, `Reported today`, `Never reported`, `Not configured yet`, `From configuration.yaml`, `Created in the web ui`.
17. **Never-reported warning notice** with its explanation.
18. **Live row flash on telegram** (`onTelegram`, matching address, external address and sender id; works while another page is open). It is in §7 prose but has no matrix row.
19. **Device details popup per row and per position header** (rows listed above, entity state chips, yaml note, Edit/Delete, `Open in Home Assistant` gated by `canOpenInHa`). It is in §7 prose but not in the D rows.
20. **Gateway details popup** from the bus heading and wireless gateway rows (Status … Devices on it, the not-connected warn note).
21. **Per-row `delete`** with confirm `Remove ${platform} ${address} from the configuration?`. Neither D11 nor D12 covers single delete.
22. **`edit type` multi-instance edit** in full: type-selection modal, preselection, `MIXED_VALUE` display, dirty tracking, id locked, `No fields were changed.`, sequential update stopping at the first failure. D11 says only "edit type".
23. **Editor details**:
    - gateway and type selects locked in edit mode
    - `Base id` help
    - template hint (PCT14 group/function, `occupies N addresses`)
    - template prefill of eep, sender.eep and name
    - platform switch keeps common values
    - the "no form definition" fallback modal
    - Cancel/×/backdrop drop the values (§7 mentions this)
24. **`pendingNewDevice` consumption** (prefill from statistics/telegrams incl. template preselect `${name}|${eep}`). This is the cross-page contract that §2.6 `ctx.openAdd` must preserve.
25. **`pendingNewGateway` production** + `ctx.navigate("overview")`.
26. **Taught-in column semantics**: owner names (`Home Assistant (this bus)` for `00-00-B0-xx`, gateway by base-id prefix, foreign dashed with the key function), `not read` vs `empty`, tooltip with the memory line, and `×` only when the line is known.
27. **`✓ taught in` / `✗ not taught in` badge** next to the sender in bus rows.
28. **"senders in the actuators:" programmed summary** per bus (`name (this bus): x/y`, `N unknown`, tone good/warn, the explanatory hint). It is in §7 prose but not a matrix row.
29. **Teach-in / programming write-progress row** (`actuator i/n · address · N written · N refused`, percent, `cancel`).
30. **Busy label on the bus heading**: a disabled button with the `busy_with` reason (`scanning bus` fallback) while a scan runs. `cancel & release bus` is **always** shown, even when nothing is known to run.
31. **Not-set-up gateway handling in the hierarchy**: orphan bus devices adopted at the live bus position with the badge `gateway X - not set up` (only when exactly one bus is live), and otherwise separate sections `configured but not set up in Home Assistant - add the gateway to make these devices work`.
32. **Group rows**: `configured but not seen on the bus yet`, `wired bus inputs (e.g. FTS14EM) …`, `taught-in senders found in the device memories - not configured yet` (bus) and `… - the EEP is derived from their key function` (radio), `wireless devices (received by any gateway)`.
33. **`channel not configured` rows with `+ add device`**, prefilled from `suggested_eep` and `suggested_platform` of the bus member.
34. **Memory-detected sensor rows with `+ add device`**, prefilled (suggested name, platform, EEP, locations).
35. **Position header metadata**: `Pos. a-b`, device_class or `not identified yet`, description, `bus gateway` tag, PCT14 group/function, `memory: x/y rows read` hint, and the memory button tooltip with the scan date.
36. **Radio section gateway rows**: type, base id, connection pill, details.
37. **Unknown block extras**: the recording-disabled variant, the two empty-state texts, the filter applied to it, `+N more` truncation at 6 models per EEP, the `bus ${local_address}` hint, `data ${last_data}`, the confidence tags, and the explanatory footnote.
38. **`simulated` tags** on devices, buses and wireless gateways (with tooltips); the row class `simulated-row`.
39. **`extern ${external_address}` hint**; the `not in this session` hint; the `stale` class after 7 days; `N / day`; `via sender`.
40. **Import UX**: dry-run preview with per-gateway device counts, `ALREADY CONFIGURED, will be skipped`, notes, multi-file aggregated preview and totals incl. `unknown device(s)`, input reset for re-import. H17, O6 and D12 only say "Import…".
41. **Remove-all result alert** with counts, and the abort when the backup fails.
42. **Export filename fallback** `eltako-backup.yaml` and the MIME type `application/yaml;charset=utf-8`.
43. **Bottom footnote** about yaml devices not being editable and the automatic reload.
44. **`leave()` clears the poll timer.** Contract-relevant: tests call `page.leave`.
45. **Test-referenced surface** (tests/test_frontend_*.py call these): `page.render`, `afterRender`, `bindToolbar`, `renderToolbar`, `load`, `onTelegram`, `leave` on devices_config; `overview._renderRunningBar`. test_frontend_ui_contract.py (untracked) asserts devices_config.js contains `bindModal`, `ctx.api.call` and `WS.CONFIG_EXPORT`. A redesign that renames these breaks tests.

---


## PA-4 – Diagnose: telegrams, radio, reception, statistics

#### NOT IN MATRIX (must-keep, user-visible or contract-relevant)

telegrams
1. Gateway filter **fallback** to gateways seen in buffer when integration info has none.
2. Text filter scope (incl. decoded values, entity ids, `simulated` keyword, teach-in profile).
3. Row-click inline JSON record (`tr.detail`, colspan 11) – full record view.
4. `simulated` tag + `simulated-row`, `unknown-row` styling; role tag; `bus <local_address>` hint; entity ids hint.
5. EEP column fallback `from teach-in`; Values hints `teach-in of …` / `cannot be decoded with …`; value limit 8.
6. Grafana link pill `Grafana ↗` → `<grafana_url>/dashboards?tag=eltako` (status pills generically in T4, but the link and its URL contract are not named).
7. Status pill details: `memory only`, `<n> written` with rotate title, timeseries `exported`/`error`.
8. Import confirm text + result alert (imported/skipped/unknown/errors); accepted extensions `.csv,.json,.jsonl,.txt`; import reloads statistics.
9. Sync result alert with per-dashboard ✓/✗ and folder.
10. Exports use the **filtered** buffer; exact CSV column list & filename patterns `eltako_telegrams_<ts>.csv/.jsonl`.
11. Send form: descriptor caching; default EEP `A5-38-08`; teach-in EEP filtering incl. old-backend fallback and empty-list explanation; teach-in notes from backend; `sendable === false` note; dependent-field re-render (`decidesTheFields`); result notice with count + hex; error notice.
12. Live list freezes while send form or identify popup is open (no re-render).
13. Identify popup fetches `telegram_log/suggestions` for the **clicked telegram** incl. stored `teach_in_profile` from statistics (tested in `test_frontend_unknown_telegram.py`).
14. Candidate chips add with that EEP/model (`data-add-candidate`), platform default `sensor`.
15. Recording-disabled notice + hidden toolbar.
16. Pause semantics: telegrams arriving while paused are discarded (not queued); pause is global and also stops radio page updates.

radio
17. Live-driven reload without polling, debounce (window+150 ms, ≥2 s), only-newest-request-wins, ignore rules for bus traffic (tested: `test_the_page_does_not_poll`, `test_one_transmission_leads_to_one_analysis`, …).
18. `Analyse now` button; status pills (`live`/`paused`, counts, window).
19. KPI cards (6), legend, explanatory notes (single receiving gateway, no RSSI/ESP2).
20. Gateway restriction (multi-select `Compare gateways`) and sender chip `sender … ×`, `only this` and device buttons that set the sender.
21. Text filter `#radio-filter` (client-side).
22. Configured gateways that receive nothing shown with `receives nothing` / `not configured` tags.
23. Burst detail open-state preserved across refresh (`radioOpen`).
24. Byte-diff highlighting, majority / tied explanations.
25. `How many gateways heard the same transmission` bars.
26. Footnotes on buffer (10 000 default), dropped count, ESP3-only RSSI.
27. CSV exports all addresses regardless of text filter; column contract.
28. `Reset comparison` does not touch live telegrams/statistics (and `Clear` on telegrams does not touch radio receptions).

reception
29. Window choices (60/300/900/3600 s) and single-transmitter watch (“walk” mode); watched address kept in list.
30. Status pills (telegrams, `no signal strength`, spots).
31. Spot name input + default name `Spot N`; per-spot `remove`; spots persisted in `localStorage["eltako-reception-spots"]`.
32. Buffer-limited note mentioning `telegram_log_buffer_size`.
33. Quality labels/hints and repeated-share ≥25 % warning.
34. 3 s auto-refresh.

statistics
35. KPI cards incl. `Bus messages`, `Filtered polling`, `Log file`, `Timeseries export`; msg-type chips.
36. Live HA entity state next to entity ids.
37. Sortable columns (7 keys), default `count` desc, new column starts desc.
38. 5 s refresh paused while popup open (`isEditing`).
39. Text filter scope (incl. platforms, area).
40. CSV column contract `eltako_device_statistics_<ts>.csv` (filtered rows).

cross-page
41. Add-device handoff contract `state.pendingNewDevice = {address, eep, platform, name}` + `navigate("devices")` (spec 2.6 wants `ctx.openAdd`, must keep the prefill; note `name` receives the model `hw_type`).
42. `state.unknownDetails` shared between telegrams and statistics.

---


## PA-5 – Tools and system: logs, tests, simulation, settings, help, about

The six blocks below are in page order: logs, tests, simulation, settings, help, about.

**NOT IN MATRIX (must keep):**
- LEVEL_HINTS explanation and the "effective: X" display. The page shows both the configured and the effective level.
- KPI cards: Records shown / Warnings / Errors / Buffer size.
- Dropped-records hint.
- Logger-name tag `[sub-logger]` and exception block per line.
- Full timestamp tooltip on the time cell.
- 4 s auto-refresh.
- Backend-side search, which also finds records that are not on screen. The 500-record limit applies.
- Empty-state hint about `inherit` only delivering warnings and errors.
- Level change is persisted as general setting `log_level` and applied without a gateway reload.
- Mobile stacked layout.

---

**NOT IN MATRIX (must keep):**
- Status cards (Gateways connected/total, Test state with pulse, Last result).
- "Two wired gateways needed" notice. Wired-only gateway filter for burst, with the excluded-wireless count.
- Actuator command modes (`on_off`/`off_on`/`on`/`off`), timeout and pause fields.
- Checkbox selection of actuators and covers. Actuators without a sender are disabled with a "missing" tag.
- Cover manual addresses and senders, for actuators that are not configured yet (calibration).
- Movement sequence syntax (`up/down/stop/pause:seconds`) with a per-gateway default sequence.
- Cover recommendations table (suggested `time_opens`/`time_closes`).
- Config-check severity table and counts.
- Burst loss rate and missing addresses.
- Log `Copy` and `Clear view`.
- Live log streaming over the `eltako/device_tests/subscribe` subscription (200-line cap).
- Backend refusal while a bus is busy, shown as an alert with the reason.
- Explanatory hints after results (lost telegrams, actuator without answer, cover time configuration).

---

**NOT IN MATRIX (must keep):**
- Nav badge with the simulated device count.
- "Create starter set" as its own action, with the preset cards in the empty state.
- Unavailable view (backend and frontend version mismatch) with the `Try again` button.
- Deactivated-state notice with its own Activate button and the explanation that everything is kept.
- `simulationBusy` locking of the toolbar ("Working…").
- Device templates (optional hw_type template prefill).
- Sender-profile select for actuators.
- Taught-in sender chips; teach-in suggestions from recently seen real addresses.
- Per-row result notes (telegram hex shown after a trigger).
- Last-sent timestamp and send count.
- Interval suggestion datalist; a live interval change applies immediately.
- Client-side address validation for real wireless gateways (base…base+127).
- "real gateway" / "simulated" tags and the "really transmitted" wording.
- Teach-in explanatory footnote; footnote that simulated devices must be taken over by "Search devices".
- `isEditing` protection of the open forms against the 20 s refresh.
- Toolbar hint that the backend sends the telegrams, so the page does not have to stay open.
- Import accepts multiple files.

---

**NOT IN MATRIX (must keep):**
- Origin model per field (`ui` / `yaml` / `default`) with legend tags and per-field origin and fallback text ("Without it: X (yaml/default)").
- `has_yaml_section` notice.
- Restart-required marker.
- Read-only `enable_teach_in_buttons` display.
- Telegram logger name shown in the log_levels group.
- Success message with `telegram_logger_restarted` and `reloaded_gateways`.
- Nav and header re-render after a save (e.g. the Tests page appears or disappears).
- Number min/max and select options from the descriptor.
- Deprecated `enable-frontend` hint (backend-generated help text).
- `"Reset all"` count excludes locked settings.

---

**NOT IN MATRIX (must keep):**
- Summary cards (5 counts).
- "This page is generated" notice.
- Contents TOC with smooth scroll anchors (ids `help-pages`, `help-documents`, `help-links`, `help-gateways`, `help-platforms`, `help-devices`, `help-eeps`). §15 wants wizard "?" links to anchors, so these ids are contract-relevant.
- **Panel pages guide** (`PAGE_GUIDE` cards with Open page and page-specific doc links), filtered for standalone.
- **External links** grid (6 backend links).
- Missing-docs fallback text with the repository link.
- Per-gateway docs link.
- "not decodable by the installed eltakobus" marker.
- Focus retention in the filter.

---

**NOT IN MATRIX (must keep):**
- "Community variant" / MIT / not-official disclaimer.
- Pre-release notice (rc/beta explanation, HACS beta hint, issue tracker link) and the `pre-release` tag.
- Integration description notice.
- Cards for gateways count, devices, entities and IoT class.
- Platforms chips with entity counts.
- "Where to go from here" links: Help, Settings, Repository, Report an issue.
- Feature doc links; change log link.
- Footnote "no additional package".

---
