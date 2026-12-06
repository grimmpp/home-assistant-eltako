# Inventory of v2.2.4 (Phase 0)

Baseline: the committed frontend of `version2.2` (v2.2.12) is byte-identical to tag v2.2.4;
backend commands are unchanged in name and request schema between v2.2.4 and v2.2.12 (only
additive response fields `gfvs_eep` / `teach_in_eep`). Everything below was read from the code
(`git show HEAD:<path>`), not from a running UI. Uncommitted work that existed when the redesign
started was saved to the local branch `wip/simple-view-nav` and is described per section.

Sections were produced per module group; each ends with a "NOT IN MATRIX" list (collected in
`parity-additions.md`) and, where relevant, a list of spec-vs-code discrepancies (collected in
`open-questions.md`).

Contents
1. Shell and lib modules
2. home, control, configurations
3. overview, devices
4. Diagnose: telegrams, radio, reception, statistics
5. Tools and system: logs, tests, simulation, settings, help, about
6. Backend: websocket commands, settings, time series, locks

---

# Part 1 – Shell and lib modules

## Inventory 1 – Shell (`eltako-panel.js`), `eltako-onboarding.js`, `types.d.ts` (reference), `lib/*`

Baseline: `git show HEAD:<path>` (HEAD frontend == tag v2.2.4). Working-tree diff is summarised separately in §12.
All paths are relative to `custom_components/eltako/frontend/`.

---

### 1 `eltako-panel.js` – the shell (825 lines)

#### 1.1 Purpose
Custom element `eltako-panel` (defined only if not yet registered). Owns: page registry, hash routing, Simple/Expert mode, shared `state`, live telegram subscription, frontend-version poll, activity banner + busy locks, page lifecycle (load/refresh/leave), header/nav rendering, toolbar/content rendering, popup/drawer outlet, scroll preservation, error display.

#### 1.2 Page registry
- `PAGES` order (= nav order within a mode): `home, overview, control, devices, configurations, telegrams, radio, statistics, reception, logs, tests, simulation, settings, help, about`.
- Filtered at module load: pages with `standaloneOnly: true` are dropped unless `window.eltakoStandalone` is truthy (affects `control`, `configurations`). In HA these ids are therefore not routable at all (fall back to home).
- `pageModes(page) = page.modes || ["expert"]`.

| page id | title (nav label) | modes | refreshMs | flags / hooks the shell reads |
|---|---|---|---|---|
| home | My devices | user | – (entity hub) | `badge` (count of `state.statistics.unknown_devices`), renderToolbar/bindToolbar, afterRender, leave, onTelegram |
| overview | Overview | expert | 5000 | renderToolbar/bindToolbar, afterRender (guard via `state.gatewayEditor`) |
| control | HA Entities | user+expert, standaloneOnly | 3000 | isEditing (`controlSendOpen` non-empty), toolbar, afterRender |
| devices | Devices | expert | 15000 | toolbar, onTelegram, leave, afterRender (guard via `state.editor`) |
| configurations | Configurations | expert, standaloneOnly | 10000 | `bind` |
| telegrams | Live telegrams | expert | – (live) | needsRecording, renderStatus, toolbar, onTelegram, afterRender (guard via `state.sendForm`) |
| radio | Radio reception | expert | – (live) | needsRecording, renderStatus, toolbar, onTelegram, leave, afterRender |
| statistics | Statistics | expert | 5000 | needsRecording, isEditing (`state.unknownDetails`), toolbar, afterRender |
| reception | Reception | expert | 3000 | needsRecording, renderStatus, toolbar, afterRender |
| logs | Logs | expert | 4000 (`REFRESH_MS`) | toolbar, afterRender |
| tests | Tests | expert | – | `visible`: hidden when `general_settings.enable_test_page === false` or `"False"` |
| simulation | Simulation | expert | 20000 | `badge` (`state.simulation.device_count`), isEditing (`simulationNewDevice‖simulationNewGateway‖simulationTeachIn`), toolbar |
| settings | Settings | expert | – | afterRender |
| help | Help | user+expert | – | afterRender |
| about | About | user+expert | – | load only |

Note: the simulation badge only appears after `state.simulation` was loaded (i.e. after the Simulation page was opened once); the home badge depends on `state.statistics` (loaded by home/statistics/telegrams pages).

#### 1.3 Modes
- `MODES.user` = `{label:"Simple", icon:"mdi:view-grid-outline", glyph:"▦", home:"home", title:"Simple view: your devices, grouped by room"}`
- `MODES.expert` = `{label:"Expert", icon:"mdi:tune-variant", glyph:"⚙", home:"overview", title:"Expert view: gateways, telegrams, statistics and all device settings"}`
- `DEFAULT_MODE` = `"expert"` if `window.eltakoStandalone`, else `"user"`.
- Stored mode: `localStorage["eltako-panel-mode"]`, read in constructor (`_storedMode`, only accepted if it is a key of MODES), written on every mode change (`_applyMode`). Both wrapped in try/catch (private mode → default/session-only).
- Constructor: if the hash names a page not in the stored mode → mode = that page's first mode ("bookmark wins").
- `_setMode(mode, pageId=null)`: ignores unknown modes; target = `pageId` ‖ current page if it exists in new mode ‖ new mode's home. Same page → re-render only; else `_navigate`.
- `_navigate(pageId)`: if target page is not in current mode, switches mode (`_applyMode(pageModes(target)[0])`) – so cross-mode links work (`ctx.navigate("overview")` from Simple, `ctx.setMode("expert","overview")` from home).
- Mode switch UI: `<div class="mode-switch" role="group" aria-label="View">` at the end of `<nav>`, one `<button data-mode="user|expert">` each with icon+label, `class="active"` + `aria-pressed` on current, `title` = MODES[..].title.

#### 1.4 Routing
- Hash format `#/<pageId>` (also `#<pageId>`); anything after `?` is ignored (`split("?")[0]`). No page reads hash query params (grep: none).
- `_pageIdFromLocation()`: known page id → that; otherwise the current mode's home.
- `_page` getter fallback: page by id ‖ first page of the mode ‖ `PAGES[0]`.
- `hashchange` listener (added in `connectedCallback`, removed in `disconnectedCallback`) → `_navigate` when id differs.
- `_navigate` writes `window.location.hash = "#/<id>"` when needed (bookmarkable/reloadable).
- Nav click handler: `button[data-mode]` → `_setMode`; `a[data-page]` → `preventDefault` + `_navigate`.
- Pages hidden via `visible()` (e.g. `#/tests` with tests disabled) are **still reachable by URL** – only the nav link disappears.

#### 1.5 Lifecycle
- `set hass(hass)`: first time → `new EltakoApi(hass)`, `_renderShell()`, `_start()`. Later → `api.hass = hass`, `entities.update()` (no re-render). Also forwards `hass` to the menu button.
- `set narrow(n)`: forwarded to menu button.
- `_start()`: `await Promise.all([loadLogInfo(), loadIntegrationInfo(), loadActivity()])` → `await _checkFrontendVersion()` → `setInterval(_checkFrontendVersion, 5000)` → `_subscribeTelegrams()` → `await _enterPage()` → `_pollActivity()`.
- `_enterPage()`: stop refresh timer, reset toolbar cache, render, `await page.load(ctx)`, render, then if `page.refreshMs` start `setInterval`: skip tick if `state.editor ‖ state.gatewayEditor ‖ state.sendForm` truthy or `page.isEditing(ctx)` true; else `load` + full `_render`.
- `_leavePage()`: `page.leave(ctx)` (before navigating and on disconnect).
- `disconnectedCallback`: remove hashchange, leave page, clear refresh/version/activity timers, unsubscribe telegrams.

#### 1.6 isEditing contract (exact)
The skip-guard (`state.editor || state.gatewayEditor || state.sendForm || page.isEditing(ctx)`) is applied in exactly two places: (1) the `refreshMs` interval tick, (2) the one-shot reload after activity goes busy→idle (`_onActivityChanged`). It is **not** applied to `onTelegram`, `ctx.requestRender()`, `ctx.requestContentRender()`, mode switch, or activity-banner re-render (banner is a separate section, never touches content). The three hard-coded state keys belong to devices (`editor`), overview (`gatewayEditor`), telegrams (`sendForm`).

#### 1.7 Data loaders (also exposed on ctx)
| method | WS | params | effect |
|---|---|---|---|
| `loadIntegrationInfo()` | `eltako/integration_info` | – | `state.integrationInfo` (only overwritten on success) |
| `_checkFrontendVersion()` | `eltako/frontend/version` | – | first value stored; a different later value → `window.location.reload()` |
| `loadLogInfo()` | `eltako/telegram_log/info` | – | `state.logInfo` |
| `loadStatistics()` | `eltako/telegram_log/statistics` | – | `state.statistics` |
| `loadActivity()` | `eltako/activity` | – | `state.activity` (`{busy, jobs}`) |
| `loadRecentTelegrams()` | `eltako/telegram_log/recent` | `{limit: 500}` | `state.telegrams = result.telegrams reversed` (newest first) |
| `_subscribeTelegrams()` | `eltako/telegram_log/subscribe` (subscription) | – | via `api.subscribeTelegrams` |
| banner cancel (via `bindBusCancel`) | `eltako/bus/cancel` | `{gateway_id:Number}` or `{}` for "all" | then reload activity, re-render banner, re-apply locks |

#### 1.8 Live telegrams
- `MAX_LIVE_TELEGRAMS = 500`.
- Subscription started once in `_start()`; **skipped** if `state.logInfo.enabled === false` (and not retried later if recording is enabled at runtime – only a reload subscribes). On promise rejection `_unsubscribeTelegrams` is cleared (no automatic retry).
- `_onTelegram(t)`: if `state.paused` → dropped entirely (not buffered, page not notified). Else `unshift` into `state.telegrams`, truncate to 500, `state.logInfo.total_count += 1`, then `page.onTelegram(ctx, t)` of the **active page only**.

#### 1.9 Activity polling
- `_pollActivity()` chained `setTimeout`: 2000 ms while `state.activity.busy`, 10000 ms otherwise; stops if element disconnected.
- Each tick: `loadActivity` → `_renderActivity` → `_applyBusyLocks` → if JSON changed `_onActivityChanged(before)`.
- `_onActivityChanged`: only on transition busy → not busy: (respecting editing guard) `page.load` + `_render` once ("devices a scan found appear without pressing anything").
- `ctx.refreshActivity()`: immediate load + banner + locks + restart poll.

#### 1.10 `ctx` object (`_context()`, rebuilt on each call)
| field / method | what |
|---|---|
| `hass` | current hass |
| `api` | `EltakoApi` |
| `state` | shared `this.state` |
| `root` | shadowRoot |
| `entities` | `EntityHub` (only home uses it) |
| `mode` | `"user"`/`"expert"` |
| `setMode(mode, pageId=null)` | switch view (+ optional target page). Used by home ("Switch to expert mode", setup → `overview`) |
| `loadIntegrationInfo()` | see 1.7 |
| `refreshActivity()` | see 1.9 |
| `isBusy(token="any")` | `!!blockingJob(jobs, token)` – **not used by any page in v2.2.4** |
| `busyReason(token="any")` | title of blocking job or null – **not used by any page** |
| `loadLogInfo()`, `loadStatistics()`, `loadRecentTelegrams()` | see 1.7 |
| `navigate(pageId)` | used by devices (`overview`), statistics/telegrams (`devices`, after "add") |
| `requestRender()` | rAF-coalesced full `_render()` (nav, head, banner, toolbar(cached), content) |
| `requestContentRender(immediately=false)` | content only (toolbar DOM kept → filter input keeps focus/caret); `immediately` = synchronous |
| `renderRecordingDisabled()` | returns the notice HTML (1.13) |

Initial `state` keys (constructor): `integrationInfo, logInfo, statistics, telegrams[], activity{busy:false,jobs:[]}, paused, telegramFilter "", directionFilter "all", gatewayFilter "all", onlyUnknown, deviceFilter, onlyUnknownDevices, radioComparison, radioFilter, radioWindowMs 200, radioView "all", radioGateways [], radioSender, radioOpen {}, deviceForm, configuredDevices [], configFilter, configSort "address", configSortDescending, onlySilent, simpleFilter, simpleEditor, settingsForm, settingsError, settingsMessage, helpCatalog, helpFilter, portScan, busMembers, gatewayForm, gatewayEditor, plugAndPlay, standaloneConfigurations [], gatewayError, gatewayMessage, portScanRunning, editor, pendingNewDevice, pendingNewGateway, deviceSort "count", deviceSortDescending true`. State persists across page switches (in memory only; lost on reload). Further keys created on demand by pages are listed in `types.d.ts PanelState`.

#### 1.11 Shell markup / header
```
<style>:host{--eltako-watermark:url(img/eltako-watermark.svg)} STYLES + BUS_SCAN_STYLES + ACTIVITY_STYLES + every page.styles</style>
.shell
  .topbar
    header.app-head > span.brand: #menu-button-slot, icon mdi:access-point-network (glyph ◉),
                     span.brand-title "ELTAKO EnOcean Tool", span.brand-version#app-version
    nav#nav
    img.brand-logo (img/eltako-logo.svg, data-fallback img/eltako-logo.png; onerror → png, 2nd error → display:none)
  main
    header.page-head: h1#page-title, .page-subtitle#page-subtitle, .head-status#page-status (page.renderStatus)
    section.activity#activity     (banner, above toolbar on purpose)
    section.toolbar#toolbar
    section#content ("Loading…" initially)
  div#drawer-outlet
```
- All asset URLs resolved with `new URL(..., import.meta.url)` (works under `/eltako_frontend/` and standalone).
- Version: `v<version>` + if `integrationInfo.prerelease`: `<span class="prerelease-tag" title="Pre-release: not an official release. Installed from a beta/release candidate - please report what you find.">pre-release</span>`. (`prerelease` is sent by backend `core/websocket.py:577` but is **missing from `IntegrationInfo` in types.d.ts**.)
- Menu button: `ha-menu-button` (gets `hass` + `narrow`) if registered; fallback `<button class="menu-fallback" aria-label="Open menu">☰</button>` dispatching `hass-toggle-menu` (bubbles, composed).
- Styles of **all** pages are injected once into the shadow root at shell render.

#### 1.12 Nav rendering (`_renderNav`, on every `_render`)
- One flat list: mode pages filtered by `visible(ctx)`; each `<a data-page href="#/<id>" class="active?">icon(page.icon,page.glyph) <span>title</span> [<span class="badge">badge</span>]</a>`; then the mode switch.
- `nav.scrollLeft` captured and restored (horizontal scroll on narrow screens does not jump back).
- No groups in v2.2.4.

#### 1.13 Content rendering & notices
- Toolbar: hidden (`display:none`, emptied) if page has no `renderToolbar` or (`needsRecording` and `logInfo.enabled === false`). Built **once per page entry** (`_renderedToolbarFor`), then `bindToolbar(ctx, root)`; later renders do not rebuild it (pages patch it themselves).
- Content: `content.innerHTML = page.render(ctx)`; then every `aside.detail-drawer, aside.modal-overlay` in the content is **moved to `#drawer-outlet`** (replaceChildren – reason: HA ancestors use transforms, `position:fixed` would break); `page.afterRender(ctx, root)`; `page.bind(ctx, root)`; restore scroll; `_applyBusyLocks()` last.
- Error boundary: render exception → `<div class="notice warn"><h3>Cannot display this page</h3><pre>stack</pre></div>`.
- If `api.lastError` is set after render → prepended `<div class="notice warn"><h3>Websocket request failed</h3><p><code>{type}</code>: {message}</p></div>` (on every content render until a successful call clears it).
- `renderRecordingDisabled()`: notice "EnOcean telegram recording is disabled", text = `logInfo.hint` or "Enable telegram recording in the general settings of your configuration.yaml.", YAML snippet (`eltako: general_settings: log_enocean_telegrams: True`, `telegram_log_filename: enocean_telegrams.jsonl`), "Restart Home Assistant afterwards", link `https://github.com/grimmpp/home-assistant-eltako/tree/main/docs/telegram-analysis/readme.md`.

#### 1.14 Scroll-position preservation
- `SCROLLABLE_SELECTOR = ".table-wrapper, .dt-log, .detail-drawer, pre"`.
- Captures `main.scrollTop/Left` and, per index, every matching element inside `#content`; restores after render (index-keyed; surplus/new elements start at 0).
- Observation (not speculation about intent): drawers are moved out of `#content` to `#drawer-outlet` before capture/restore runs, so `.detail-drawer` scroll positions are effectively **not** preserved by this mechanism.

#### 1.15 Keyboard
None. No keydown/Escape handling anywhere in the frontend (grep over HEAD: 0 hits). Esc-to-close is spec-[new].

#### 1.16 Settings keys read by the shell
`integrationInfo.version`, `integrationInfo.prerelease`, `integrationInfo.general_settings` (passed through to `visible()`; tests reads `enable_test_page`), `logInfo.enabled`, `logInfo.hint`, `logInfo.total_count` (written). YAML keys quoted in the notice: `log_enocean_telegrams`, `telegram_log_filename`.

#### 1.17 Buttons & actions in the shell
| label | handler | ws | data-busy-block |
|---|---|---|---|
| Simple / Expert (mode switch) | `_setMode` | – | – |
| nav links | `_navigate` | – | – |
| ☰ (fallback) | dispatch `hass-toggle-menu` | – | – |
| banner "cancel & release bus" / "cancel & release <gateway>" / per-scan "cancel" | `bindBusCancel` | `eltako/bus/cancel` | – (never locked) |

#### 1.18 localStorage / sessionStorage (shell)
| key | r/w | default |
|---|---|---|
| `eltako-panel-mode` | read in ctor, write on mode change | `user` (HA) / `expert` (standalone) |
(Other keys in pages, not my scope: `reception.js SPOT_STORAGE_KEY`, `home.js SETUP_OPEN_KEY`.) No sessionStorage.

---

### 2 `eltako-onboarding.js` (78 lines)
- Purpose: loaded by HA into its **own** frontend (not the panel) while the backend has a first start pending (`core/onboarding.py`, `const.PANEL_ONBOARDING_JS_URL`). Opens the Eltako web UI once after installation. Imports nothing.
- WS: `eltako/onboarding/consume` | no params | returns `{open, url}`; backend hands it out exactly once (multi-tab/reload safe). Errors (non-admin, integration removed) are swallowed.
- Connection: `await window.hassConnection` → `.conn`; fallback polls `document.querySelector("home-assistant").hass.connection` every 250 ms up to 30 s.
- If `open`: `url = result.url || "/eltako"`; skip if already on that path; wait (poll 250 ms, max 120 s) while `ha-dialog, ha-md-dialog, dialog-data-entry-flow` is open in `home-assistant` shadow root (the config-flow "integration added" dialog); then `history.pushState` + `location-changed` event.
- No storage keys. User-visible: automatic redirect to the panel after install. **NOT IN MATRIX.**

---

### 3 `types.d.ts` (reference)
- `PanelMode = "user" | "expert"`; `PanelState` (all keys incl. on-demand ones), `PageContext` (= 1.10), `Page` contract: mandatory `id, title, render`; optional `subtitle, icon, glyph, styles, modes, standaloneOnly, needsRecording, refreshMs, visible, badge, load, isEditing, renderStatus, renderToolbar, bindToolbar, afterRender, onTelegram, leave` (+ index signature). `bind(ctx, root)` is called by the shell but **not declared** in `Page` (covered by the index signature). `ActivityJob {kind, step, stage, gateway_id, gateway_name, reason, progress, started_at, blocks[]}`, `Activity {busy, jobs}`. `WsResults` maps every WS command to its result type; `WsCommand = keyof WsResults`.

---

### 4 `lib/api.js`
- `WS` const map (literal command strings) and `class EltakoApi`.
- `EltakoApi.call(type, payload={})` → `hass.connection.sendMessagePromise({type, ...payload})`; on success clears `lastError`, on failure sets `lastError = {type, message}` and returns **null** (never throws). Pages rely on `null` + `api.lastError` for alerts and often reset `lastError = null` themselves.
- `subscribeTelegrams(cb)` → `subscribeMessage(cb, {type:"eltako/telegram_log/subscribe"})` (promise of unsubscribe).
- Full WS map (key → command → used by):

| key | command | used by |
|---|---|---|
| INTEGRATION_INFO | eltako/integration_info | shell |
| FRONTEND_VERSION | eltako/frontend/version | shell |
| ACTIVITY | eltako/activity | shell |
| CONFIGURED_GATEWAYS | eltako/configured_gateways | **unused** |
| USB_PORTS | eltako/potential_usb_ports | **unused** |
| MANIFEST | eltako/info | **unused** |
| DEVICE_FORM | eltako/devices/form | home, devices |
| DEVICE_LIST | eltako/devices/list | control, home, devices |
| DEVICE_ADD | eltako/devices/add | home, devices |
| DEVICE_ADD_UNKNOWN | eltako/devices/add_unknown | devices |
| DEVICE_UPDATE | eltako/devices/update | home, devices |
| DEVICE_REMOVE | eltako/devices/remove | home, devices |
| DEVICE_REMOVE_ALL | eltako/devices/remove_all | home |
| CONFIG_EXPORT / CONFIG_IMPORT / CONFIG_REMOVE_ALL | eltako/config/export / import / remove_all | devices |
| STANDALONE_CONFIG_LIST/IMPORT/EXPORT/SAVE/LOAD/LOAD_CONTENT/LOAD_EMPTY/DETAILS/STORAGE/DELETE | eltako/standalone/configurations/<list,import,export,save,load,load_content,load_empty,details,storage,delete> | configurations |
| STANDALONE_CONFIG_SWITCH | eltako/standalone/configurations/switch | **unused** |
| DEVICE_TEACH_IN | eltako/devices/teach_in | control |
| DEVICE_SENDER_GATEWAY | eltako/devices/sender_gateway | lib/sender_gateway (home, devices) |
| SEND_TELEGRAM / SEND_TELEGRAM_FORM | eltako/send_telegram / send_telegram_form | control, telegrams |
| BUS_MEMBERS, BUS_READ_MEMORY, BUS_TEACH_IN, BUS_PROGRAM_GATEWAY, BUS_DELETE_MEMORY_LINE | eltako/bus/members, read_memory, teach_in_senders, program_gateway, delete_memory_line | devices |
| BUS_CANCEL | eltako/bus/cancel | lib/bus_scan (shell banner, devices) |
| GATEWAY_FORM/ADD/UPDATE/REMOVE/REPAIR/SCAN | eltako/gateways/form, add, update, remove, repair, scan | overview |
| GRAFANA_SYNC | eltako/grafana/sync | telegrams |
| PNP_STATUS/RUN/CANCEL | eltako/plug_and_play/status, run, cancel | home, overview |
| SIMULATOR_* (FORM, PRESET, GATEWAY_ADD, GATEWAY_REMOVE, BASE_ID, DEVICE_ADD, DEVICE_UPDATE, DEVICE_REMOVE, TRIGGER, IMPORT, TEACH_IN, ACTIVATE) | eltako/simulator/<form,preset,gateway_add,gateway_remove,base_id,device_add,device_update,device_remove,trigger,import,teach_in,activate> | simulation |
| HELP_CATALOG | eltako/help/catalog | help |
| SETTINGS_GET/SET/RESET | eltako/settings/get, set, reset | settings |
| LOG_INFO, LOG_STATISTICS, LOG_RECENT | eltako/telegram_log/info, statistics, recent | shell |
| LOG_SUGGESTIONS, LOG_CLEAR, LOG_IMPORT | eltako/telegram_log/suggestions, clear, import | telegrams |
| LOG_REFRESH_DEVICES | eltako/telegram_log/refresh_devices | statistics |
| LOG_SUBSCRIBE | eltako/telegram_log/subscribe | api.subscribeTelegrams |
| RECEPTION_SURVEY | eltako/reception/survey | reception |
| RADIO_COMPARISON / _CLEAR | eltako/radio_comparison/report / clear | radio |
| LOGS_RECENT/LEVEL/CLEAR | eltako/logs/recent, level, clear | logs |

- Commands used by pages as **raw strings, not in WS**: `eltako/device_tests/info|start|stop|subscribe` (tests), `eltako/entities/list|call|subscribe` (control). Not in WS: `eltako/onboarding/consume` (onboarding module).

---

### 5 `lib/activity.js`
Exports:
- `ACTIVITY_STYLES` – banner CSS (`.activity`, `.activity-card`, spinner keyframes `eltako-activity-spin`, `.activity-since`, `.activity-job`, `.activity-step`, `.activity-wait`, `.activity-cancel`, `[data-busy-block][disabled]{cursor:wait}`).
- `jobsOf(activity)` – robust job list.
- `activityOf(device)` – `device.activity || device.sender_activity` (home, devices).
- `describeJob(job)` – `{title, step}`: detection → "Searching for gateways and devices", step = `job.step || "the search is starting"` + " - N device(s) added so far"; bus jobs by `reason`: contains "scan"/"memories" → "Reading the bus of <name>" / "every device and its memory"; "teach" → "Teaching in the senders on <name>"; "base id" → "Asking <name> for its base id"; else "<name> is busy" / reason. `<name>` = `gateway_name || "Gateway <id>"`.
- `waitHint(jobs)` – "This takes **a few minutes**." + bus variant (devices do not react, other bus ops refused, buttons disabled, nothing lost) or "The page updates itself and shows the result - there is nothing to press."
- `renderActivity(activity)` – banner (`role="status" aria-live="polite"`): head "The integration is working – please wait" / "N things are running – please wait", "since <formatDuration(oldest started_at)>", one line per job, `renderBusScans(progress…)` per-bus rows, wait hint, cancel buttons for jobs whose `blocks` contains `"bus"`: one per bus (`renderBusCancel(job.gateway_id ?? "all", label)`), label "cancel & release <gateway_name>" when >1 bus jobs, else "cancel & release bus". Returns "" when idle.
- `blockingJob(jobs, token="any")` – job blocking a token (`"any"` matches any job; otherwise `job.blocks.includes(token)`).
- `applyBusyLocks(root, jobs)` – every `[data-busy-block]` (empty = "any"): if blocked → remember original title in `data-busy-locked`, `disabled=true`, `title="Not possible right now: <job title lowercased>. Please wait until it is done."`; when free → restore only elements it locked (title restored/removed). Page-disabled buttons keep their state.

Busy tokens in use (HEAD): `any` (home: Remove all & search again, step "Search devices & teach in", "Search devices", "Search again"), `bus` (home "step-apply-gateway"; devices "scan bus & read memory", "check & teach in configured senders", "program"; overview "Detect + re-read all buses"), `detection` (overview "Detect now/Detect again"). `gateway:<id>` is supported by the backend/lib but no element uses it.

### 6 `lib/bus_scan.js`
Exports:
- `BUS_SCAN_STYLES` (`.bus-scans`, `.bus-scan*`, `.bus-scan-bar i` width transition, `.bus-cancel`).
- `BUS_CANCEL_TITLE` – tooltip "Stops the running operation and hands the bus back, so waiting commands go through again. Can be pressed at any time: …".
- `renderBusCancel(target, label="cancel &amp; release bus")` – `<button class="action small bus-cancel" data-bus-cancel="<gatewayId|all>">`.
- `bindBusCancel(root, api, afterCancel)` – click → button disabled, text "releasing…", `eltako/bus/cancel` (`{gateway_id: Number}` or `{}` for "all"), restore; failure → `alert(lastError.message || "The bus could not be released.")` and `lastError=null`; `result.cancelled` empty → `alert("Nothing was running on the bus - it was already free.")`; then `afterCancel()`. Used by shell banner and devices page.
- `describeBusScan(scan)` – "position <done+1>/<total>" [· "memory r/t"] [· "attempt a/n" (default 3)].
- `renderBusScans(scans, nameOf?)` – stacked rows `.bus-scan[data-scan-gateway]` with name, step, percent, per-row "cancel" button, bar (min width 2 %). Used by banner, overview (pnp), devices.
- `applyBusScans(root, scans)` – patches counters in place; returns false when the set of rows changed (caller must re-render). Used by devices.

### 7 `lib/details.js`
Exports:
- `DETAILS_STYLES` – `.modal-overlay` (fixed, z 40, 45 % black backdrop), `.modal-card` (min(560px,100%), 85vh, scroll), `.modal-wide` (760 px), `.modal-head`, `.meta-grid`, `.meta-section`, `.modal-note(.warn)`, `.candidate-list`, `.candidate-values`, `.candidate-choice`.
- `unknownDetails(entry, telegram, options)` – parts for an unknown address: rows Address, Address on the bus, Gateway, Message types, Telegrams seen, First seen, Last seen, Last data, Signal (dBm), Probably a profile (eep + confidence), Probably a device; `extra` = candidates; note "No profile could be derived yet…" when no suggestion. Subtitle "Not configured yet".
- `renderCandidates(candidates, {address})` – "What it could be": per candidate an EEP chip button + confidence tag (`confirmed`→taught/green, `likely`→role, else unknown/amber) + reason + decoded values (`formatDecoded`, 6) + one chip button per catalog model. Buttons carry `data-add-candidate="address|eep|platform(default sensor)|hw_type"` (handled by telegrams + statistics → prefilled add, then `ctx.navigate("devices")`).
- `canOpenInHa(haDeviceId)` – true only with an id and not standalone.
- `openInHomeAssistant(ctx, haDeviceId)` – `history.pushState("/config/devices/device/<id>")` + composed `location-changed` from host.
- `deviceDetails(device, options)` – rows Address, Address on the radio, Room ("not assigned"), Profile (EEP), Gateway, Sender address, Sender profile, Taught into the device ("yes"/"no - it will not react yet"), Last reported, Comes from (configuration.yaml / the web ui), Simulated; note for non-editable: "This device is declared in configuration.yaml and can only be changed there."
- `gatewayDetails(gateway, options)` – rows Status, Number, Model, Connection, Base id, Protocol, Baud rate, Reconnects by itself, Devices on it, Simulated; warn note when offline ("No connection. Check the plug, the port and the power supply…").
- `renderModal(options, icon, body)` – generic popup `aside.modal-overlay[<backdrop attr>] > .modal-card[role=dialog aria-modal]` with head (icon, title, subtitle, × `button#<closeId>` aria-label "Close"); options `title, subtitle, id, wide, closeId="modal-close", backdrop="data-modal-backdrop", icon`.
- `bindModal(root, close, {closeId, doneId, backdrop})` – × , done button, backdrop click (only direct target). **No Esc.**
- `renderDetails(parts, icon, actions)` – details popup: meta grid (empty values hidden), "Entities in Home Assistant" chips (`.state-chip[data-entity]`, "no value yet"), extra, note, actions row: "Open in Home Assistant" (`button.action.primary[data-ha-device]`, only if `haDeviceId`), page actions, "Close" (`#details-done`). Ids `details-close`, backdrop `data-details-backdrop`.
- `renderGatewayDetails(gateways, gatewayId, configuredDevices, icon)` – lookup + device count; "" if gone.
- `bindDetails(root, close)`.
Used by: home, devices (renderModal/bindModal/renderDetails/renderGatewayDetails/openInHomeAssistant/deviceDetails/gatewayDetails), statistics + telegrams (unknownDetails/renderDetails/bindDetails; telegrams also renderCandidates). `data-ha-device` is also bound in overview (its own "open device" button).

### 8 `lib/entity_hub.js`
`class EntityHub(statesOf)`: `stateOf(id)`, `subscribe(ids, cb) → unsubscribe` (cb `(entityId, state)`; current state recorded so no initial signal), `update()` (signals only entities whose state object changed; listener errors logged as `eltako: listener of <id> failed`). Fed by shell `set hass`. Only home uses it (H4). Contract: page must unsubscribe before re-render (home does it in render/leave).

### 9 `lib/form.js`
Exports:
- `MIXED_VALUE = "__ELTAKO_MIXED_VALUE__"` – multi-edit placeholder (devices page).
- `renderFields(fields, values)` – descriptor-driven inputs: types `group` (fieldset, nested `a.b` names), `select` (options plain or `{value,label}`, "— please select —"/"— not set —"), `combo` (text + datalist, free text), `boolean` (checkbox, inline), `number` (min/max, step any), `int_list` ("e.g. 1, 2"), `address` (mono, placeholder `FF-AA-80-01`), text. Required `*`; `field.help`; `field.disabled` → disabled + 🔒 "Cannot be changed here" (value still read/sent); mixed → "— different values —" / placeholder "different values" + `data-mixed`.
- `readFields(root)` – collects `[data-field]` into nested object; number→Number/null, int_list→Number[], address uppercased, empty strings→null; then drops null/empty and empty groups (backend defaults apply).
- `FORM_STYLES` – `.form-card, .form-grid, .field(-inline/-disabled/-lock/-help), .field-group, .form-actions, .form-error, .settings-ok, .settings-head, .settings-legend, .origins, .origin-row, .origin-name`.
Used by: home, devices (incl. MIXED_VALUE), overview (gateway wizard), settings (locked fields, origins), simulation/tests (styles only).

### 10 `lib/sender_gateway.js`
Exports:
- `SENDER_PICKER_STYLES`.
- `BUS_GATEWAY_TYPES = ["fam14","fgw14usb","ftd14"]`, `isBusGatewayType(type)`.
- `senderTargets(gateways)` – non-bus gateways with a base id.
- `defaultGatewayChoices(gateways)` – bus gateways + any with base id (home step 4 "Use for all devices").
- `gatewayOption(gateway, {selected})` – `<option>` with name only (+ " · bus"), tooltip "<name> - the RS485 bus itself: the local sender addresses 00-00-B0-xx" / "<name> - base id <id>".
- `senderGatewayOf(gateways, gatewayId, senderId)` – `00-00-…` → own bus gateway; else gateway with matching base id prefix (first 8 chars).
- `renderSenderPicker(device, gateways, {label="Switched by"})` – "" for non-editable / no sender eep / no target. `select[data-sender-gateway="address|gateway_id|bus|radio"]`, option "own address" when no match; wireless devices get `button.action.small[data-sender-teach-in]` "teach in". Tooltips explain FAM14 write vs learn mode.
- `bindSenderPickers(ctx, root, reload)` – bus: on change → confirm `Let "<name>" switch this device?…` → `eltako/devices/sender_gateway` → alert result → reload, reverts select on cancel/failure; wireless: button → confirm `Teach this device in on "<name>"?…`. Empty selection → alert "Pick the gateway which should switch this device first."; failure → alert lastError or "The gateway could not be changed."
- `assignSenderGateway(ctx, {targetGatewayId, gatewayId?, address?})` – WS `eltako/devices/sender_gateway` `{target_gateway_id:Number, gateway_id?:Number, address?}`; without gateway_id = every bus.
- `describeAssignResult(result)` – multi-line report: "<target> (<base id>):", "N devices now send with an address of this gateway, x/y actuators took it.", per-device `address  previous  ->  new`, "Not written (these keep their old sender):", "Left alone:", bus errors.
Used by devices (picker, D3), home (step 4 + teach-in popup H8/H13). (tests.js has its own `_gatewayOptions`, not this lib.)

### 11 `lib/telegram_form.js`, `lib/utils.js`, `lib/styles.js`

#### telegram_form.js
`descriptorFor(form, eep)`, `infoOf(descriptor, field)` (fallback number), `valueOf(descriptor, values, field)` (entered ‖ profile default ‖ 0), `relevantFields(descriptor, values)` (conditional field sets, e.g. central command switch vs dim), `decidesTheFields(descriptor, field)`, `fieldControl(...)` (choice → select with labels; else number with min/max/step), `fieldLabel` (underscores → spaces + `<span class="unit">`), `renderFields(descriptor, values, attrs)` (labels with `title=help`), `collectValues` (numbers where numeric, missing → 0). Source: `eltako/send_telegram_form` (fetched by pages). Used by control (C1) and telegrams (T2).

#### utils.js
`escapeHtml`, `formatNumber` (locale, "-"), `formatBoolean` (yes/no/-), `formatInterval` (s/min/h), `formatTime` (HH:MM:SS.mmm), `formatDateTime`, `formatDuration(fromIso)` ("x d y h", "x h y min", "x min", "x s"), `formatDecodedValue`, `decodedToText` (filterable string, skips `eep_string`), `formatDecoded(decoded, limit=6, {skipFalse=true})` (`.kv` chips + "+N"), `basename` (unused), `icon(mdi, glyph)` (`<ha-icon>` if registered else `<span class="glyph">`), `card(label, value, modifier, hint)`, `chip(label, value)`, `definitionRows(rows)`, `sortRows(rows, column, desc)` (nulls last), `matchesFilter(needle, values)`, `toCsv(columns, rows, delimiter=";")`, `download(filename, content, mime)` (Blob + object URL, revoked after 5 s), `timestampForFilename()` (ISO, `:`/`.`→`-`, 19 chars). `formatBoolean`, `basename`, `describeBusScan` (bus_scan) are not imported by any page.

#### styles.js – `STYLES`
CSS custom properties on `:host`: `--eltako-blue: #0064AF`, `--eltako-blue-light: #4C9FD8`, `--eltako-accent` (= blue; = blue-light under `prefers-color-scheme: dark`), `--eltako-border` (20 % blue into `--divider-color`), `--eltako-muted` (`--secondary-text-color`), `--eltako-card` (`--card-background-color`), `--eltako-tint` (6 %), `--eltako-tint-strong` (13 %), `--eltako-hover` (9 %), `--eltako-warn` (`--label-badge-yellow`, #F0A202), `--eltako-radius: 12px`; plus `--eltako-watermark` set by the shell. Host background = 4 % blue into `--primary-background-color`; font Roboto 14 px. HA theme vars consumed: `--primary-text-color, --secondary-text-color, --divider-color, --card-background-color, --primary-background-color, --text-primary-color, --label-badge-green/red/yellow, --error-color, --info-color, --paper-font-body1_-_font-family`.

Notable classes: layout (`.shell`, `.shell::before` watermark mask 5 %/7 % dark, `.topbar`, `header.app-head`, `.brand*`, `.prerelease-tag`, `.brand-logo` 52 px/40 px mobile, `.menu-fallback`, `nav`, `nav a(.active)`, `nav a .badge`, `nav .mode-switch` sticky right 84 px, `main`, `header.page-head`, `.head-status`); pieces (`.pill(.on/.off/.warn/.link)`, `.cards/.card(.warn/.good)/.card-value/-label/-hint`, `.tiles/.tile*`, `.chips/.chip`, `.toolbar/.spacer`, inputs, `label.check`, `button.action(.small/.primary/.danger/:disabled)`, `.table-wrapper` (60 % translucent), `table`, sticky `thead th`, `th[data-sort]` with `.sorted`, `table.clickable`, `td.num`, `.mono`, `.hint`, `.dir.incoming/.outgoing`, `.unknown-row`, `.tag(.taught/.unknown/.role/.source-yaml/.source-ui/.simulated "⚗ ")`, `tr.simulated-row`, `tr.bus-device-row`, `tr[data-address]` pointer, relation highlight `tr.relation-origin/.relation-target`, `.hint-inline`, `tr.channel-row`, `tr.taught-in-row`, `.eep-devices*`, `.candidate`, `.tree`, `.bus-heading`, `tr.linked`, `.stale`, `.detail-drawer` (+ keyframes `eltako-drawer-in`, `.sensor-line`), `tr.telegram-flash` (keyframes `eltako-telegram-flash`, 1.4 s), `td.actions`, `.decoded`, `.kv(.more)`, `tr.detail(.visible)`, `.empty`, `.notice(.warn)`, `pre`, `code`, `a.link`, `.footnote`, `.links`).
Responsive (`max-width: 640px`): smaller header, nav no-wrap + horizontal scroll, nav labels hidden except active link, mode switch pinned (right 62 px) with only active label, smaller main padding.

---

### 12 Uncommitted working-tree diff (`git diff HEAD`)
Only `eltako-panel.js` (+71/−19) and `lib/styles.js` (+57) changed; onboarding, types.d.ts and other lib files unchanged.

**eltako-panel.js**
- Adds `MENU_POSITION_STORAGE_KEY = "eltako-menu-position"` and `_menuPosition()`: localStorage value `top|side` wins, else `integrationInfo.general_settings.ui_menu_position === "side"` → side, default `top`. Read-only – no UI writes the localStorage override.
- `_render()` sets `.shell[data-menu-position]` on every render (so a changed setting applies on next render without reload, once `integrationInfo` is reloaded).
- Adds `NAV_GROUPS`: Operate `[overview, devices, control, configurations]`, Diagnose `[telegrams, radio, reception, statistics, logs]`, Tools `[tests, simulation]`, System `[settings, help, about]`. In expert mode nav renders `<div class="nav-group" data-nav-group><div class="nav-group-label">` per non-empty group. **Risk:** an expert page whose id is not listed in NAV_GROUPS (e.g. the future `buses`) disappears from the nav.
- Nav label uses `page.navLabel || page.title` (new optional page field, not in types.d.ts).
- Moves `<nav>` and the logo `<img>` inside `header.app-head` (one header row).
- Mode switch wrapped in `.mode-switch-wrap` with a `<span class="mode-label">View</span>`.

**styles.js**
- `nav .nav-group {display: contents}`, `.nav-group-label {display:none}` in top layout → **top layout shows no group labels/dividers** (spec 2.4 wants label + divider).
- One-row header (`min-height: 72px`), nav inside header scrolls horizontally, `.mode-switch` static.
- `header.app-head .brand-logo { display: none; }` → **Eltako logo hidden in all layouts** (spec 2.1 says logo [keep]); side-layout logo rules then have no effect.
- Side layout: `.shell[data-menu-position="side"]` grid `220px | 1fr`, vertical nav, uppercase group labels, mode switch at bottom; collapses back to top bar at **≤640 px** (spec 2.4 says 700 px).

---

### 13 Parity mapping

| Code | Matrix IDs supported |
|---|---|
| shell routing/modes/nav/badge/visible | all rows indirectly (page hosting); spec §2.2, §2.5 – no matrix ID of its own. Tests visibility → TE1; simulation badge → SI1; home badge → H16 |
| shell telegram subscription + `onTelegram` | H5, T1 (pause), R1, D2 (row flash in devices) |
| shell `renderRecordingDisabled`, `needsRecording` | T1, R1, S1, ST1 |
| shell `loadStatistics`/`loadRecentTelegrams` | ST1, T1, H16 |
| activity.js / bus_scan.js / busy locks | H14, H12, H18, D4 (per-bus progress + cancel), D5, D6, O3 |
| details.js | H9, H10, H15 (gateway details), T3, ST1 (identify popup), D11 (`renderModal` for editor/type popup), H6/H7/H8 (popups via renderModal) |
| entity_hub.js | H2, H3, H4 |
| form.js | D11, H6, H16/H17 (add form), O2 (gateway wizard), SE1 (locked fields, origins) |
| sender_gateway.js | D3, H8, H13, D6 (`gatewayOption`) |
| telegram_form.js | T2, C1 |
| utils.js | T4/R1/S1/ST1 (CSV `toCsv`, `download`, filenames), L1 (download), D12/K1 (export download), A1/HE1 (cards/chips) |
| styles.js | all (visual tokens) |
| api.js | all |
| onboarding | none |

### 14 NOT IN MATRIX (must-keep candidates)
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


---

# Part 2 – home, control, configurations

## Inventory 2: home.js, control.js, configurations.js

Baseline: `git show HEAD:custom_components/eltako/frontend/pages/<file>`. HEAD is byte-identical to tag v2.2.4 for the frontend.
WIP section (part D) = `git diff HEAD -- pages/home.js` (+ one line in devices_config.js).
Parity matrix: `docs/ui-redesign/requirements/spec.md` §3. Line numbers below refer to the HEAD version.

Shared helpers these pages call (and the WS commands behind them):
- `devicesConfigPage._importConfigFiles(ctx, files)` (devices_config.js:177): `eltako/config/import` `{content, dry_run:true}` per file → one `confirm()` with a preview → `eltako/config/import` `{content, dry_run:false}` per file → `alert` with totals. A single file goes through `_importConfigFile` (devices_config.js:145), same flow. Confirm text: `Import from '<name>' (<format>):\n\n- <gw> (<type>, base id <id>): N devices | - ALREADY CONFIGURED, will be skipped ...\n\nProceed?`; for several files: `Import N configuration files?\n\n...Proceed?`. Result: `Imported X gateway(s), Y device(s) and Z unknown device(s).` + `Notes:`.
  - Side note: after the import it calls `this.load(ctx)` where `this` is the **devices_config** page, not home. Home reloads only through the following `ctx.requestRender()` (it is not certain that this re-runs `home.load`; check the shell).
- `devicesConfigPage._exportConfiguration(ctx)` (devices_config.js:229): `eltako/config/export` → download `exported.filename || "eltako-backup.yaml"` (MIME `application/yaml;charset=utf-8`). Error: `Export failed:\n<msg>`.
- `assignSenderGateway` (lib/sender_gateway.js:211): `eltako/devices/sender_gateway` `{target_gateway_id, gateway_id?, address?}`; the result is shown with `describeAssignResult`.
- `renderDetails` / `deviceDetails` / `renderGatewayDetails` / `bindDetails` / `renderModal` / `bindModal` / `openInHomeAssistant` / `canOpenInHa` (lib/details.js).
- Panel ctx (eltako-panel.js:470ff): `ctx.api`, `ctx.hass`, `ctx.state`, `ctx.root`, `ctx.entities` (entity hub), `ctx.setMode`, `ctx.loadIntegrationInfo` (`eltako/integration_info`), `ctx.loadStatistics` (`eltako/telegram_log/statistics`), `ctx.refreshActivity`, `ctx.requestRender`, `ctx.requestContentRender(immediately)`, `ctx.navigate`.
- Shell: `standaloneOnly` pages are filtered out unless `window.eltakoStandalone` is set (panel:36-45). `page.visible(ctx)` and `page.badge(ctx)` are evaluated in the nav (panel:657-658). `isEditing` suppresses the refresh timer (panel:329) and content re-render (panel:429). The shell calls both `afterRender` and `bind` after each content render (panel:783-786).

---

### A. `home` — "My devices" (HEAD = v2.2.4)

#### A.1 Page meta
| key | value |
|---|---|
| id | `home` |
| title | `My devices` |
| subtitle | `All your ELTAKO devices - grouped by room` |
| icon / glyph | `mdi:home-outline` / `⌂` |
| modes | `["user"]` (it is the user-mode home page) |
| standaloneOnly | no |
| visible() | none |
| badge() | count of `ctx.state.statistics.unknown_devices` (string), otherwise `null`. That is the number of not-yet-configured senders. |
| refreshMs | **none on purpose** (comment at line 75). The page updates itself through the entity hub, `onTelegram` and its own polling while detection runs. |
| isEditing | **not defined**. Without refreshMs it is not needed. |
| leave(ctx) | clears `ctx.state.simpleDetails`, unsubscribes the entity hub, clears `_detectTimer` and `_discoverTimer`, resets `_detectPending` |
| onTelegram(ctx, telegram) | card flash plus "last reported just now". For unknown addresses it reloads the statistics (debounced). |

#### A.2 WS commands / service calls
| command | params | purpose |
|---|---|---|
| `eltako/devices/form` (WS.DEVICE_FORM) | – | add-form descriptor (platforms, fields, device_types, gateways, areas); cached in `ctx.state.deviceForm` |
| `eltako/devices/list` (WS.DEVICE_LIST) | – | configured devices → `ctx.state.configuredDevices` |
| `eltako/plug_and_play/status` (WS.PNP_STATUS) | – | detection status/report → `ctx.state.plugAndPlay`; polled every 2 s while running |
| `eltako/integration_info` (via ctx.loadIntegrationInfo) | – | gateways, `gateways_not_set_up`; polled every 1 s (max 30 s) by `_waitForGateways` |
| `eltako/telegram_log/statistics` (via ctx.loadStatistics) | – | `unknown_devices` (Newly discovered, badge), `devices[].entity_ids` (fallback entity lookup) |
| `eltako/plug_and_play/run` (WS.PNP_RUN) | `{ rescan_bus: true }` | full search (ports, network, every bus) |
| `eltako/plug_and_play/cancel` (WS.PNP_CANCEL) | – | cancel the running search |
| `eltako/devices/remove_all` (WS.DEVICE_REMOVE_ALL) | `{}` | first half of "Remove all & search again" |
| `eltako/devices/add` (WS.DEVICE_ADD) | `{gateway_id, platform, device}` | Add device popup |
| `eltako/devices/update` (WS.DEVICE_UPDATE) | `{gateway_id, platform, device, address: originalAddress}` | Rename |
| `eltako/devices/remove` (WS.DEVICE_REMOVE) | `{gateway_id:Number, platform, address}` | remove one device |
| `eltako/devices/sender_gateway` (WS.DEVICE_SENDER_GATEWAY) via assignSenderGateway | per device: `{target_gateway_id, gateway_id, address}`; Step 4: `{target_gateway_id}` (all buses) | teach-in popup / "Use for all devices" |
| `eltako/config/import` (via devices_config) | `{content, dry_run}` | toolbar Import… |
| `eltako/config/export` (via devices_config) | – | toolbar Export YAML |
| `hass.callService(domain, service, {entity_id})` or, in standalone, `eltako/entities/call` `{entity_id, action: service, data:{}}` | – | chip toggle, on/off, cover open/stop/close |
| `ctx.entities.subscribe(entityIds, cb)` (entity hub, not WS directly) | – | live state patching |

#### A.3 Sections in render order (`render`, line 219)
If there are **no gateways** (`integrationInfo.gateways` is empty), `_renderNoGateway` renders instead: Bus hint (setup guide), then Detection card, then the notice `No gateway yet` with the buttons `Search devices` and `Switch to expert mode`.

Otherwise:
1. **Initial Setup guide** (`_renderBusHint`), shown **only if** some gateway has type `fam14` or `fgw14usb`. It is independent of the device count.
2. **Rename form / Add device modal** (`_renderEditor`, when `ctx.state.simpleEditor` is set).
3. **Teach-in popup** (`_renderTeachIn`, when `ctx.state.simpleTeachIn` is set).
4. **Details popup** (`_renderDetails`, when `ctx.state.simpleDetails` is set; device or gateway).
5. **Detection card** (`_renderDetection`): while running, otherwise the last report.
6. **Summary cards** (`_renderSummary`): `Devices`, `Reported today`, `Never reported` (+ hint `check address and type in the expert mode`), `Gateways connected` `n/m`.
7. **Gateways** cards (`_renderGateways`), including "configured but not set up" orphans.
8. **Device groups** (`_renderGroups`), or an empty notice: `No device matches your search.` / `No devices yet. Press <b>+ Add device</b>, or let the integration find them: press a button on a device and it appears below.`
9. **Newly discovered** (`_renderDiscovered`).
10. Footer hint: `Devices which come from <code>configuration.yaml</code> can only be changed there. Everything else can be renamed, moved to another room and removed here.`

#### A.4 Toolbar (renderToolbar / bindToolbar)
| element | exact label / attrs | behaviour |
|---|---|---|
| search | `<input id="simple-filter" type="search" placeholder="Search device or room…">` | `input` sets `ctx.state.simpleFilter` and calls `requestContentRender(true)`. The toolbar is not rebuilt, so focus stays. |
| Import | button `#simple-import-config` `Import…`, title `Import gateways and devices from an EODM project, PCT14 export or Eltako YAML` | clicks the hidden `#simple-import-file` |
| file input | `<input id="simple-import-file" type="file" multiple accept=".eodm,.xml,.yaml,.yml,.txt">` | `change` → `devicesConfigPage._importConfigFiles(ctx, files)` |
| Export | `#simple-export-config` `Export YAML`, title `Export the complete effective Eltako configuration as YAML` | `devicesConfigPage._exportConfiguration(ctx)` |
| Reset | `#simple-reset` class `action danger`, `data-busy-block="any"`, disabled while running, label `↻ Remove all &amp; search again`, title `Removes every device created here and searches again from scratch - including a fresh read of every bus. Devices from configuration.yaml are kept.` | `_resetAndDetect` |
| Add | `#simple-add` `+ Add device` (primary) | `_openAdd(ctx, {})` |

#### A.5 Buttons & actions (content)
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Search devices & teach in` / `Searching…` (`#step-detect`, step 2) | `_startDetection` → `_runDetection` | `plug_and_play/run {rescan_bus:true}` | `any` | yes: `Search for gateways, actuators and sensors?\n\nEvery serial port and the network are searched, then the bus of each gateway is read. This takes a few minutes, and while a bus is read the devices on it do not react. Nothing is changed in your devices - what is found without any doubt is added to Home Assistant, everything else is only listed.` |
| `Default gateway` select `#step-default-gateway` + `Use for all devices` (`#step-apply-gateway`, step 4) | `_applyDefaultGateway`. The button label changes to `programming…` while running; result shown in `alert(describeAssignResult)` | `devices/sender_gateway {target_gateway_id}` | `bus` | yes: `Let "<name>" switch all your devices?\n\nHome Assistant sends with the addresses of this gateway afterwards, and every bus actuator which does not carry its address yet gets it written into its memory. Nothing is removed - what switched a device before keeps switching it.\n\nOnly a write needs the FAM14 connected and locks the bus for a moment; where all the addresses are already in place nothing is written.` |
| `Search devices` (`#simple-detect-empty`, no-gateway notice) | `_startDetection` | `plug_and_play/run` | `any` | yes (same as above) |
| `Switch to expert mode` (`#simple-to-expert`) | `ctx.setMode("expert","overview")` | – | – | no |
| `Cancel search` (`#simple-detect-cancel`, running card) | cancels, then reloads status | `plug_and_play/cancel`, fallback `plug_and_play/status` | none | yes: `Cancel the running search and release all bus operations?` |
| `Search again` (`#simple-detect-again`, report card) | `_startDetection` | `plug_and_play/run` | `any` | yes |
| Reset (toolbar) | `_resetAndDetect`: if nothing is removable, `alert` (`There is nothing to remove - all N device(s) come from configuration.yaml and are not touched. Use "Search devices" to look for new ones.` / `There are no devices yet. Use "Search devices" to look for them.`). Otherwise **one** confirm, then `remove_all`, reload, `_waitForGateways` (up to 30 s, compares total/connected counts against the state before; shows step `The gateways are reloading - waiting for them to connect`), then `_runDetection` without a second confirm | `devices/remove_all`, `integration_info` polling, `plug_and_play/run` | `any` | yes: `Really remove all N device(s) and search again?\n\nEverything listed here is deleted first - names, areas and EEPs you corrected by hand are lost - and then detected from scratch.\n\n[M device(s) from configuration.yaml are kept.\n]Your gateways are kept, and nothing is changed in the devices themselves.\n\nThe search which follows reads every serial port and the bus of each gateway: it takes a few minutes, and while a bus is read the devices on it do not react.` |
| state chip (button `.state-chip.switchable`, `data-service="<id>|<domain>|toggle"`, title `Click to switch <label>`), for light/switch/cover only | toggle | callService / `entities/call` | none | no |
| cover `▲` (title `Open`), `■` (`Stop`), `▼` (`Close`) | `cover.open_cover` / `stop_cover` / `close_cover` | callService | none | no |
| light/switch `on` / `off` (primary when on, `data-entity`) | toggle; label is patched live | callService | none | no |
| `details` (card foot, title `Address, profile, gateway and everything else about this device`) | opens the device details popup (`simpleDetails={kind:"device",key}`), closes the teach-in popup | – | – | no |
| `teach-in` (card foot, only if `_teachInChoices` is not empty; title `Which gateway switches this device - and the teach-in which puts its address into the device`) | opens the teach-in popup | – | – | no |
| `rename` (card, only if `device.editable`) | opens the Rename form (`simpleEditor.mode="edit"`), closes details, scrolls into view | – | – | no |
| `remove` (card, danger, only if editable) | removes the device | `devices/remove` | none | yes: `Remove "<name>" from Home Assistant?\n\nThe device itself is not changed - it can be added again at any time.` |
| `from configuration.yaml` (note instead of rename/remove) | – | – | – | – |
| gateway card `details` (title `Port, base id and everything else about this gateway`) | gateway details popup | – | – | no |
| orphan gateway `Open expert mode` (`data-simple-to-expert`) | `ctx.setMode("expert","overview")` | – | – | no |
| `+ add` (Newly discovered card, primary) | `_openAdd(ctx,{address, eep, platform, name: hw_type || "Device <addr>"})` from `data-simple-adopt="addr|eep|platform|hw_type"` | – | – | no |
| `Write into the device` (bus device) / `Send teach-in` (wireless) (`#teach-in-send`, teach-in popup) | `_sendTeachIn` → assignSenderGateway; `alert(describeAssignResult)`; closes the popup; reloads | `devices/sender_gateway {target_gateway_id, gateway_id, address}` | **none** (no data-busy-block on it) | yes: bus `Let "<gw>" switch "<dev>"?\n\nIts address is written into the device and Home Assistant sends with it afterwards. Nothing is removed - what switched this device before keeps switching it. Only a FAM14 can write, so it has to be connected; the bus is locked for a moment.`; wireless `Teach "<dev>" in on "<gw>"?\n\nPut the device into its teach-in mode now - the teach-in telegram is sent through that gateway and its address is stored as the sender of this device. A device which is not in teach-in mode ignores the telegram, so it can simply be sent again.` |
| `Open in Home Assistant` (details popup, `data-ha-device`, only if `canOpenInHa`, i.e. `ha_device_id` set and not standalone) | `history.pushState('/config/devices/device/<id>')` + composed `location-changed` event | – | – | no |
| `Rename` / `Remove` (details popup actions, editable only) | same handlers as the card buttons | as above | – | Remove: yes |
| `Close` (`#details-done`), `×` (`#details-close`), backdrop click | close details/teach-in popup | – | – | no |
| `Save` (Rename) / `Create device` (Add) (`#simple-save`) | `devices/update` or `devices/add`; on error shows `.form-error` (`Could not save the device.` fallback) and keeps the values | update/add | none | no |
| `Cancel` (`#simple-cancel`), `×` (`#simple-close`), backdrop `[data-simple-backdrop]` | close the editor | – | – | no |
| `Close` (Add modal when the backend delivered no form definition) | closes | – | – | no |

Busy locking: `_syncDetectButton` disables `#simple-reset`, `#step-detect`, `#simple-detect-empty` and `#simple-detect-again` while `plugAndPlay.running` or `_detectPending`, and restarts polling.

#### A.6 Columns / filters / search / sort / grouping
- Search (`ctx.state.simpleFilter`, `matchesFilter`) checks: `device.name`, `device.address`, `device.external_address`, `device.area`, and the platform label (`PLATFORM_LABELS[platform]`). It does **not** check entity ids, gateway name or model.
- Grouping: by `device.area.trim()`, falling back to `"Without room"` (ROOMLESS). Groups are sorted with `localeCompare`, and `Without room` is always last. Group header: `◈ <room>` + `N device(s)`.
- Inside a group, cards are sorted by `name || address` (`localeCompare`).
- No filter chips and no kind sub-grouping.
- Summary: `Reported today` = activity `silent_since_seconds < 86400`; `Never reported` = no activity; `Gateways connected` is `good` only when all are connected.
- Card: icon per platform (PLATFORM_ICONS), name, platform label (PLATFORM_LABELS: `Light, Switch, Cover, Heating, Sensor, Button / contact, Button, Selection, Time, Value`), `simulated` tag (title `No hardware: this device is simulated (see the simulation page in the expert view)`), one **state chip per entity** (except STATELESS_DOMAINS `button, datetime, event, text`; a chip stays hidden until it has a value), controls, status line (`never reported yet` / `last reported: unknown` / `last reported just now|N min ago|N h ago|N days ago`), foot buttons.
- Card CSS states: `.silent` (dashed border, no activity), `.simulated-card` (warn left border), `.new` (discovered), `.telegram-flash` (1.4 s animation).
- Gateway cards: name, type, `simulated` tag, chips `Status connected|not connected` and `Devices <count>`, note = `serial_path` or `No connection - check the plug, the port and the power supply.`. Orphans (`integrationInfo.gateways_not_set_up`): `Configured but not set up by Home Assistant - it does nothing. The expert mode can set it up again or remove it.`
- Newly discovered: `statistics.unknown_devices` **filtered to entries with `suggested.platform`**. Header `Newly discovered` + `N device(s) sent something but is/are not set up yet`. Card: `hw_type || "Device <addr>"`, address, `Looks like a <Platform> (<eep>, <confidence>).`

#### A.7 Popups / modals
1. **Rename form** (`simpleEditor.mode="edit"`). This is an inline `form-card` `#simple-editor`, not a modal. Title `Rename <name>`. Fields: `Name` (text, required, help `How the device is called in Home Assistant.`) and `Room` (combo, options = `deviceForm.areas` = HA areas, free text allowed, help `Devices are grouped by room on this page.`). Info line: `Address <id>, type <label>, profile <eep> – those can be changed in the expert mode.` Buttons `Save` / `Cancel`. An emptied room deletes `area` explicitly.
2. **Add device modal** (`renderModal`, wide, title `Add device`, subtitle = platform label). Fields: `Gateway *` (select of `deviceForm.gateways`, help `Which gateway this device talks to.`), `Type *` (platform select, help = platform.help), `Device` (optional model select `— select a device (optional) —`, help `Selecting a device prefills its EEP and sender EEP - all values stay editable.`), then the backend `platform.fields` via `renderFields`. Buttons `Create device` / `Cancel` + note `The values are validated by the integration - exactly like in the expert mode.`. Behaviour: changing the platform resets the template. A template sets `eep`, `sender.eep`, and `name` = hw_type if empty. **Sender id auto-suggestion** `_fillSenderId`: bus `00-00-00-xx` → `00-00-B0-xx` or the next free `00-00-B0-01..FF`; wireless → base_id + 1..127, first free (avoiding used addresses, external addresses and sender ids). It re-runs when the `id` field changes (uppercased). Defaults: platform `binary_sensor`, the first gateway. Fallback notice when there is no descriptor: `The backend did not deliver any form definition. Reload the page - if it stays this way, the integration did not start up completely.`
3. **Device details popup** (`renderDetails(deviceDetails(...))`). Rows: `Address`, `Address on the radio`, `Room` (`not assigned`), `Profile (EEP)`, `Gateway`, `Sender address`, `Sender profile`, `Taught into the device` (`yes` / `no - it will not react yet` / hidden when null), `Last reported`, `Comes from` (`configuration.yaml` / `the web ui`), `Simulated`. Section `Entities in Home Assistant` (chips `entity_id` + value or `no value yet`, `data-entity` so they patch live). Note for YAML devices: `This device is declared in <code>configuration.yaml</code> and can only be changed there.` Actions: `Open in Home Assistant` (canOpenInHa), `Rename`, `Remove` (editable only), `Close`.
4. **Gateway details popup** (`renderGatewayDetails`). Rows: `Status`, `Number`, `Model`, `Connection`, `Base id`, `Protocol`, `Baud rate`, `Reconnects by itself`, `Devices on it`, `Simulated`. Includes `Open in Home Assistant` where possible.
5. **Teach-in popup** (`renderDetails`). Subtitle `Teach-in - <Platform>`. Rows: `Device address`, `Switched by` (current owner gateway or `no gateway of this installation`), `Sender address` (or `not set`). Section `Which gateway should switch it?` with select `#teach-in-gateway` (choices: own bus gateway first if it is a bus device, then `senderTargets(gateways)`; preselected = picked → current → first). Help text differs for bus and wireless (`It gets an address of this gateway written into its memory - only a FAM14 can write, so it has to be connected. Nothing is removed: what switched this device before keeps switching it.` / `Put the device into its teach-in mode first (rotary switch to <b>LRN</b>, or whatever its manual says), then send. ...`). Action `Write into the device` / `Send teach-in`. Choices are empty (and the button hidden) when: the device is not editable (YAML), the platform is not in `light, switch, cover, climate`, or there is no `sender.eep`.
- Only one popup at a time: opening details clears teach-in and vice versa; rename clears details.

#### A.8 localStorage / sessionStorage
- `localStorage["eltako-simple-setup-open"]` = `"1"` / `"0"` (SETUP_OPEN_KEY). Missing means open. Written on the `toggle` event of `#simple-setup`. try/catch, defaults to open.
- No sessionStorage.

#### A.9 Settings keys read
- None directly. Indirect: `plug_and_play/run` may answer `started:false`, reason ≠ `already_running`, which shows `The search was not started - plug & play is switched off in the settings.`

#### A.10 ctx.state fields / deep links
- Reads/writes: `simpleFilter`, `simpleEditor` `{mode, platform, gatewayId, values, originalAddress, deviceType, error}`, `simpleDetails` `{kind:"device"|"gateway", key}`, `simpleTeachIn` `{key, gatewayId}`, `deviceForm`, `configuredDevices`, `plugAndPlay`, `integrationInfo`, `statistics`.
- Device key format: `"<platform>|<address>|<gateway_id>"`.
- `ctx.setMode("expert","overview")` from: `Switch to expert mode`, orphan `Open expert mode`.
- No `ctx.navigate` calls and no hash parameters / prefill from other pages. `_openAdd` is local; there is no `ctx.openAdd` in v2.2.4.
- `ctx.refreshActivity?.()` after starting a search (banner appears immediately).
- In-instance (not ctx) state: `_detectPending`, `_addedSeen`, `_detectTimer`, `_discoverTimer`, `_unwatchEntities`.

#### A.11 Live behaviour
- Entity hub: every `[data-entity]` is subscribed after each render. `_applyEntityState` patches the chip label (strips the device-name prefix from friendly_name), the value text (`state + unit`; empty for unknown/unavailable, which hides the chip; the row hides when all chips are hidden), and the on/off button label plus the `primary` class.
- `onTelegram`: matches `telegram.address` / `telegram.local_address` against `article[data-address]` / `[data-external]`. It flashes the card, sets the status `last reported just now`, removes `.silent`, and updates `device.activity` or `device.sender_activity` in state (the sender address of an actuator counts separately). Unmatched and `!telegram.known` and no editor open and not already listed → `ctx.loadStatistics()` after a 2 s debounce, then content re-render (a new card appears under Newly discovered).
- Detection polling: every 2 s while running. Full `load` only when `devices_added` grows (the list fills during the run). Final `load` at the end. Polling stops when `#simple-filter` is gone (page left).
- Optimistic running state while the start is pending, so the card does not blink.
- `_runDetection` start answers: `A search is already running - its result appears here when it is done.` / `The search was not started - plug & play is switched off in the settings.` / `Could not start the search.`.

#### A.12 Detection card details (H14)
- Running: `Searching for devices…`, `pnp.step` (or `Detection is running`). If `stage==="bus"`: ` - reading the bus|the N buses takes a few minutes, your devices do not react meanwhile.` Counter `N device(s) found and added so far - they are in the list below already. More appear while the search runs.` or `Every device which is identified is added right away - you do not have to wait for the end of the search.` No own progress bar (intentional, the banner shows it). `Cancel search`.
- Report: `Found N new thing(s)` / `Nothing new found`; `Last search <duration> ago: N gateway(s)|no new gateway, N device(s) added|no new device.`; skipped hint `... could not be identified for sure - add it/them with <b>+ Add device</b>.`; `senders_taught_in` line `N sender address(es) was/were programmed into the actuators – ...`; chip lists for skipped (address + device_class, title = reason), gateways added, devices added; `N possible gateway(s) could not be identified for sure - confirm it/them in the expert mode.`; `Search again`.

#### A.13 Initial Setup guide details (H11–H13)
- `<details class="notice bus-hint" id="simple-setup">`, summary `Initial Setup` + `done/4`.
- Step 1 `Connect the FAM14 by USB`: done if a gateway of type `fam14` exists.
- Step 2 `Search the devices and teach them in`: done if `plugAndPlay.last_report.started_at` is set; button described above.
- Step 3 `Check the list below`: done if at least one device exists.
- Step 4 `Optional: pick the gateway for everyday use`: done if every bus actuator (address `00-00-00-*` with sender) has a sender owned by a non-bus gateway. The select lists `defaultGatewayChoices(gateways)` with the current owner preselected (only if all actuators share one owner). If no target exists: `No gateway with addresses to hand out – a wireless gateway reports its base id as soon as it has been connected once.`

#### A.14 Import formats
- `accept=".eodm,.xml,.yaml,.yml,.txt"`, `multiple`. Multiple files are previewed as one batch with one confirm. The format is detected by the backend (`preview.format`).

#### A.15 Parity mapping (home)
| function | matrix |
|---|---|
| room grouping, `Without room` last, cards | H1 |
| switchable state chip | H2 |
| cover ▲■▼, on/off buttons | H3 |
| entity hub patching, no refreshMs | H4 |
| telegram flash + last reported | H5 |
| rename form (name + room with HA areas combo) | H6 |
| remove + confirm (card and details popup) | H7 |
| teach-in popup (gateway picker + write/send) | H8 |
| device details popup | H9 |
| Open in Home Assistant | H10 |
| Initial Setup 4 steps, done ticks, localStorage fold | H11 |
| step 2 search (`rescan_bus`) | H12 |
| step 4 default gateway | H13 |
| detection progress + report, cancel | H14 |
| gateway cards + orphans | H15 |
| Newly discovered + `+ add` prefill | H16 |
| toolbar search / Import… / Export YAML / Reset / + Add device | H17 |
| reset: one confirm, waits for gateways, full search | H18 |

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

### B. `control` — "HA Entities" (HEAD = v2.2.4)

#### B.1 Page meta
| key | value |
|---|---|
| id | `control` |
| title | `HA Entities` |
| subtitle | `The Home Assistant entities of your devices - switch, dim, move, adjust` |
| icon / glyph | `mdi:toggle-switch-outline` / `⏻` |
| standaloneOnly | **true** (hidden in HA) |
| modes | `["user", "expert"]` |
| visible / badge | none |
| refreshMs | `3000` |
| isEditing | `true` while any send form is open (`Object.keys(ctx.state.controlSendOpen).length > 0`) |
| leave | none. The `eltako/entities/subscribe` subscription is never closed; it is guarded by `this._unsubscribe`. |

#### B.2 WS commands
| command | params | purpose |
|---|---|---|
| `eltako/entities/list` | – | entities → `ctx.state.controlEntities` (every refresh) |
| `eltako/devices/list` | – | `configuredDevices` (sender, eep, sender_taught_in; re-read on every refresh) |
| `eltako/send_telegram_form` (WS.SEND_TELEGRAM_FORM) | – | EEP descriptors → `ctx.state.telegramForm`; read once (only if `.eeps` is missing) |
| `eltako/entities/subscribe` (subscribeMessage) | `{type}` | live state push; patches `tr[data-entity] .entity-state` |
| `eltako/entities/call` | `{entity_id, action, data}` | all controls |
| `eltako/devices/teach_in` (WS.DEVICE_TEACH_IN) | `{gateway_id, address}` | per-row teach in |
| `eltako/send_telegram` (WS.SEND_TELEGRAM) | `{gateway_id, sender_id, eep, fields}` | per-row telegram send |

#### B.3 Sections (render order)
- Toolbar: filter input, then the type bar (chips, separator, `All`, `Reset`).
- Empty state: `No entities. Configure devices on the 'Device config' page first.` / `Nothing to show - no entity matches the filter and the kinds switched on above.`
- One block per **area** (`entity.area` or `Without area`, which sorts last; others alphabetical): `📍 <area>` + a table with columns **`Entity` | `State` | `Control` | `Message`**.
- Row: name + kind label (PLATFORM_LABEL: `Light, Switch, Cover, Heating/cooling, Selection, Button, Sensor, Contact`), sub-line `entity_id · eep`. State = `state unit` or `—`. Controls. Teach-in button. `telegram…`/`close` toggle. The Message cell shows errors and results.
- Optional send row below an entity (`tr.send-row`, colspan 4).

#### B.4 Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| light `On` / `Off` | turn_on / turn_off | `entities/call` | none | no |
| light brightness slider (range 0–255, only if `supported_color_modes` includes `brightness`, title `Brightness`) | on `change`: `turn_on {brightness}` | `entities/call` | none | no |
| switch `On` / `Off` | turn_on / turn_off | `entities/call` | none | no |
| cover `▲` `■` `▼` | open_cover / stop_cover / close_cover | `entities/call` | none | no |
| cover position slider (0–100, default 50, title `Position (100 = open)`) | `set_cover_position {position}` | `entities/call` | none | no |
| climate number input (step 0.5, min `min_temp`??5, max `max_temp`??30, title `Target temperature`) | `set_temperature {temperature}` | `entities/call` | none | no |
| climate hvac select (if `hvac_modes`) | `set_hvac_mode {hvac_mode}` | `entities/call` | none | no |
| select dropdown | `select_option {option}` | `entities/call` | none | no |
| button `Press` | press | `entities/call` | none | no |
| `teach in` / `teach in (missing)` (primary when `sender_taught_in===false`; hidden when `true`; tooltip explains missing vs unknown) | teach the sender in. Message cell: `written into the device memory` (result.kind `bus_memory`) / `teach-in telegram sent` / error / `teach-in failed` | `devices/teach_in` | **none** | **no** |
| `telegram…` / `close` (title `Build a telegram out of the values of <eep> and send it`) | toggle the send form (`controlSendOpen[entity_id]`) | – | – | no |
| `Send` (send row) | `collectValues(descriptor, values)` → send; note `sent: <telegram>` / `not sent: <msg>` | `send_telegram` | none | no |
| type chips `Lights, Switches, Covers, Heating, Selections, Buttons, Contacts, Sensors, Teach-in` (with count; hidden when the count is 0; `aria-pressed`) | toggle a kind (`controlTypes[key]`) | – | – | no |
| `All` (title `Show every kind of entity`) | all kinds on | – | – | no |
| `Reset` (title `Back to the devices you operate - sensors and teach-in buttons off`) | back to the defaults | – | – | no |

#### B.5 Filters / sort / grouping
- Filter `#control-filter`, placeholder `Filter name or entity id…`. Case-insensitive substring match on `entity_id` and `name` → `ctx.state.controlFilter`; `requestContentRender()`.
- Only platforms in `light, switch, cover, climate, select, button, sensor, binary_sensor` are shown.
- Type defaults: light/switch/cover/climate/select/button **on**; binary_sensor/sensor/teach_in **off**. Legacy start values `ctx.state.controlShowSensors` and `ctx.state.controlShowTeachInButtons` are still honoured. Teach-in entities are matched by `/_teach_in_button$/` and form their own kind, separate from "Buttons". On phones (≤640px) labels are hidden and the bar scrolls horizontally.
- Sort inside an area: by PLATFORM_ORDER (`light, switch, cover, climate, select, button, binary_sensor, sensor`), then by name / entity_id.
- Grouping by area, `Without area` last.

#### B.6 Send form logic
- The device for an entity is found via `device.entity_ids`, falling back to address + gateway.
- Telegram: for SENDER_DRIVEN (`light, switch, cover, climate`) with sender id + eep, it uses the **sender** EEP/address (`as sender`). Otherwise it uses the device's own EEP/address (`as the device itself`). Hidden when there is no descriptor, no fields, or `sendable === false`.
- Fields come from `lib/telegram_form.js renderFields`. Values are kept in `ctx.state.controlSendValues[entity][field]`. A change to a "deciding" field (`decidesTheFields`) re-renders the form. Notes are kept in `ctx.state.controlSendNotes`.

#### B.7 Storage / settings / ctx
- localStorage/sessionStorage: none.
- Settings: none read. A comment mentions that `enable_teach_in_buttons` creates the teach-in entities, but it is not read.
- ctx.state: `controlEntities`, `configuredDevices`, `telegramForm`, `controlFilter`, `controlTypes`, `controlShowSensors`, `controlShowTeachInButtons`, `controlSendOpen`, `controlSendValues`, `controlSendNotes`.
- `ctx.api.hass.connection.subscribeMessage` is used directly.
- No navigate/deep link. The empty text mentions the `'Device config'` page by name, but there is no link.

#### B.8 Parity mapping (control)
Everything maps to **C1** (Entities by area, type bar, send fields, teach-in).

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

### C. `configurations` — "Configurations" (HEAD = v2.2.4)

#### C.1 Page meta
| key | value |
|---|---|
| id | `configurations` |
| title | `Configurations` |
| subtitle | `Browse, save and switch standalone configurations` |
| icon / glyph | `mdi:folder-cog-outline` / `▣` |
| standaloneOnly | **true** |
| modes | `["expert"]` |
| visible / badge | none |
| refreshMs | `10000` |
| isEditing | **none**. The 10 s refresh can re-render while the details dialog is open; the state survives because it lives in ctx.state. |
| binder | uses `bind(ctx, root)`, not `afterRender` (the shell calls both) |

#### C.2 WS commands
| command | params | purpose |
|---|---|---|
| `eltako/standalone/configurations/list` | – | `configurations[]`, `storage_dir` (skipped when a browser folder is selected) |
| `eltako/standalone/configurations/storage` | `{path}` | set the server storage folder → returns storage_dir + configurations |
| `eltako/standalone/configurations/load_empty` | – | load an empty configuration (runtime restart) |
| `eltako/standalone/configurations/load` | `{filename}` | load a server file as active (restart) |
| `eltako/standalone/configurations/load_content` | `{filename, content}` | load a browser-folder file (restart) |
| `eltako/standalone/configurations/save` | `{name}` | save the current config as a server file |
| `eltako/standalone/configurations/export` | – | `{content, filename}` of the active YAML (download, or Save-as into the browser folder) |
| `eltako/standalone/configurations/import` | `{name, content}` | import a YAML into the server folder |
| `eltako/standalone/configurations/details` | `{filename}` | `{filename, description, content}` |
| `eltako/standalone/configurations/delete` | `{filename}` | delete a server file |
| (WS.STANDALONE_CONFIG_SWITCH `.../switch` exists in api.js but is **not used** by this page) | | |
| Browser File System Access API: `showDirectoryPicker({mode:"readwrite"})`, `entries()`, `getFileHandle(create)`, `createWritable()`, `removeEntry()` | | browser-managed folder mode |

#### C.3 Sections (render order)
1. Card `Configuration storage`: field `Standard storage folder` (`#config-storage-dir`, disabled in browser mode), `Choose folder…` (`#config-storage-pick`), `Use folder` (`#config-storage-save`, disabled in browser mode). Help: `Browser-managed folder selected.` / `Default: repository folder <code>standalone_configurations</code>.`
2. Card `Known configurations` with the count + storage dir.
3. Notice: `Descriptions are read from the top-level YAML field <code>description</code>. The summary counts gateways, devices and platforms without changing the configuration.`
4. List: first row **`Empty configuration`** (`Start with the integration enabled but without gateways or devices.`, `0 gateway(s), 0 device(s)`, button `Load`). Then one row per configuration: name, ` · filename`, description (`No description provided.`), stats `N gateway(s), M device(s) (k platform, ...)`, buttons `Load`, `Save as`, `View details`, `Delete`. When there are none: `No YAML configurations found.`
5. Actions: `Save current YAML as…`, `Import YAML…` (+ hidden file input), `Export active YAML`.
6. Details dialog (when `standaloneConfigurationDetails` is set).
7. Loading overlay (when `configurationLoading` is set).

#### C.4 Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Choose folder…` | browser directory picker → read *.yaml/*.yml (description parsed with a regex; counts are 0) → browser mode. Unsupported: `This browser does not support native directory selection. Use the server path field instead.`; error `Could not select the folder: <msg>` (AbortError ignored) | – (FS API) | none | no |
| `Use folder` | sets the server path from the input | `.../storage {path}` | none | no |
| `Load` (Empty configuration) | overlay, then load_empty, then `window.location.reload()` | `.../load_empty` | none | yes: `Load an empty configuration?\n\nThe runtime will restart and remove all gateways and devices.` |
| `Load` (row) | overlay, then load / load_content, then reload page | `.../load` or `.../load_content` | none | yes: `Load '<filename>' as the active configuration?\n\nThe runtime will restart and remove all previously UI-created entities and gateways. Only this configuration will be used.` |
| `Save as` (row) | `prompt("Save the current configuration as:", <row name>)`. Saves the **current active** config under that name. Server: `save`; browser mode: `export` + write `<name>.yaml` | `.../save` or `.../export` | none | prompt only |
| `View details` (row) | dialog with filename, description, `<pre>` content. Browser mode reads from the cached contents | `.../details` | none | no |
| `Delete` (row, danger) | delete the file (server or browser `removeEntry`) | `.../delete` | none | yes: `Delete '<filename>' permanently?` |
| `Close` (`#config-details-close`) | close the dialog | – | – | no |
| `Save current YAML as…` | `prompt("Name for the saved YAML configuration:")` → `_saveAs` | `.../save` or `.../export` | none | prompt |
| `Import YAML…` | file input, then `prompt("Name for this configuration:", <file base name>)` → server import, or write `<name>.yaml` into the browser folder | `.../import` | none | prompt |
| `Export active YAML` | download `result.filename || "eltako-configuration.yaml"` (MIME `application/yaml`) | `.../export` | none | no |

Loading overlay text: `Loading configuration…` / `Please wait until the runtime has restarted and all gateways and entities are loaded.` (`role="alert" aria-live="polite"`).

#### C.5 Import formats
- `<input id="config-file" type="file" accept=".yaml,.yml,.txt" hidden>`. **Single file** (no `multiple`).
- The browser folder lists only `*.yaml` / `*.yml` (case-insensitive).

#### C.6 Storage / settings / ctx
- localStorage/sessionStorage: none. The browser directory handle lives only in `ctx.state.browserConfigurationDirectory` (in memory, lost on reload).
- Settings: none.
- ctx.state: `standaloneConfigurations`, `standaloneStorageDir`, `standaloneConfigurationDetails`, `browserConfigurationDirectory`, `browserConfigurationContents`, `configurationLoading`.
- `window.location.reload()` after a successful load.

#### C.7 Parity mapping
All map to **K1** (Folder, list, load, save as, import, export, details, delete).

#### C.8 NOT IN MATRIX (configurations): must-keep details under K1
1. **Empty configuration** pseudo-row with `Load` (`load_empty`). K1 does not name it.
2. **Browser-managed folder mode** (File System Access API: pick, read, write, delete; descriptions parsed client-side; counts not computed).
3. **Server storage path field + `Use folder`** vs `Choose folder…`.
4. **Loading overlay** during a runtime restart, then a full page reload.
5. Per-row description + gateway/device/platform counts, plus the hint about the `description` YAML field.
6. Known-configurations count card.
7. Restart-warning confirms (texts above).

---

### D. Uncommitted WIP diff (`git diff HEAD -- pages/home.js`, +~508/−78; devices_config.js +1)

#### D.1 Added
- **Toolbar**: search wrapped in `<label class="toolbar-search">` with caption `Search`, placeholder `Device, floor, address`. New **`More ⌄` menu** (`<details id="simple-more">`) with `Import PCT14 / EODM / YAML…`, `Export configuration`, **`Restore a backup…`** (`#simple-restore-config`), separator, `↻ Remove all & search again…` (danger, `data-busy-block="any"`). Primary button renamed to **`+ Add`**.
- **Search** also matches `entity_ids` (joined) and `gateway_name`.
- **Filter chips** (`_renderFilterChips`, `SIMPLE_FILTERS`): `All, Needs attention, Lights, Switches, Shutters, Heating, Sensors & weather, Push buttons, Other`, each with a count; chips with count 0 are hidden except All. State is kept in `ctx.state.simpleKind` (`data-simple-kind`). Combined (AND) with search.
- **KPI row** (`.simple-kpis`): `devices set up`, clickable **`need attention`** tile (`data-simple-kind="attention"`, label adds ` · N never reported`), `reported today`, `gateways · N offline: names | all connected` (tooltip = offline names).
- **Attention model** `_attentionOf`, in priority order: Unavailable (gateway `connected===false`, text `<gw> not connected`), Not controllable (`sender_taught_in===false` for light/switch/cover/climate, text `HA sender <id> not taught in`), Weak signal (`weak_signal` or rssi < −80, label `Weak signal <n> dBm`), Never reported (`Never reported since setup`). Card classes `.attention` / `.unavailable`. Controls of NEEDS_SENDER platforms are disabled when the card is in attention. **Note:** this also covers "Never reported" and "Weak signal", so an actuator that has simply never reported gets disabled controls. Spec 4.5 only names "Not controllable" for disabling. Possible bug.
- **Grouping**: area first, otherwise `_busGroupLabel` (`Bus <bus_label|bus_name|floor|bus>`, else `Wireless · <gw>` / `Bus · <gw>`, else `Without room`). Room groups come before bus groups, each alphabetical. Each group is a `<section class="device-group">` with meta `N of N devices · <bus>` and a `Collapse`/`Show` toggle (`data-simple-group`, `ctx.state.simpleCollapsedGroups`, in memory).
- **Room hint** `No rooms assigned yet – grouped by floor (bus). Assign rooms` when more than 50 % of devices have no area. The link is `data-simple-to-expert`.
- **Group banners**: offline gateway `The <gw> is not connected. N device(s) show as unavailable.` + `Connect gateway`; senders missing `Home Assistant cannot control N actuator(s) yet.` + `Teach in all`. **Both buttons only call `setMode("expert","overview")`** (`data-simple-to-expert`). They do not open the gateway wizard and do not call `eltako/bus/teach_in_senders`; there is no `data-busy-block`.
- **Kind sub-groups** when a group has more than 12 devices (`KIND_ORDER`/`KIND_LABELS`). A DALI block is collapsed by default unless a search is active, with `Show N`/`Hide N` + `most groups are not used` (`ctx.state.simpleCollapsedKinds`).
- **Card redesign**: title with ellipsis + `title` attribute, lock icon for `source==="yaml"`, sub-line `_deviceMeta` (product · channel · bus · address as a decimal position, or `<product> · wireless via <gw>`), **one state pill** (`_renderCardState`: On/Off, `n %`/Open/Closed, climate current temperature, `–` for button/event, or the attention label). New **gear icon** (`data-simple-details`, `aria-label="Settings of <name>"`) and **house icon** (`data-ha-device`, `aria-label="Open <name> in Home Assistant"`, hidden in standalone or without `ha_device_id`). Status line `_renderCardStatus` (attention text / `Room temperature from sensor <id>` / `Travel time not measured – N s used` / `relation_text` / `Wireless · <gw> <rssi> dBm` / last reported).
- **Controls**: light/switch become a single full-width `Turn on`/`Turn off` button (`data-service ...|turn_on|turn_off`). Cover: `Up` `Stop` `Down` (text labels instead of ▲■▼). **Climate** `−` / `target <b>x.x °C</b>` / `+` (0.5 steps, clamped to **5–35**, not to the entity's min/max) → `climate.set_temperature`. HVAC mode `<select class="card-select">` when there is more than one mode. Note: the select (`data-climate-mode`) has **no event listener**, so changing the mode does nothing.
- `_callService` gains a `data` parameter (used for the temperature). The standalone call passes `data`.
- `_entitiesOf` now also returns `attributes`.
- `_key` tolerates missing fields (`""` instead of `undefined`).
- Responsive grid: 4 / 2 / 1 columns at ≥1100 / 700–1099 / <700 px.
- Add modal (home + devices_config): template `gfvs_eep` is copied into `editor.values.gfvs_eep`.
- `_shouldShowSetup`: the guide shows only when there are **no devices or a search is running**.
- Dead code: `_renderControlsLegacy` (unused), `_renderChip` and `_renderCardTeachIn` are now **unused**.

#### D.2 Changed order
`Setup (conditional)` → `room hint` → editor → teach-in → details → detection → **KPI** → **filter chips** → **groups** → **Gateways (moved below the groups)** → Newly discovered → footer hint. This matches spec 4.1 apart from the toolbar.

#### D.3 REMOVED or WEAKENED vs v2.2.4 (flag)
1. **Teach-in popup unreachable (H8 regression).** The card no longer renders `_renderCardTeachIn` and no other place emits `data-simple-teach-in`. The popup code and its handler remain, but nothing opens it. The new gear icon opens the **details** popup, which has no Teach-in section (spec 4.7 wants General / Teach-in / Details in one popup; not implemented).
2. **Rename / remove buttons removed from the card (H6/H7).** They are still reachable via gear → details popup (`Rename`/`Remove` actions), so they survive but cost one more click. The rename form is still the old inline form-card, not a "General" tab. For YAML devices the `from configuration.yaml` note on the card is replaced by a lock icon only. The "rename/remove disabled with reason" text in the popup still comes from deviceDetails.note.
3. **The `details` button is gone.** Its role moves to the gear icon (same popup, H9 kept).
4. **Initial Setup guide hidden once devices exist (H11/H13 weakened).** The old condition was "a FAM14/FGW14-USB gateway exists". Now it is `!devices.length || pnp.running`. **Step 4 "Use for all devices" (H13) is therefore unreachable** in a set-up installation unless a search runs. The localStorage fold key is still used. Spec 4.1 asks to keep H11–H13 with the guide "open by default when no device exists", not hidden.
5. **Per-entity state chips removed from cards (H2/H4 partly).** Only one primary pill is shown. Secondary entity values (e.g. a second sensor value, or several channels) disappear from the card. They remain visible only in the details popup.
6. **Chip toggle disabled in attention states**: the attention pill is a `<span>` with no `data-entity`/`data-service`, so it cannot toggle and is not live-patched. Never-reported actuators fall into attention, so their chip-switch is gone (H2 weakened), and their buttons are disabled (H3 weakened).
7. **Live patching inconsistency (H4 bug).** `_applyEntityState` still writes raw `state + unit` into `.state-chip b`, so the pill text changes from `On`/`Off` to `on`/`off`, and for covers from `n %` to `open`. It sets button text to `on`/`off` instead of `Turn on`/`Turn off`, and **does not update `data-service`**. After a live state change, the full-width button still calls the old `turn_on`/`turn_off` (stale direction) and is mislabelled.
8. **"Never reported" KPI tile and its hint `check address and type in the expert mode` removed.** They are folded into the attention tile label. The `Devices` label became `devices set up`.
9. **Toolbar tooltips removed** (Import, Export, Reset titles). `Export YAML` was renamed to `Export configuration`. **`Restore a backup…` is only a second trigger of the same import file input**, not a separate restore flow. The empty-state text still says `+ Add device` while the button now says `+ Add`.
10. **`+ Add` still opens the local `_openAdd` editor**, not `ctx.openAdd` / the new Add dialog of spec 2.6/§5.
11. **Group banners and room hint degrade to "switch to expert mode".** `Teach in all` performs no teach-in. `Connect gateway` does not open the wizard.
12. **Group meta `N of N devices`** always shows the same number twice (it uses `items.length` for both), so it is meaningless while a search or filter is active.
13. **Sort of room groups**: alphabetical (`localeCompare`), not "sorted like HA areas" (spec 4.3). `Without room` now appears only when the device has no gateway; roomless devices go into bus groups.
14. **Card icon per platform (PLATFORM_ICONS) removed** from the card head. The simulated tag lost its tooltip.
15. **Cover buttons**: the ▲■▼ glyphs and `Open`/`Stop`/`Close` titles are replaced by text `Up`/`Stop`/`Down` (no title). Functionally equivalent.
16. **Fields read by WIP that the backend `eltako/devices/list` does NOT deliver** (config/device_config.py:859-887 emits only gateway_id, gateway_name, gateway_set_up, simulated, config_entry_id, platform, source, editable, address, external_address, activity, sender_activity, ha_device_id, entity_ids, name, eep, gfvs_eep, area, sender, sender_taught_in, config). Missing: `bus_label`, `bus_name`, `floor`, `bus`, `channel`, `channel_number`, `device_type`, `model`, `hw_type`, `dali_group`, `device_class`, `average_rssi`, `rssi`, `signal_strength`, `weak_signal`, `relation_text`/`relations_text`, `room_sensor` (top level). No `.py` file in custom_components/eltako emits these as keys (checked with grep; `device_type` and `room_sensor` appear only in const/import/tools contexts). Consequences on real data: product sub-line falls back to the platform label, bus labels fall back to `Bus · <gateway>`, the DALI and weather kinds never trigger, Weak signal never triggers, and relation text never shows. These likely work only with `tests/fixtures/` data. This needs backend work or a different source (e.g. `config.*`, bus member data, telegram statistics).
17. `Travel time not measured – N s used` fires whenever `config.time_closes`/`time_opens` is set, including measured values. Spec says it should fire only when the value comes from defaults.
18. Climate set range is hard-clamped to 5–35 °C, ignoring entity `min_temp`/`max_temp` (spec: "range from entity").

#### D.4 Unchanged in WIP (still present)
Detection card, reset flow (`_resetAndDetect`, `_waitForGateways`), discovered cards + `+ add`, gateway cards + orphans + gateway details, add/rename editor, `onTelegram` flash and discovery, entity hub subscription, localStorage key `eltako-simple-setup-open`, badge, no refreshMs, `leave`.

#### D.5 Parity check of WIP against the matrix
| ID | WIP status |
|---|---|
| H1 | changed (room → bus fallback). `Without room` mostly gone. Alphabetical rather than HA area order |
| H2 | weakened (single pill; no toggle in attention, including never-reported) |
| H3 | kept but disabled in attention states; stale direction after live update (bug) |
| H4 | kept, with the label/data-service patch bug |
| H5 | kept |
| H6 | reachable via gear → details → Rename |
| H7 | reachable via gear → details → Remove |
| H8 | **lost (unreachable)** |
| H9 | kept (gear) |
| H10 | kept + house icon on the card |
| H11 | weakened (hidden once devices exist) |
| H12 | weakened (step 2 hidden with the guide; still in the report card `Search again` and the no-gateway state) |
| H13 | **lost in practice** (only visible with no devices or while a search runs) |
| H14 | kept |
| H15 | kept (moved below the groups) |
| H16 | kept |
| H17 | restructured into the More menu; tooltips lost; `Restore a backup…` is a duplicate trigger |
| H18 | kept (in the More menu); the spec's REMOVE-typing confirmation (5.9) is not implemented |


---

# Part 3 – overview, devices

## Inventory 3: `overview` and `devices` pages (v2.2.4 = HEAD)

What I read: `git show HEAD:custom_components/eltako/frontend/pages/overview.js` (1041 lines) and
`.../pages/devices_config.js` (1957 lines), plus the helpers they call and that draw controls:
`lib/bus_scan.js`, `lib/sender_gateway.js`, `lib/details.js`, `lib/activity.js`, `lib/api.js`,
`eltako-panel.js`.
I mapped everything against spec.md §3 (O1–O6, D1–D12), §6 and §7.

Notes on wording below. Strings in `code` are copied exactly from the source. `${…}` marks a value
filled in at runtime. "(uncertain)" marks anything I inferred instead of reading it.

---

### Shared shell facts (eltako-panel.js, HEAD)

- `pageModes(page) = page.modes || ["expert"]`. Neither page declares `modes`, so **both are
  expert-only**.
- Neither page defines `visible`, `badge` or `isEditing`.
- The shell's refresh timer skips a tick while `state.editor || state.gatewayEditor ||
  state.sendForm` is set. So an open device editor (devices page) or gateway wizard (overview)
  pauses the refresh, and so does the panel's "activity ended → reload" hook.
- State defaults the shell sets: `configFilter: ""`, `configSort: "address"`,
  `configSortDescending: false`, `onlySilent: false`, `pendingNewDevice: null`,
  `pendingNewGateway: null`. These live in memory only and are **not persisted**.
- Shared loaders and the commands behind them:
  - `ctx.loadIntegrationInfo()` → `eltako/integration_info`
  - `ctx.loadLogInfo()` → `eltako/telegram_log/info`
  - `ctx.loadStatistics()` → `eltako/telegram_log/statistics`
  - `ctx.refreshActivity()` → `eltako/activity`
- `data-busy-block` tokens are checked against `job.blocks` (lib/activity.js `blockingJob`). An
  empty value means "any".

---

## Page 1: `overview` (pages/overview.js)

| Property | Value |
|---|---|
| id | `overview` |
| title | `Overview` |
| subtitle | `Gateways, devices and status of this integration` |
| icon / glyph | `mdi:view-dashboard` / `⌂` |
| modes | not declared → `["expert"]` |
| visible / badge / isEditing | none |
| refreshMs | `5000` |
| styles | `FORM_STYLES + PNP_STYLES + BUS_SCAN_STYLES` |
| leave() / onTelegram() | none |

### WS commands used

| command | params | purpose |
|---|---|---|
| `eltako/gateways/form` (`WS.GATEWAY_FORM`) | – | Gateway wizard descriptor: `types[]`, `ports[]`, `next_free_id`, `default_base_id`, `hint`, `bus_gateways[]`, `gateways[]` with `source`. Loaded on `load` only while `state.gatewayForm` is empty. Fetched fresh whenever the wizard opens (add and edit), after save, remove and port scan. |
| `eltako/plug_and_play/status` (`WS.PNP_STATUS`) | – | PnP state: `enabled`, `interval`, `running`, `stage`, `step`, `last_run`, `last_report`, `bus_scans[]`. Called on every load (every 5 s), after the switch is turned off, and after cancel. |
| `eltako/plug_and_play/run` (`WS.PNP_RUN`) | `{}` / `{enable:true}` / `{enable:false}` / `{rescan_bus:true}` | Starts a detection, switches PnP on (which also starts a run) or off, or runs a detection that re-reads all buses. The answer carries `status`. |
| `eltako/plug_and_play/cancel` (`WS.PNP_CANCEL`) | – | Cancels the running detection. The answer carries `status`. |
| `eltako/gateways/add` (`WS.GATEWAY_ADD`) | `{gateway: values}` | Creates a gateway. The answer has `config_entry_created`, `flow_result`, `reason`. |
| `eltako/gateways/update` (`WS.GATEWAY_UPDATE`) | `{gateway_id, gateway: values}` | Saves an edited gateway created in the web UI. |
| `eltako/gateways/remove` (`WS.GATEWAY_REMOVE`) | `{gateway_id: Number}` | Removes a gateway and its HA entry. |
| `eltako/gateways/repair` (`WS.GATEWAY_REPAIR`) | `{gateway_id: Number}` | Creates the missing HA entry for a gateway that is configured but not set up. The answer has `repaired`, `reason`. |
| `eltako/gateways/scan` (`WS.GATEWAY_SCAN`) | – | Passive serial port / USB scan. The answer has `ports[]` and `gateways_without_port[]`. |
| `eltako/integration_info` (shared loader) | – | Gateways, entities, `gateways_not_set_up`, versions. |
| `eltako/telegram_log/info` (shared loader) | – | Recording on/off, counts, rate, `file_path`, `hint`, `started_at`. |
| `eltako/telegram_log/statistics` (shared loader) | – | `summary.device_count`, `summary.unknown_device_count`, `summary.count_by_gateway`. |
| `eltako/activity` (via `ctx.refreshActivity`) | – | After a PnP start or cancel, so the global banner appears right away. |
| `eltako/config/import`, `eltako/config/export` | see devices page | The toolbar delegates to `devicesConfigPage._importConfigFiles` and `devicesConfigPage._exportConfiguration`. |

### Sections in render order

1. **KPI cards** (`<div class="cards">`, 8 cards):
   - `Gateways`: warn when 0
   - `Devices`: `entities.device_count`
   - `Entities`: `entities.entity_count`
   - `Telegrams recorded`: `&ndash;` plus warn and sub-label `recording disabled` while recording is off
   - `Telegrams / min`
   - `Addresses seen`: `summary.device_count`
   - `Unknown addresses`: warn when > 0
   - `Recording since`: `formatDuration(started_at)`

   While recording is off, the last five show `&ndash;`.
2. **Recording-disabled notice**, shown only when `logInfo.enabled === false`:
   - h3 `EnOcean telegram recording is disabled`
   - the text of `logInfo.hint`
   - a `<pre>` YAML snippet: `eltako:\n  general_settings:\n    log_enocean_telegrams: True\n    telegram_log_filename: enocean_telegrams.jsonl   # optional`
3. **`<h2>Plug &amp; Play</h2>`**, the PnP card. Details below.
4. **`<h2>Gateways</h2>`**:
   - the gateway wizard (an inline `form-card`, **not a modal**), or the `gatewayMessage` notice
   - toolbar: `+ Add gateway` with the help text `Creates the gateway and its Home Assistant entry directly - no configuration.yaml needed.`
   - gateway tiles, or the empty text `No gateway is configured yet. Use <b>+ Add gateway</b>.`
   - the "configured but not set up" block
5. **`<h2>Serial ports / USB scan</h2>`**: the port scan.
6. **`<h2>Entities per platform</h2>`**: chips `platform count`, or `No entities of this integration are registered yet.`
7. **`<h2>Areas</h2>`**: chips. Shown only when `entities.areas` is not empty.
8. **`<h2>Home Assistant</h2>`**: definition table with these rows:
   - `Integration version`
   - `Home Assistant version`
   - `Telegram recording`: pill `on` / `off`
   - `Telegram log file`: the path, or `– not configured –`

Toolbar (shell toolbar slot): `Import…`, a hidden file input, `Export YAML`.

#### Plug & Play card (detail)

- **Header**:
  - title `Plug & Play` with the text `Finds a gateway which was plugged in, reads its bus and adds every device which can be identified without any doubt. Everything ambiguous is only listed.`
  - switch `#pnp-toggle` (`role="switch"`, `aria-checked`), label `on` / `off`, title `Same as the checkbox 'Plug & play enabled' in the settings`, disabled while a run is active
  - meta line:
    - while on: `checks ${interval text}` or `only when triggered here`
    - while off: `detection is switched off`
    - when a run happened: ` · last run ${duration} ago`
  - The interval text comes from minutes: `once a day` (1440), `every N days`, `hourly` (60), `every N hours`, `every N min`, `only when triggered here` (0 or invalid).
- **Flow, 3 stage tiles** with arrows. The arrow before the active stage gets class `flowing`.
  - Stage ids, labels and captions:
    - `ports` / `Gateway` / `serial ports and mDNS are searched`
    - `bus` / `Bus` / `positions and memories are read`
    - `devices` / `Devices` / `unambiguous devices are added`
  - Each tile shows `STEP n`.
  - State per tile: `active`, `attention`, `done` or `idle`. A stage behind the active one shows the report already; a stage ahead of it stays empty (`–`).
  - Gateway tile: value `+N` (gateways added) or the number of ports probed. Detail `<b>N gateway(s) created</b>` or `N port(s) [+ mDNS] searched`, plus `N to confirm`. It is in attention state when there are suggestions.
  - Bus tile: value = number of buses read. Detail `N bus(es) read, N position(s)` plus ` · N did not finish`, or `no bus had to be read`.
  - Devices tile: value `+N` or `0`. Detail `<b>N device(s) added</b>` or `nothing new`, plus `N need(s) a decision`.
- **Running bar** (only while running):
  - an indeterminate bar while there are no `bus_scans` yet
  - step text `${pnp.step || "Detection is running"}…`
  - hint `N buses are read at the same time - each one is locked meanwhile`, `the bus is locked meanwhile` or `this page updates itself`
  - one per-bus row per scan via `renderBusScans(scans, nameOf)`, where the name falls back to `Gateway ${id}`
- **Actions row**:
  - `Cancel detection`, only while running
  - `Detect now` / `Detect again` / `Detecting…`
  - `Detect + re-read all buses`
  - hint `Nothing is written into a device - sender ids of added actuators still have to be taught in.`
- **Result** (`last_report`). Before any run: `No detection has run yet.` After a run:
  - `New gateway` / `New gateways`: one line per gateway with tag `id N`, name, device_type, serial_path, and pill `set up` or `entry not created`.
  - Candidate notice: h3 `${n} candidate(s) need your confirmation`. Each line shows the serial path, or `address:port` for LAN, then hostname or port_name, then reason, then the button `+ add as ${hw_type}`.
  - `<details data-pnp-open="devices">`, open by default. Summary `${n} device(s) added – editable on the Devices page`. Table columns `Address | Name | Platform | EEP | Gateway | Identified by`. Footnote: `…can be removed again on the Devices page. The sender ids of added actuators still have to be taught in ("check & teach in HA senders").`
  - `<details data-pnp-open="skipped">`. Summary `${n} device(s) need a decision – not added automatically`. Lines show address, a device_class chip and the reason. Footnote `Take them over on the Devices page - the candidates and the detected EEPs are listed there for every address.`
  - `<details data-pnp-open="warnings">`. Summary `${n} warning(s)`.
  - Open/closed state is kept in `ctx.state.pnpOpen[key]` (memory only).

#### Gateway tile (one per running gateway)

- **Head**:
  - icon `mdi:router-wireless` and the name
  - tag `simulated`, with the title `No hardware: this gateway and its devices are simulated (see the simulation page)`
  - pill `connected`, `disconnected` or `unknown`
- **Rows**:
  - `Gateway id`
  - `Type / model`
  - `Protocol`
  - `Base id`
  - `Connection`
  - `Baud rate`: `–` when 0
  - `Auto reconnect`
  - `Message delay` (`${v} s`)
  - `Reconnect timeout` (`${v} s`)
  - `Bus gateway ID`
  - `Recorded telegrams`: from `summary.count_by_gateway[id]`
  - `Source`: `web ui` or `configuration.yaml` (looked up via `gatewayForm.gateways[].source`), plus the hint `simulated - no hardware`
- **Buttons**:
  - `open device`, only if `ha_device_id` is set
  - for web-UI gateways: `edit gateway` and `remove gateway`
  - for yaml gateways: the hint `edit in configuration.yaml` instead

#### "Configured but not set up" block (`info.gateways_not_set_up`)

- Warn notice: `<b>${n} gateway is / gateways are configured but not set up.</b> They have no Home Assistant entry, so they are not connected and no device of theirs works - but they still occupy their id and their serial port. Set them up again, or remove them if they are left overs.`
- One tile per gateway:
  - head: icon `mdi:alert-outline`, name or `Gateway ${id}`, pill `not set up`
  - rows `Gateway id`, `Type`, `Base id`, `Connection`
  - buttons `set up` (title `Creates the missing Home Assistant entry so the gateway is set up`) and `remove gateway`

#### Port scan

- **Before a scan**: the button `Scan USB ports` and the help text `Looks for serial ports and shows which stick is behind them, which port is already used and which device_type fits. Nothing is opened or written - safe to run while the gateways are connected.`
- **After a scan**:
  - button `Scan again` (`Scanning…` while it runs)
  - text `${n} port(s), ${free} free`
- **Warn notice** `${n} configured gateway(s) without a port`. One line per gateway: `<name> expects <path> - the device does not exist right now. Plug the stick in and restart the Home Assistant container (docker creates the device nodes at container start), or correct the path.`
- **Table columns** (exact): `Device | USB descriptor | Chip ID | Used by | Suggested device_type | Stable path (by-id)`.
  - Device: plus hint `interface X`.
  - Chip ID: chip_id, hint `base id …`, hint `last known`, or `not read`.
  - Used by: tag `gateway N` with name and ` (not connected)`, or tag `free`.
  - Per-port `hint` row (colspan 6).
- **Footnote** about chip id and base id, "last known", "run <b>detect gateways</b>", by-id following, and if00/if01.
- Empty: `No serial port found.`

### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Import…` (toolbar, `#overview-import-config`) | Opens the file picker (multiple files). Calls `devicesConfigPage._importConfigFiles`. | `eltako/config/import` (dry_run, then real) | – | yes, the preview confirm (see devices page) |
| `Export YAML` (toolbar) | Downloads the YAML via `devicesConfigPage._exportConfiguration` | `eltako/config/export` | – | no |
| PnP switch `on`/`off` (`#pnp-toggle`) | Off → on: `run {enable:true}` with the optimistic step `Plug & play switched on, detecting`. On → off: `run {enable:false}`, then `status`. | `plug_and_play/run`, `plug_and_play/status` | – (disabled while running) | no |
| `Detect now` / `Detect again` / `Detecting…` (`#pnp-run`) | `run {}` with the optimistic step `Detecting` and stage `ports`. On failure: alert with the backend message or `Could not start the detection.` | `plug_and_play/run` | `detection` | no |
| `Detect + re-read all buses` (`#pnp-rescan`) | `run {rescan_bus:true}`, step `Re-reading all buses` | `plug_and_play/run` | `bus` | yes: `Read the bus of every bus gateway again?\n\nThe bus is locked while it is read - this can take a few minutes per gateway and reception pauses meanwhile.` |
| `Cancel detection` (`#pnp-cancel`) | Cancels the run, takes the status from the answer or from `status`. On failure: alert `Could not cancel detection.` | `plug_and_play/cancel` (+ `status`) | – | yes: `Cancel the running detection and release all bus operations?` |
| `+ add as ${hw_type}` (PnP candidate) | Opens the gateway wizard prefilled with device_type, serial_path, address and port | `gateways/form` | – | no |
| `+ Add gateway` (`#add-gateway`) | Opens the wizard in add mode (fresh form) | `gateways/form` | – | no |
| `Create gateway` / `Save gateway` (`#gateway-save`) | Add or update. Messages: `Gateway created and set up. Its entities appear within a few seconds.` / `Gateway stored, but Home Assistant did not create the entry (${flow_result\|\|reason}).` / `Gateway saved. It reconnects with the new settings within a few seconds.` Error inline: the backend message or `Could not create/save the gateway.` | `gateways/add` or `gateways/update`, then `gateways/form` and `integration_info` | – | no |
| `Cancel` (`#gateway-cancel`) | Closes the wizard and drops the values | – | – | no |
| `edit gateway` | Opens the wizard in edit mode for a web-UI gateway | `gateways/form` | – | no |
| `remove gateway` (tile and not-set-up tile) | Removes the gateway. Message `Gateway ${id} removed.` | `gateways/remove`, then `gateways/form` and `integration_info` | – | yes: `Remove gateway ${id} and its Home Assistant entry?` |
| `set up` (not-set-up tile) | Repairs. Messages `Gateway ${id} was set up again.` or `Gateway ${id} could not be set up (${reason\|\|"unknown reason"}).` | `gateways/repair` | – | no |
| `open device` | `history.pushState('/config/devices/device/${id}')` plus a `location-changed` event on `window`. **Not composed, and does not check `canOpenInHa`/standalone**, unlike lib/details.js. | – | – | no |
| `Scan USB ports` / `Scan again` / `Scanning…` (`#scan-ports`) | Runs the passive scan, then refreshes `gatewayForm` and keeps the values already typed into an open wizard | `gateways/scan`, `gateways/form` | – | no |
| `<details>` toggles of the PnP result | Stored in `ctx.state.pnpOpen` | – | – | – |

### Popups / inline forms

**Gateway wizard** (`#gateway-editor`, inline `form-card` inside the Gateways section, not a modal)

- Heading: `Add gateway` or `Edit gateway ${name||id}`.
- Fields (via `renderFields`):
  - `Gateway type` (select of `types[].device_type`, required). Help: `${protocol}, ${baud} baud, bus gateway (RS485) | wireless transceiver`. Changing it re-renders and keeps the typed values.
  - LAN type: `Host name or IP address` (text, required), help `e.g. 192.168.1.50 or gateway.local`.
  - Other types: `Serial port` (select of all ports, plus the current one in edit mode). Help `Free ports: … Use the USB scan below for details.` or `All detected ports are already in use by a gateway.`
  - `Gateway id` (number 0–255, required). Add help `Unique number of this gateway inside the integration. It is part of the entity ids.` Edit help `The id is part of every entity id of this gateway and cannot be changed - remove the gateway and add it again to renumber it.` (The field is **not** disabled in edit mode.)
  - `Name` (text), help `Free text, e.g. 'FAM14 cellar'.`
  - `Base id` (address). Disabled when inherited in edit mode, with help `Inherited from bus gateway ${base_id_source_id}; change it on the FAM14.` Otherwise the help is `form.hint`.
  - Bus gateway or LAN only: `Belongs to bus gateway` (select of `bus_gateways`, excluding itself), help `For an FGW14 or TCP serial gateway, select the FAM14 which defines the shared RS485 bus.`
  - LAN only: `Port` (number 1–65535).
  - Edit only:
    - `Auto reconnect` (boolean), help `Reconnects automatically when the connection is lost.`
    - `Message delay (s)`, help `… Default 0.01 s.`
    - `Reconnect timeout (s)` (min 0), help `… Default 10 s.`
- Defaults in add mode:
  - device_type = preset, else the first type, else `fgw14usb`
  - id = `next_free_id`
  - base_id = `default_base_id || "00-00-00-00"`
  - serial_path = preset, else the first free port
- Footer: `The values are validated with the same schema as the yaml.` In edit mode it adds ` The gateway is reconnected after saving.`
- Errors show in `.form-error`.

No other modals. The overview uses native `confirm()` and `alert()`.

### Storage keys

- localStorage / sessionStorage: **none** on this page.
- In-memory state used:
  - `gatewayForm`, `plugAndPlay`, `gatewayEditor`, `gatewayError`, `gatewayMessage`
  - `portScan`, `portScanRunning`, `pnpOpen`, `pendingNewGateway`
  - `integrationInfo`, `logInfo`, `statistics`

### Settings keys read

- None read directly. Indirectly:
  - `plug_and_play` (`CONF_PLUG_AND_PLAY`) as `pnp.enabled`. The switch writes it through `plug_and_play/run {enable}`.
  - `plug_and_play_interval` as `pnp.interval`.
  - Recording on/off as `logInfo.enabled`. The notice names `log_enocean_telegrams` and `telegram_log_filename`.

### Prefill / deep-link / ctx

- **Consumes** `ctx.state.pendingNewGateway`, which the devices page sets with "+ add gateway" on a bus position. On `load`, when no wizard is open, it opens the wizard prefilled and clears the state.
- PnP candidate buttons prefill the wizard (`device_type`, `serial_path`, `address`, `port`).
- Calls `ctx.refreshActivity?.()` after a PnP start or cancel.
- No URL query / deep-link handling.

### File import formats

- `accept=".eodm,.xml,.yaml,.yml,.txt"`, `multiple`.
- Toolbar title: `Import gateways and devices from an EODM project, PCT14 export or Eltako YAML`.
- Processing is identical to the devices page (shared function).

---

## Page 2: `devices` (pages/devices_config.js)

| Property | Value |
|---|---|
| id | `devices` |
| title | `Devices` |
| subtitle | `All configured devices - from configuration.yaml and from this web ui` |
| icon / glyph | `mdi:format-list-bulleted` / `▤` |
| modes | not declared → `["expert"]` |
| visible / badge / isEditing | none |
| refreshMs | `15000` |
| leave() | clears `_scanTimer` |
| onTelegram(ctx, telegram) | flashes rows (`telegram-flash`, 1400 ms) whose `data-address`, `data-external` or `data-sender` equals `telegram.address` or `telegram.local_address` |
| Exported helpers used elsewhere | `_importConfigFiles(ctx, files)` and `_exportConfiguration(ctx)`, imported by **home.js and overview.js** |

### WS commands used

| command | params | purpose |
|---|---|---|
| `eltako/devices/form` (`WS.DEVICE_FORM`) | – | Backend descriptor: `platforms[]` with `fields`, `device_types[]` templates, `label`, `help`, plus `gateways[]`. Loaded once and cached in `state.deviceForm`. |
| `eltako/devices/list` (`WS.DEVICE_LIST`) | – | `devices[]`: address, external_address, name, platform, eep, sender{id,eep}, area, gateway_id/name, source, editable, simulated, activity / sender_activity, config, entity_ids, sender_taught_in. Loaded on every load. |
| `eltako/bus/members` (`WS.BUS_MEMBERS`) | – | `members[]` (positions, channels, taught_in, memory rows, pct14…), `scans_running`, `scan_progress`, `teach_in_progress`, `busy_with`, `programmed`. Loaded on every load and in the 1.5 s poll. |
| `eltako/integration_info`, `eltako/telegram_log/statistics` (shared loaders) | – | Gateways; `unknown_devices` (the unknown block). |
| `eltako/devices/add` | `{gateway_id, platform, device}` | Creates a device |
| `eltako/devices/update` | `{gateway_id, platform, device, address: originalAddress}` | Edits a device. Type edit calls it once per selected instance with a merged patch. |
| `eltako/devices/remove` | `{gateway_id, platform, address}` | Deletes a device. The answer may carry `devices`. |
| `eltako/devices/add_unknown` | `{device:{id, eep, platform}}` | "+ keep as unknown" |
| `eltako/devices/sender_gateway` (via lib/sender_gateway) | `{target_gateway_id, gateway_id?, address?}` | Row sender picker (bus write or radio teach-in) |
| `eltako/bus/read_memory` | `{gateway_id}` | "scan bus & read memory" |
| `eltako/bus/teach_in_senders` | `{gateway_id}` | "check & teach in configured senders" |
| `eltako/bus/program_gateway` | `{gateway_id, target_gateway_id}` | "program" (FAM14 only) |
| `eltako/bus/delete_memory_line` | `{gateway_id, bus_address, memory_line, sensor_id}` | × on a "Taught in" entry |
| `eltako/bus/cancel` (lib/bus_scan `bindBusCancel`) | `{gateway_id}` or `{}` | "cancel & release bus" / "cancel" |
| `eltako/config/import` | `{content, dry_run:true\|false}` | Import preview and execution |
| `eltako/config/export` | – | Export YAML, and the backup before remove-all |
| `eltako/config/remove_all` | – | Remove all devices & gateways from the web UI |
| `eltako/activity` (`ctx.refreshActivity`) | – | After a scan starts or a cancel |

(`eltako/devices/remove_all` exists in WS but is **not** used here.)

### Sections in render order

1. **Modals**, rendered first so they overlay the page:
   - device editor or type selection
   - memory side panel (an `aside.detail-drawer`)
   - device details or gateway details
2. **KPI cards** (7):
   - `Devices`: gateways + devices, sub-label `${g} gateway(s), ${n} sensor(s) / actuator(s)`
   - `Gateways`: warn when 0
   - `Reported today`: tone `good` when > 0
   - `Never reported`: warn, sub-label `possibly wrong address or EEP`
   - `Not configured yet`: count of `statistics.unknown_devices`, warn, sub-label `see 'Unknown devices' below`
   - `From configuration.yaml`
   - `Created in the web ui`
3. **Never-reported notice**, shown when there are any:
   - h3 `${n} configured device has / devices have never reported`
   - an explanatory paragraph: battery devices, actuators that only answer on a status change, wrong address/gateway, and counters being persisted
4. **Hierarchy** (`_renderHierarchy`):
   - **a) One section per bus gateway** (`fam14`, `fgw14usb`, `ftd14`). Heading `h3.bus-heading`:
     - the name, tag `simulated`, hint `RS485 bus, N position(s) detected`
     - `details` (gateway popup)
     - when idle: `scan bus & read memory` and `check & teach in configured senders`. While a scan runs these are replaced by a disabled button `${busy_with[gw] || "scanning bus"}…` with the title `While this runs no other telegram may go over the bus - the buttons come back afterwards.`
     - always shown: `cancel & release bus`
     - FAM14 with radio targets only: the inline control `program senders of [select]` + `program`
   - Under the heading:
     - `renderBusScans` progress row for this bus
     - teach-in / programming write-progress row (`${reason||"writing"}`, `actuator i/n · address · N written · N refused`, percent, a `cancel` button)
     - the "senders in the actuators:" summary (`_renderProgrammed`)
     - the table, or the empty text `No bus positions detected yet - they appear within a minute of polling.`
   - Table rows per bus:
     - Position header row: `Pos. ${range}`, device_class or `not identified yet`, `— description`, tag `bus gateway`, `teach-in: PCT14 group X, function Y`, a `details` button (when a configured device sits at that position), and either the button `memory: N sender(s)` or the hint `memory: x/y rows read`.
     - Per channel position, one of these:
       - Gateway module (FAM14 / FGW14_USB / FTD14): hint `bus gateway module - part of this bus, added as gateway (not as device)` plus `+ add gateway` (only when it is not the FAM).
       - Configured device row(s). A badge `✓ taught in` / `✗ not taught in` appears when the memory was read and the device has a sender. An orphan adopted from a not-set-up gateway gets the badge `gateway X - not set up`.
       - Otherwise: `channel not configured` plus `+ add device`, prefilled with the suggested EEP and platform.
     - Group `configured but not seen on the bus yet`, followed by those devices.
     - Group `wired bus inputs (e.g. FTS14EM) - external address = base id of the FAM14 + local id`, followed by the inputs and adopted foreign inputs.
     - Group `taught-in senders found in the device memories - not configured yet`, followed by detected-sensor rows (`+ add device`).
   - **b) Orphan sections** for bus devices of gateways that are configured but not set up and could not be adopted. Heading `${name}` with the hint `configured but not set up in Home Assistant - add the gateway to make these devices work`.
   - **c) Radio section.** Heading `Radio` with the hint `N gateway(s), N sensor(s) / actuator(s)[, N detected in memories]`. Rows:
     - Per wireless gateway: name, `simulated`, `wireless gateway, ${type}, base id ${base_id}`, pill `connected` / `disconnected`, `details`.
     - Group `wireless devices (received by any gateway)` with every configured device whose address is not `00-00-…`.
     - Group `taught-in senders found in the device memories - the EEP is derived from their key function`, with detected rows.
     - Empty: `No radio devices configured.`
5. **Unknown devices block** (`_renderUnknownSection`):
   - Heading `Unknown devices` with the hint `addresses which send telegrams but are not configured yet[, N found]`, plus `copy all as yaml`.
   - Recording off: the heading hint becomes `telegram recording is disabled - enable it to detect devices which are not configured yet`.
   - Empty texts: `Every recorded telegram belongs to a configured device.` or `No telegrams recorded yet - press a button on a device to make it appear here.`
   - Table, then a footnote explaining the candidate confidences and the catalog.
6. **Footnote**: `Devices of configuration.yaml cannot be edited here - they are version controlled and always win over devices of the web ui. Changes made here take effect immediately, the gateway is reloaded automatically.`

### Table columns

**Hierarchy tables** (`TABLE_HEAD`, static, **not sortable** in v2.2.4):
`Address | Name | Platform | EEP | Sender | Taught in | Area | Gateway | Telegrams (num) | Last reported | Source | (actions)`. That is 12 columns.

Cell content:

- **Address**: `└` for channel rows, plus the hint `extern ${external_address}` when it differs.
- **Name**: plus tag `simulated`, title `No hardware: this device is simulated (see the simulation page)`.
- **Sender**: sender id, the taught-in badge, hint sender EEP, then the **sender picker** `switched by` (see below).
- **Taught in**: one line per memory entry:
  - sensor address, then owner = gateway name, `Home Assistant (this bus)` for `00-00-B0…`, or a hint with the key function name / `other` (shown dashed as "foreign")
  - title `Sender of X` or `Not a sender of a configured gateway - e.g. a switch taught in with the PCT14`, plus `, memory line N`
  - an `×` delete button, only when the memory line is known
  - when nothing applies: `not read` or `empty`
- **Telegrams**: the count, hint `N / day`, hint `via sender`, or tag `never`.
- **Last reported**: `just now`, `N min ago`, `N h ago`, `N d ago` or a date/time. Class `stale` after more than 7 days. Hint `not in this session`. Title = the full date/time. Shows `-` when there is no data.
- **Source**: tag `web ui` or `yaml`.
- **Actions**:
  - `details` (title `Everything about this device in one place`)
  - when editable: `edit`, `edit type` (title `Edit all instances of this device type`) and `delete`
  - otherwise the hint `edit in yaml`

Detected-sensor rows (from memories): suggested name, hint `taught in at ${locations}` (`device_class` or `pos N`, plus ` chN`), suggested platform, suggested EEP, key function (colspan 5), tag `memory`, and `+ add device`.

**Unknown block** (`UNKNOWN_TABLE_HEAD`):
`Address | Telegrams seen | Possible EEPs (colspan 2) | Possible devices (colspan 3) | Gateway | Count (num) | Last seen | Source | (actions)`.

- Address: plus hint `bus ${local_address}`.
- Telegrams seen: msg types, plus hint `data ${last_data}`.
- Possible EEPs: one line per candidate with EEP, a confidence tag (`confirmed` / `likely` / other) and the reason. Empty: `no candidate - waiting for a telegram with data`.
- Possible devices: a grid with `EEP: model chips`, at most 6 per EEP (`MAX_MODELS_PER_EEP`), then `+N more` with the full list in the title. Empty: `no device of the catalog uses these profiles` or `-`. The chips are **plain spans, not clickable**.
- Source: tag `telegram`.
- Actions: `+ keep as unknown` and `copy yaml`.

**Sorting.** `_sortableHeader` and `_renderTable` (columns Address, Name, Platform, EEP, Sender, Area, Gateway, Telegrams, Last reported, Source, with arrows ` ▲`/` ▼`) and the `th[data-sort]` click handler are all present. But `_renderTable` is **never called** in HEAD, so no `th[data-sort]` is ever rendered and users **cannot sort**. This is dead code.

`_sorted` still orders the device list by `state.configSort` (default `address` asc; the tie-break is by address). Clicking a header would have set the default to descending for `count` and `last_seen` ("newest first"). The sort order only shows in the flat groups (radio devices, orphans, wired inputs). Bus positions follow the position order. **D2's "sort" and §7's "sortable (`${label}${arrow}`)" describe code that users cannot reach in v2.2.4.**

**Filter.** Toolbar `#filter` (type search), placeholder `Filter address, name, EEP, platform…`, case-insensitive substring match:

- configured devices match on address, external_address, name, eep, platform, area, gateway_name and source
- the unknown block matches on address, msg types and suggestion EEPs
- detected-sensor rows and position headers are **not** filtered

**Checkbox.** `only never reported` (`#only-silent`) hides devices that have any activity (`activityOf(device)` is truthy). It does not affect the unknown block.

### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Import…` (`#import-config`, title `Import gateways and devices from an EnOcean Device Manager project (.eodm), a PCT14 export (.xml) or an eltako yaml`) | Opens the file picker (multiple), then `_importConfigFiles` | `config/import` dry_run, then real | – | yes, the preview |
| `Export YAML` | Downloads `exported.filename \|\| "eltako-backup.yaml"` as `application/yaml;charset=utf-8`. Failure: alert `Export failed:\n…` | `config/export` | – | no |
| `Remove all devices & gateways` (danger, title `Remove all devices and gateways created in this web UI`) | Confirm 1, then confirm 2 (backup?) → export and download, then remove_all → alert `Removed ${n} device(s) and ${m} gateway(s).\n\nconfiguration.yaml was left unchanged.` Failures: alerts `Backup failed:\n…` (aborts) and `Removal failed:\n…` | `config/export` (optional), `config/remove_all` | – | yes, 2× (see below) |
| `+ Add device` (`#add-device`) | Opens the editor: mode add, platform `binary_sensor`, gateway = first gateway of the descriptor | – | – | no |
| filter input / `only never reported` | See above | – | – | – |
| `details` (bus heading and wireless gateway row) | Gateway details popup | – | – | no |
| `details` (row and position header) | Device details popup | – | – | no |
| `scan bus & read memory` (`data-bus-scan`) | Label becomes `scanning bus…`, sets `scans_running[gw]` optimistically, refreshes activity. Failure: alert `Could not start the scan.` | `bus/read_memory` | `bus` | no |
| `check & teach in configured senders` (`data-teach-in`) | Label becomes `teaching in…`, then an alert with the result lines `${address}  ${sender_id}  ->  ${result} (${message})` or `No bus device with a configured sender found.`, then reload. Failure: `Teach-in failed.` | `bus/teach_in_senders` | `bus` | yes: `Verify all configured sender ids of this bus and write the missing ones into the actuators (including climate thermostat and cooling senders)?\n\nThe bus is locked for a few seconds while writing.` |
| `cancel & release bus` (heading) / `cancel` (write-progress row) | Label becomes `releasing…`. Alerts `Nothing was running on the bus - it was already free.` or `The bus could not be released.` Then refreshActivity and reload. | `bus/cancel {gateway_id}` | – (title `BUS_CANCEL_TITLE`) | no |
| `program` with select `program senders of` (FAM14 only; options = non-bus gateways via `gatewayOption`; title explains base id + last byte) | Label becomes `programming…`, then an alert `Senders of ${name} (base id ${id}):\n\n…` or `No configured bus actuator found on this bus.` Failure: `The senders could not be programmed.` | `bus/program_gateway` | `bus` | yes: `Write the sender addresses of "${name}" into every actuator of this bus?\n\nEach actuator gets the base id of that gateway plus the last byte of its own address, so the installation can be operated with that gateway afterwards. The existing entries stay - nothing is removed.\n\nThe bus is locked while writing.` |
| `+ add gateway` (bus position that is a gateway module) | Sets `pendingNewGateway = {device_type: "ftd14"\|"fgw14usb"}` and calls `ctx.navigate("overview")`, where the wizard opens prefilled | – | – | no |
| `memory: N sender(s)` (position header) | Toggles the memory side panel for `{gatewayId, busAddress}` | – | – | no |
| `✕ close` (memory panel) | Closes the panel | – | – | no |
| `+ add` (memory panel line, not configured, not HA sender, has suggested platform) | Opens the editor prefilled `{id: sensor_id, eep}`, platform (fallback `light`), gateway | – | – | no |
| `+ add device` (channel not configured, or detected sensor row) | Same prefill as `+ add` | – | – | no |
| `×` on a Taught-in entry (`data-delete-memory`, title `Remove this sender from the memory of the actuator`) | Deletes the memory line (stopPropagation), then reloads. Failure: `The entry could not be removed.` | `bus/delete_memory_line` | – | yes: `Remove the sender ${sensorId} from the memory of this actuator?\n\nWhatever switches with that address stops switching this device. The line is only cleared if it really still holds this sender.\n\nThe bus is locked for a moment.` |
| Sender picker select `switched by` (bus device) | On change: assigns the gateway (bus write), alerts `describeAssignResult`, reloads. Before choosing: `Pick the gateway which should switch this device first.` On cancel the select reverts. | `devices/sender_gateway` | – | yes: `Let "${name}" switch this device?\n\nIts address is written into the actuator and Home Assistant sends with it afterwards. Nothing is removed - …the bus is locked for a moment.` |
| `teach in` (sender picker, radio device) | Sends a teach-in through the chosen gateway | `devices/sender_gateway` | – | yes: `Teach this device in on "${name}"?\n\nPut the device into teach-in mode now - …` |
| `edit` (row) / `Edit` (details popup) | Opens the editor in edit mode with `device.config` and `originalAddress`. Closes details. | – | – | no |
| `edit type` | Opens the type-selection modal with every editable instance of the same type preselected | – | – | no |
| `delete` (row) / `Delete` (details popup) | Removes the device, closes details | `devices/remove` | – | yes: `Remove ${platform} ${address} from the configuration?` |
| `copy all as yaml` (`#copy-unknown-yaml`, title `configuration.yaml snippet for all of them`) | Clipboard; label `copied` for 1.5 s | – | – | no |
| `copy yaml` (unknown row) | Clipboard of that device's snippet; `copied` for 1.5 s | – | – | no |
| `+ keep as unknown` (unknown row) | Stores the address under `unknown`. Failure: `The unknown device could not be saved.` | `devices/add_unknown` | – | yes: `Keep ${address} as an unknown device in the configuration?\n\nIt will be remembered under 'unknown' and will not create a Home Assistant entity.` |
| Row click (not on button, a, input or select) | Toggles the teach-in relation highlight: classes `relation-origin` and `relation-target` (green). A second click clears it. | – | – | – |
| `Open in Home Assistant` (inside the details popups, only when `canOpenInHa`: an `ha_device_id` exists and the runtime is not standalone) | `openInHomeAssistant` (composed `location-changed`) | – | – | no |

The remove-all confirms are, in order:

1. `Remove all devices and gateways created in this web UI?\n\nEntries declared in configuration.yaml will not be changed.`
2. `Save a YAML backup of the current effective configuration first?`

### Popups / modals

1. **Device editor** (`renderModal`, id `device-editor`, wide).
   - Title `Add device`, `Edit ${id}` or `Edit device type` (multi mode). Subtitle = the platform label.
   - Fixed fields:
     - `Gateway *` (`#editor-gateway`). Disabled outside add mode. Help `Base id ${base_id}`.
     - `Type *` (`#editor-platform`, the platform labels). Disabled outside add mode. Help = `platform.help`. Switching it keeps the common values and resets the template.
     - `Device` (`#editor-device-type`), only when the platform has `device_types` and the mode is not multi. Placeholder option `— select a device (optional) —`. Help `Selecting a device prefills its EEP and sender EEP - all values stay editable.`, or the template hint `teach-in: PCT14 group X, function Y - occupies N addresses`.
   - Template prefill: `eep`, `sender.eep`, and `name = hw_type` when the name is empty.
   - Dynamic fields: `platform.fields` rendered by `renderFields` from the backend descriptor.
   - Buttons: `Create device` / `Save`, `Cancel`, and the `×` (`editor-close`). Backdrop click closes. **All three ways out drop the typed values.**
   - Footer: `The values are validated by the integration - exactly like in the yaml.`
   - Error: the backend message or `Could not save the device.`
   - No descriptor: modal `Add device` with `The backend did not deliver any form definition.` and a `Close` button.
2. **Type selection** (`device-type-selection`, wide).
   - Title `Edit device type`, subtitle `${n} instance(s) found`.
   - Intro: `Select the instances which should receive the changes. Instances which are not selected remain unchanged.`
   - One checkbox row per instance: name or `(unnamed device)`, `Name:`, `Gateway:`, `Address:`, and `Source: configuration.yaml` (disabled when not editable). Empty: `No editable instances of this type found.`
   - Buttons `Continue to edit` (disabled when 0 are editable; alert `Select at least one device instance.`), `Cancel` and `×`.
   - It then switches to the editor in multi mode:
     - mixed values shown as `MIXED_VALUE`, with dashed styling `.field-mixed`
     - the `id` field disabled, help `The address identifies each instance and is not changed in a type edit.`
     - dirty tracking
     - alert `No fields were changed.`
     - sequential updates with merged patches, stopping at the first failure (`Could not update ${address}.`)
   - The type key is `config.device_type`, else the bus member's device_class, else the catalog hw_type matched in the name, else `platform|eep|sender_eep`.
3. **Device details** (lib/details.js `renderDetails`).
   - Rows:
     - `Address`
     - `Address on the radio`
     - `Room`: or `not assigned`
     - `Profile (EEP)`
     - `Gateway`
     - `Sender address`
     - `Sender profile`
     - `Taught into the device`: `yes` / `no - it will not react yet`
     - `Last reported`: the text, or `never reported yet`
     - `Comes from`
     - `Simulated`
     - `Entities`: `none in Home Assistant yet` when there are none
   - Section `Entities in Home Assistant` with state chips from `hass.states`.
   - Note for yaml devices: `This device is declared in <code>configuration.yaml</code> and can only be changed there.`
   - Buttons: `Open in Home Assistant` (only when `canOpenInHa`; uncertain whether the device popup passes `haDeviceId`, since it comes from `deviceDetails`), `Edit` and `Delete` (when editable), `Close` and `×`. Backdrop closes.
4. **Gateway details**.
   - Rows: `Status`, `Number`, `Model`, `Connection`, `Base id`, `Protocol`, `Baud rate`, `Reconnects by itself`, `Devices on it`, `Simulated`.
   - Warn note when not connected: `No connection. Check the plug, the port and the power supply - …`
   - Buttons `Open in Home Assistant` (when `canOpenInHa`) and `Close`.
5. **Memory side panel** (`aside.detail-drawer`, not a modal).
   - `✕ close`.
   - h3 `Pos. ${bus_address} ${device_class}`.
   - Hint: description, `memory x/y rows`, `N taught-in sender(s)`, and `teach-in via PCT14: group X, function Y`.
   - One line per sender, sorted by channel then line: sensor_id, tag `ch N`, tag `HA sender`, then tag `✓ configured` or the button `+ add`. Sub-line: `key_function_name · group G · line L → target_address · EEP X`.
   - Empty: `No senders taught in.`
   - **There is no delete button in the side panel.** Deleting a memory line is the `×` in the "Taught in" column.

Import and remove-all use native `confirm()` / `alert()` dialogs, not modals.

### Import behaviour (`_importConfigFile(s)`)

- **Accepted formats**: `accept=".eodm,.xml,.yaml,.yml,.txt"`, `multiple`. The backend detects the format and reports it as `preview.format`.
- **Single file**:
  1. Dry run. On failure: `Cannot read '${file.name}':\n…`.
  2. Confirm `Import from '${name}' (${format}):\n\n- ${gw name||type} (${type}, base id ${id}): N devices` per gateway. An already configured gateway shows ` - ALREADY CONFIGURED, will be skipped` instead of the device count. `\n\nNotes:\n- …` follows when there are warnings, then `\n\nProceed?`.
  3. Real import. Alert `Imported ${g} gateway(s), ${d} device(s) and ${u} unknown device(s).` plus the notes. Failure: `Import failed:\n…`.
- **Multiple files**: a dry run for every file first; the first unreadable file aborts. One confirm `Import ${n} configuration files?` lists each file with its gateways and prefixes every note with the file name. Then the real imports run in sequence, stopping at the first failure (`Import failed for '${name}':\n…`). One totals alert at the end.
- The input value is reset afterwards, so the same file can be imported again.

### Storage keys

- localStorage / sessionStorage: **none** on this page.
- In-memory state used:
  - `deviceForm`, `configuredDevices`, `busMembers`
  - `editor`, `memoryPanel`, `deviceDetails`, `gatewayDetails`
  - `configFilter`, `onlySilent`, `configSort`, `configSortDescending`
  - `pendingNewDevice`, `pendingNewGateway`
  - `integrationInfo`, `statistics`, `logInfo`

### Settings keys read

None directly. The recording state comes from `ctx.state.logInfo.enabled` (the unknown block).

### Prefill / deep-link / ctx

- **Consumes `ctx.state.pendingNewDevice`** `{address, eep, platform, name}`, which statistics.js and telegrams.js set. On load, when no editor is open, it opens the add editor with:
  - platform = pending.platform, else `binary_sensor`
  - gateway = pending.gatewayId, else the first gateway
  - deviceType `${name}|${eep}` (preselects a template when that pair exists)
  - values `{id, eep, name}`
- **Produces `ctx.state.pendingNewGateway`** and navigates to `overview` ("+ add gateway").
- In-page prefill: `data-add-bus` = `address|eep|platform|gatewayId` (channel, memory panel, detected sensor).
- Calls `ctx.refreshActivity?.()` after a scan start or cancel.
- **No URL deep link.** `#/devices?address=…` is new in §7.
- **Fast poll (`_pollBusScans`, 1.5 s)**: meant to patch the progress rows while scans or teach-ins run. It bails out unless `ctx.root.getElementById("device-view")` exists, and **no element with id `device-view` exists anywhere in the HEAD frontend**. So after the first tick the poll does nothing. Per-bus progress then moves only with the 15 s page refresh, the panel's activity banner (2 s) and the reload when the activity ends. This looks like a v2.2.4 defect; it was observed from the code, not tested at runtime.

---

### Parity mapping

#### overview

| Function | Matrix IDs |
|---|---|
| Home Assistant table (versions, recording, log file), Areas chips, Entities per platform chips | O1 |
| Gateway tiles; wizard add/edit; remove; repair (`set up`) | O2 (repair also O5) |
| PnP switch, 3-stage flow, running bar with per-bus rows, Detect now/again, Detect + re-read all buses, Cancel detection, report blocks with remembered fold state, candidates `+ add as …` | O3 |
| Serial ports / USB scan table (Device, USB descriptor, Chip ID, Used by, Suggested device_type, Stable path (by-id)) | O4 |
| "configured but not set up" tiles (set up / remove gateway); "configured gateway(s) without a port" notice in the scan | O5 |
| Toolbar Import… / Export YAML | O6 |
| Consuming `pendingNewGateway` (wizard prefilled from the devices page) | D9 (target side) |

#### devices

| Function | Matrix IDs |
|---|---|
| Per-bus sections (positions, channel rows, gateway modules, orphans, wired inputs, memory-detected senders) and the Radio section | D1 |
| 12 columns incl. Taught in, Sender, Last reported, Telegrams; filter; `only never reported`; (sort: dead code, see above) | D2 |
| Sender picker `switched by` + radio `teach in` | D3 |
| `scan bus & read memory`, per-bus progress row, `cancel & release bus`, busy label | D4 |
| `check & teach in configured senders` (+ write-progress row with `cancel`) | D5 |
| `program senders of [select]` / `program` (FAM14 only) | D6 |
| `memory: N senders` side panel; `×` delete memory line (in the **Taught in column**, not the panel) | D7 |
| Row click → relation highlight | D8 |
| `+ add gateway` on a gateway module position → overview wizard | D9 |
| Unknown block: candidates, `+ keep as unknown`, `copy yaml`, `copy all as yaml` | D10 (`+ add` in the unknown block does **not** exist in v2.2.4; see the discrepancies) |
| Add/edit editor from `eltako/devices/form`, device template, `edit type` multi-edit | D11 |
| Import…, Export YAML, Remove all devices & gateways (2 confirms + optional backup) | D12 |

#### Discrepancies between the matrix/spec and v2.2.4 (flag to spec owner)

1. **D2 / §7 "sortable (`${label}${arrow}`); newest-first default for activity columns"**: users cannot reach this in v2.2.4. `_renderTable` and the sortable headers are never rendered, and the hierarchy uses the static `TABLE_HEAD`. Either drop "sort" from parity or treat it as new work.
2. **D7 "Memory side panel, delete memory line"**: the delete (`×`) lives in the "Taught in" column of the device row. The side panel only lists senders and offers `+ add`.
3. **D10 "+ add" in the unknown block**: the unknown rows only have `+ keep as unknown` and `copy yaml`. The candidate chips are not clickable. `+ add` / `+ add device` exist in the memory panel, on unconfigured channels and on memory-detected senders. Adding an unknown address to a real device in v2.2.4 happens via statistics/telegrams (`pendingNewDevice`).
4. **§7 column list** says "Last seen / Last reported" and "Possible EEPs / devices for unknown". In v2.2.4 the configured tables say `Last reported`, and the unknown table says `Last seen`, `Possible EEPs`, `Possible devices`, `Telegrams seen` and `Count`. §7 also omits `Telegrams seen` and `Count`.
5. **§6 Gateways "telegram rate"**: v2.2.4 shows `Recorded telegrams` (an absolute count per gateway), not a rate. §6 also says "button Buses & radio", which is new.
6. **§6 "every finding row disappears … next 5 s refresh"**: consistent with `refreshMs: 5000`. The devices page refreshes every 15 s.
7. The overview `open device` uses `window.dispatchEvent` (not composed) and ignores standalone mode. lib/details.js `openInHomeAssistant` is composed and gated by `canOpenInHa`. A redesign should unify on the latter.
8. The `device-view` fast poll is broken (see above). Decide whether parity means "as is" or "as intended".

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

### Uncommitted changes (`git diff HEAD`)

- `pages/overview.js`: **no uncommitted changes.**
- `pages/devices_config.js`: one line in the device-template change handler (around line 1731):
  ```js
  if (template.gfvs_eep) editor.values.gfvs_eep = template.gfvs_eep;
  ```
  Selecting a device template now also prefills `gfvs_eep` (FJ62 GFVS profile, related to commits db1c53d/3669e03). Add it to the template prefill list (NOT-IN-MATRIX item 23).
- Out of scope but relevant: `pages/home.js` (+585/-78) and `eltako-panel.js` (+71/-19) have uncommitted changes. home.js imports `devicesConfigPage._importConfigFiles` and `_exportConfiguration` in HEAD. I did not check whether the working copy still does.


---

# Part 4 – Diagnose: telegrams, radio, reception, statistics

## Inventory 4 – Diagnose pages (telegrams, radio, reception, statistics) @ HEAD (= v2.2.4)

Source: `git show HEAD:custom_components/eltako/frontend/pages/{telegrams,radio,reception,statistics}.js`
plus the shell (`eltako-panel.js`), `lib/api.js`, `lib/details.js` as far as these pages use them.
Backend limits quoted from `observation/enocean_logger.py`, `observation/reception.py`,
`observation/radio_comparison.py`, `config/general_settings.py` (HEAD).

### 0 Uncommitted changes

- `git diff HEAD` for the four page files: **none** (byte-identical to HEAD).
- Relevant uncommitted change elsewhere: `eltako-panel.js` adds nav groups; group
  `{ id: "diagnose", label: "Diagnose", pages: ["telegrams", "radio", "reception", "statistics", "logs"] }`.
  This reorders the nav (committed PAGES order is telegrams, radio, **statistics, reception**).
  `lib/styles.js` (+57 lines) changes are not related to these pages as far as grep shows (not verified in detail).

### 1 Shell facts these pages depend on (HEAD)

| Item | Value |
|---|---|
| Live subscription | `eltako/telegram_log/subscribe` via `hass.connection.subscribeMessage` (api.js `subscribeTelegrams`) — started once in `_start()`, skipped if `logInfo.enabled === false` |
| Shell buffer | `MAX_LIVE_TELEGRAMS = 500`; newest first (`unshift`, truncate to 500) |
| Initial fill | `loadRecentTelegrams()` → `eltako/telegram_log/recent {limit: 500}` → reversed (newest first). Backend default limit 200, max 100000 |
| Pause | `state.paused` — **when paused the shell drops incoming telegrams entirely** (`_onTelegram` returns before `unshift`); nothing is backfilled on resume. Also no page gets `onTelegram` (radio page stops updating too). `logInfo.total_count` is incremented client-side per telegram when not paused |
| Nav order (HEAD) | home, overview, control*, devices, configurations*, **telegrams, radio, statistics, reception**, logs, tests, simulation, settings, help, about |
| `modes` | none of the four set `modes` → default `["expert"]` (expert only) |
| `visible` / `badge` | none of the four define them |
| `needsRecording: true` | all four → toolbar hidden when `logInfo.enabled === false`; each `render` returns `ctx.renderRecordingDisabled()` (notice “EnOcean telegram recording is disabled” + yaml snippet `log_enocean_telegrams: True`, `telegram_log_filename: enocean_telegrams.jsonl` + docs link) |
| Toolbar | built once per page entry (`_renderedToolbarFor`), never rebuilt on re-render (keeps filter focus) |
| Refresh guard | periodic refresh skipped while `state.editor || state.gatewayEditor || state.sendForm` or `page.isEditing(ctx)` |
| Popups | `aside.modal-overlay` / `aside.detail-drawer` moved into `#drawer-outlet`; `bindModal` closes on ×, Close, backdrop click — **no Esc** |
| Errors | `api.lastError` rendered as notice “Websocket request failed” at top of content |
| Scroll | main + `.table-wrapper, .dt-log, .detail-drawer, pre` scroll positions are captured/restored across re-renders |
| `data-busy-block` | **not used by any of the four pages** |

---

### 2 Page `telegrams`

| Property | Value |
|---|---|
| id | `telegrams` |
| title / nav label | `Live telegrams` |
| subtitle | `All EnOcean telegrams received and sent by the configured gateways` |
| icon / glyph | `mdi:swap-vertical` / `⇅` |
| modes | (default) expert |
| visible / badge | – |
| refreshMs | none (driven by live stream `onTelegram`) |
| isEditing | not defined; instead `onTelegram` does nothing while `state.paused || state.sendForm || state.unknownDetails` (shell refresh guard also checks `state.sendForm`) |
| styles | `DETAILS_STYLES` |
| load | `loadLogInfo()`, `loadRecentTelegrams()`, `loadIntegrationInfo()` |

#### WS commands

| command | params | purpose |
|---|---|---|
| `eltako/telegram_log/info` | – | status pills, recording-enabled, grafana_url (via `ctx.loadLogInfo`) |
| `eltako/telegram_log/recent` | `{limit: 500}` | initial buffer, reload after send/import |
| `eltako/integration_info` | – | gateway list for the gateway filter |
| `eltako/telegram_log/subscribe` | – | live stream (shell) |
| `eltako/grafana/sync` | – | “Sync dashboards” |
| `eltako/telegram_log/import` | `{content: <file text>}` | “Import telegrams” replay |
| `eltako/telegram_log/statistics` | – | after import/clear; identify popup data (`unknown_devices`) |
| `eltako/telegram_log/clear` | – | “Clear” |
| `eltako/send_telegram_form` | – | send-form descriptor (`gateways`, `eeps`, `teach_in`), fetched once and cached in `state.sendFormDescriptor` |
| `eltako/send_telegram` | `{gateway_id:Number, mode, raw}` (raw) / `{gateway_id, mode, sender_id, eep}` (teach-in modes) / `{gateway_id, mode, sender_id, eep, fields}` (eep) | Send |
| `eltako/telegram_log/suggestions` | `{address, data, status, msg_type, teach_in_profile}` (backend default `limit` 6) | candidates for identify popup |

#### Status pills (`renderStatus`, in order)
1. `live` (class on) / `paused` (warn)
2. `<n> total`
3. `<n> / min`
4. `<n> written` (title = file path + ` - rotates after N day(s)`) **or** `memory only` (warn, title `Set 'telegram_log_filename' to persist telegrams`)
5. only if `timeseries_enabled`: `timeseries error` (warn, title = last_error) **or** `<n> exported` (title `<url> - bucket <bucket>`)
6. only if `timeseries_enabled && grafana_url`: link pill `Grafana ↗` → `${grafana_url}/dashboards?tag=eltako`, target _blank, title `Analyse the recorded history in Grafana (<url>)`

#### Toolbar (render order)
1. search `#filter`, placeholder `Filter address, device, EEP, entity, data, value…`
2. select `#gateway`: `all gateways` + one option per gateway (from `integrationInfo.gateways`, fallback: gateways seen in buffer)
3. select `#direction`: `all directions` / `incoming` / `outgoing`
4. checkbox `#only-unknown` label `only unknown`
5. button `#pause`: `Pause` / `Resume` (primary when paused)
6. spacer
7. `#send-telegram`: `Send telegram` (primary) / `Close send form`
8. `#sync-grafana`: `Sync dashboards` (title `Push the dashboards shipped with the integration into the configured Grafana`)
9. `#export`: `Export CSV`
10. `#export-jsonl`: `Export JSONL`
11. `#import-telegrams`: `Import telegrams` (+ hidden file input, accept `.csv,.json,.jsonl,.txt`)
12. `#clear`: `Clear` (danger)

#### Content sections (render order)
1. Send form card (if open)
2. Identify popup (if `state.unknownDetails`)
3. Table, or empty state: `No telegram matches the current filter.` / `Waiting for telegrams… As soon as a device sends something it shows up here.`
4. Footnote `Showing X of Y buffered telegrams (newest first). Click a row to see the complete record. The buffer size can be changed with telegram_log_buffer_size.`

#### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Pause` / `Resume` | toggles `state.paused` (shell drops telegrams while paused) | – | – | no |
| `Send telegram` / `Close send form` | opens form (fetch descriptor once; defaults gateway = first, mode `eep`, eep `A5-38-08`) / closes | `eltako/send_telegram_form` | – | no |
| `Sync dashboards` | button text → `Syncing…`, disabled; result in `alert()`: `N dashboard(s) synced to <url> (folder '<f>'):` + `✓/✗ <title> - <message>` lines, or error/`Sync failed.` | `eltako/grafana/sync` | – | no |
| `Export CSV` | download `eltako_telegrams_<ts>.csv` of **filtered** buffer | – | – | no |
| `Export JSONL` | download `eltako_telegrams_<ts>.jsonl` (`application/x-ndjson`), filtered buffer, one JSON per line | – | – | no |
| `Import telegrams` | file picker; replay; reload info/recent/statistics; `alert`: `N telegram(s) imported, M skipped.` + `Unknown devices: K` + first 5 errors | `eltako/telegram_log/import` | – | **yes**: `Replay '<name>' as received telegrams?\n\nNo telegrams will be transmitted. The imported frames will be decoded and used for device recognition.` |
| `Clear` | clears backend log + `state.telegrams = []`, reloads info/statistics | `eltako/telegram_log/clear` | – | **no** |
| row click | toggles the inline `tr.detail` row (full JSON of the record in `<pre>`) | – | – | – |
| `identify…` (Device cell, unknown rows only; title `What is this address? Everything which was seen, the possible profiles and devices - and add it`) | loads statistics, fetches suggestions for *this* telegram, opens popup | `eltako/telegram_log/statistics`, `eltako/telegram_log/suggestions` | – | – |
| `+ Add device` (popup) | `state.pendingNewDevice = {address, eep, platform, name: hw_type}` from `suggested`; `navigate("devices")` | – | – | no |
| candidate chip (EEP or model, `data-add-candidate`) | same, with that candidate (platform default `sensor`) | – | – | no |
| `Close` / × / backdrop (popup) | `state.unknownDetails = null` | – | – | – |
| `Send` (form) | builds payload by mode, shows result/error, reloads recent | `eltako/send_telegram` | – | no |
| `Close` (form) | `state.sendForm = null` | – | – | – |

#### Table columns (11, exact, in order)
`Time` · `Dir` · `Gateway` · `Address` · `Device / Entity` · `EEP` · `Message type` · `Status` · `Data` · `Signal` · `Values`

Cell details:
- Time: `formatTime(timestamp)` (mono)
- Dir: `↑ out` / `↓ in` (class `dir incoming|outgoing`)
- Gateway: `gateway_name || gateway_id`; tag `simulated` (title `This telegram was produced by the simulation - no hardware was involved`)
- Address: address or `-`; hint `bus <local_address>` if different
- Device / Entity: known → device_name + role tag (if role ≠ `device`) + entity ids hint; unknown → tag `unknown` + `identify…` button
- EEP: `telegram.eep`, else `teach_in_profile || decoded_eep` with hint `from teach-in`, else `-`
- Message type: `msg_type` raw from backend
- Status: `status` (title `ESP2/ESP3 status byte`)
- Data: `data || payload`
- Signal: `<rssi_dbm> dBm` or `-` (title `Signal strength (only reported by ESP3 transceivers)`); **no colour thresholds**
- Values: `formatDecoded(decoded, VALUE_LIMIT=8, {skipFalse:false})`; else hint `teach-in of <profile>` or `cannot be decoded with <eep>`
- Row classes: `unknown-row` (not known), `simulated-row`

Sort: none (buffer order, newest first). Detail row `colspan="11"`.

Filters (client side, `_filtered`): gateway (=`gateway_id`), direction, only unknown (`!known`), text over: address, local_address, device_name, eep, msg_type, data, gateway_name, `"simulated"` if simulated, entity_ids, teach_in_profile, decoded_eep, decoded text.

CSV columns (exact): `seq, timestamp, direction, gateway_id, gateway_name, simulated, msg_type, org, address, local_address, known, role, eep, device_name, entity_ids, area, status, data, raw, decoded_eep, decoded_source, decoded`

#### Identify popup (unknown address) — `lib/details.js unknownDetails` + `renderDetails`
- Title = address; subtitle `Not configured yet`; icon `mdi:help-circle-outline`
- Rows (empty ones hidden): `Address`, `Address on the bus`, `Gateway`, `Message types`, `Telegrams seen`, `First seen`, `Last seen`, `Last data`, `Signal` (`<rssi> dBm`, telegram only), `Probably a profile` (`<eep> (<confidence>)`), `Probably a device` (hw_type)
- Section `What it could be`: per candidate: EEP chip (`Add device with this EEP`), confidence tag (`confirmed`/`likely`/other), reason, decoded values (limit 6), model chips (`Add <hw_type> with this EEP`). On telegrams page the candidates are those fetched for the clicked telegram (`telegram_log/suggestions`), overriding statistics' candidates.
- Note if no profile: `No profile could be derived yet. A device usually reveals itself with the next telegram which carries data - press its button again, or teach it in (4BS).`
- Actions: `+ Add device` (primary), spacer, `Close`

#### Send form (`#send-form`, heading `Send EnOcean telegram`)
Fields:
- `Gateway *` select: `<name> (base id <base_id|->)`
- `Input *` select (modes, exact labels): `EEP fields` (`eep`), `profile teach-in (sensor announces itself)` (`teach_in`), `ELTAKO teach-in (actuator learns the sender)` (`eltako_teach_in`), `raw ESP2 hex` (`raw`)
- raw mode: `ESP2 telegram (hex) *`, placeholder `0b 07 00 00 00 09 00 00 b0 05 30  (11 body bytes, or 14 with A5 5A + checksum)`, help `11 body bytes, or the full frame A5 5A … checksum (checksum is validated).`
- other modes: `EEP *` select (`<eep> - <description>`; in profile teach-in mode suffix ` (<KIND>)`); empty list help: `No profile is offered here. The backend does not report any teach-in profiles - restart Home Assistant so that it serves the current version of the integration.`
  - teach-in modes filter EEPs to `teach_in.eltako_eeps` (fallback: `eep.eltako_teach_in` present); profile teach-in additionally requires `candidate.teach_in`
  - mode change keeps EEP if still offered, else first choice
- `Sender id *` (eep mode; help `Local id for bus gateways, base id + offset for transceivers.`) / `Sent from (address) *` (teach-in; help ELTAKO: `The sender address the actuator shall learn - the id Home Assistant switches it with.`, profile: `The address of the device which announces itself.`); placeholder `00-00-B0-01`
- teach-in: note text from backend (`teach_in.eltako_description` + `Data bytes of <eep>: <code>`, or `profile_description` + `kinds[...]`)
- eep mode: one field per `relevantFields(eep, form.fields)` (`fieldControl`, help from field info); a field that `decidesTheFields` re-renders; `eep.sendable === false` → `This profile can only be decoded - the library has no encoder for it, so no telegram can be built.`
- Error notice (warn) = `lastError.message || "Sending failed."`; result notice `Sent[ N telegrams]: <code>telegram</code>` + hex hint
- Buttons `Send` (primary), `Close`
- No client-side frame preview, no validation (all server side).

#### Storage / settings / Grafana
- localStorage/sessionStorage: **none**
- Settings read (via `telegram_log/info`): `enabled`, `hint`, `total_count`, `telegrams_per_minute`, `file_logging_enabled`, `file_path`, `file_rotate_after_days`, `file_written_count`, `timeseries_enabled`, `timeseries.{last_error,url,bucket,exported_count}`, `grafana_url`. Underlying settings keys: `log_enocean_telegrams`, `telegram_log_filename`, `telegram_log_buffer_size` (named in footnote), `telegram_log_decode_eep` (comment only), `timeseries_enabled`, `grafana_url`, `grafana_token` (backend only, for sync).
- Grafana: link pill + `Sync dashboards` button (button always rendered even without `grafana_url`; the `if (syncGrafana)` guard is always true).
- Buffer: 500 (shell). Values limit 8.

---

### 3 Page `radio`

| Property | Value |
|---|---|
| id | `radio` |
| title / nav label | `Radio reception` (already this label in v2.2.4) |
| subtitle | `The same radio telegram as every gateway received it: who hears what, where they differ and how strong the signal is` |
| icon / glyph | `mdi:access-point` / `◎` |
| modes / visible / badge | expert / – / – |
| refreshMs | **none on purpose**; reloads on `onTelegram` with debounce: delay = `max(window + 150 ms, 2000 ms − sinceLastLoad)`; one timer per burst; `leave()` clears timer |
| isEditing | not defined |
| styles | `RADIO_STYLES` (exported) |
| load | `loadLogInfo()`, `loadIntegrationInfo()` (only if not loaded), `_loadReport()` |

`onTelegram` ignores: no address / address starting `bus `, `role === "bus_message"`, any `bus_address` set, `local_address` set and not outgoing, sender ≠ selected sender, gateway not in selected gateways. Only newest request stores its result (request token).

#### WS commands

| command | params | purpose |
|---|---|---|
| `eltako/radio_comparison/report` | `{limit: 60, window_ms, filter: radioView, gateway_ids: [str], address: radioSender\|null}` (backend: limit default 50 max 200; window 10–5000 ms) | the whole analysis |
| `eltako/radio_comparison/clear` | – | `Reset comparison` |
| `eltako/telegram_log/info` | – | recording enabled |
| `eltako/integration_info` | – | configured gateways (names, rows for gateways that receive nothing) |

#### Status pills
`live` (title `Updates itself whenever a telegram arrives - no polling`) / `paused` (warn, title `The live view is paused, so no telegrams reach this page either. Use 'Analyse now' or resume it.`); if no bursts: `waiting for telegrams`; else `<n> telegrams compared`, `<n> seen by more than one`, `<n> received differently` (warn if >0), `<n> read differently` (only if >0), `<n> ms window` (title `Receptions of one address within this window count as the same transmission`).

#### Toolbar
1. search `#radio-filter` placeholder `Filter address, device, gateway, data…` (client-side, only address table + burst table)
2. `window` select `#radio-window`: `50 ms`, `100 ms`, `200 ms` (default), `300 ms`, `500 ms`, `1000 ms`, `2000 ms`
3. `sender` select `#radio-sender`: `all senders` + `<address> - <name> (<count>)` (patched in `_syncSenders` from `summary.available.addresses`)
4. spacer
5. `Analyse now` (`#radio-reload`)
6. `Export CSV` (`#radio-export`)
7. `Reset comparison` (`#radio-reset`, danger, title `Throw the recorded receptions away and start over. The live telegrams and their statistics are not touched.`)

#### Content sections (render order)
1. Cards (only if bursts): `Telegrams compared` (sub `<n> receptions in the buffer`), `Seen by several gateways` (`<n> by one only`), `Received differently` (`message type, data or status`), `Read differently` (`another profile or other values`), `Only a repeater hop apart` (`normal in a network with repeaters`), `Somebody missed it` (`at least one gateway`)
2. Controls row `Compare gateways`: `all` + one toggle button per gateway (multi-select); chip `sender <addr> ×` when sender set; hint `Every table below is computed for this selection only.`
3. Legend: `problem` / `worth a look` / `normal` swatches with texts
4. Notes: empty `Waiting for radio telegrams… …` (+ ` Nothing matches the current restriction - try "all" gateways and all senders.`); warn `Only one gateway is receiving radio telegrams`; notice ESP2 no-RSSI (`None of the gateways reports a signal strength. That is expected for the ESP2 gateways of the RS485 bus (FAM14, FGW14-USB) - only ESP3 transceivers deliver an RSSI value per telegram.`)
5. `Per gateway` table
6. `Gateway against gateway` table
7. `Where the differences are` table + `How many gateways heard the same transmission` bars (or empty `Every telegram was received identically by all gateways so far.`)
8. `Which gateway receives which device` matrix + path footnote
9. `One telegram, every gateway[ – <view>]` + view buttons + burst table
10. Footnote (window, buffer size `summary.buffer_size`, `covers_from`, `dropped_count`, ESP3-only RSSI)

#### Tables (exact column labels)
- **Per gateway**: `Gateway` · `Received` · `Rate` · `Missed` · `First` · `Alone` · `Path` · `Disagreed` · `Signal (avg)`. Gateway cell tags: `simulated`, `not configured`, `receives nothing` (row `issue` when configured gateway received/sent nothing while others did). Rate attention <90 %; meter weak <90, bad <60. Signal attention if avg < −85; hint `<max> … <min>` or `no RSSI`. Footnote on Missed. Rows sorted by numeric gateway id.
- **Gateway against gateway**: `Pair` · `Both` · `Only A` · `Only B` · `Neither` · `Received differently` · `Read differently` · `Different path` · `Signal Δ` (`+x dB`, hint `<name> is stronger`).
- **Where the differences are**: `What differs` · `Telegrams` · `On which device` · `Which gateway differs`. Groups `Received differently` (issue), `Read differently` (issue), `Different path` (normal), each with `show these` button (sets view). Device buttons `<name> ×<count>` set sender; `and N more`; tied hint. Field labels: `message type`, `ORG`, `data bytes`, `status byte`, `repeater hops`, `profile`, `values` (with explanations). Rows sorted by count desc.
- **Which gateway receives which device** (`table.matrix`): `Address` (+ `only this` button → sender) · `Device` (tag `unknown`, eep hint) · `Telegrams` · `Differing` (`+N hops`) · one column per gateway (`<name>` + hint `count / rate / signal / path`; cell `count`, `rate · dBm`, path chips `direct`/`L1`/`L2` with counts, meter; `–` + issue when never heard; attention when share <0.99 or not direct or rssi < −85) · `Last seen`.
- **Burst table** (clickable): `Time` · `Address` · `Device` · `Gateways` · `Signal per gateway` (kv `<gw> <dBm|sent|ok>` + `missing: …` tag) · `Difference` (tags or `identical`) · `Spread` (`ms`) · `Signal Δ` (`dB`). Row class issue/attention. Click toggles detail; open state kept in `state.radioOpen` keyed `address|timestamp_ms`. Footnote `Click a row for the reception of every single gateway. Showing X of Y telegrams of this kind (the last N are kept with all their details).`
- **Burst detail**: `Gateway` (tags `sent`, `differs`, hint `bus <local>`) · `Offset` (`+N ms`) · `Message type` · `ORG` · `Data` (differing bytes `b.byte-diff`) · `Status` · `Path` (`direct`/`L<n>` + `+N repetition(s)`) · `Signal` · `Read as` · `Values`; below: per-field values with majority/tied hints, `Did not receive it: …`, `First reception <datetime>`.

#### Views (buttons above burst table, exact labels, with live counts)
`all`, `identical`, `received differently`, `read differently`, `repeater hop only`, `somebody missed it`, `only one gateway`, `repeated` (ids `all, identical, disagreeing, interpreted, hops, missing, single, repeated`); hint `Filters this table only - the numbers above always describe everything which was recorded.` View is sent to backend (`filter`).

#### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Analyse now` | immediate reload | `eltako/radio_comparison/report` | – | no |
| `Export CSV` | download `eltako_radio_reception_<ts>.csv` (address matrix, **all addresses, not text-filtered**) | – | – | no |
| `Reset comparison` | clear backend receptions, reset state, reload | `eltako/radio_comparison/clear` + report | – | **no** |
| window select / sender select | set state, reload | report | – | – |
| `all` / gateway buttons | toggle gateway restriction, reload | report | – | – |
| `sender <addr> ×` | clear sender, reload | report | – | – |
| `only this` / device buttons in diff table | set sender, reload | report | – | – |
| view buttons / `show these` | set view, reload | report | – | – |
| burst row click | toggle detail (remembered) | – | – | – |

CSV columns: `address, device, eep, known, telegrams, differing, disagreeing, last_seen` + per gateway (name with `;`→`,`): `<name> count`, `<name> rate`, `<name> rssi_avg`, `<name> direct`, `<name> repeated`.

#### Thresholds / buffers
- `RSSI_BEST = -40`, `RSSI_WORST = -95` (meter range), `RSSI_WEAK = -85` (attention below). Meter for signal: weak <55 % (≈ −64.75 dBm), bad <30 % (≈ −78.5 dBm). Rate meter: weak <90 %, bad <60 %.
- Colours: issue = red (`--label-badge-red #e53935`), attention = `--eltako-warn`, meter good = `--label-badge-green #43a047`.
- Report `limit: 60` bursts; backend reception buffer default 10 000 (`summary.buffer_size`), independent of live buffer.
- localStorage: **none**. Shell state keys: `radioComparison, radioFilter, radioWindowMs (200), radioView ("all"), radioGateways ([]), radioSender (null), radioOpen ({})` — survive page switches, not reloads.
- Settings / Grafana: none.

---

### 4 Page `reception`

| Property | Value |
|---|---|
| id | `reception` |
| title / nav label | `Reception` |
| subtitle | `How well the gateways hear - signal strength, repeaters and coverage` |
| icon / glyph | `mdi:signal-variant` / `≈` |
| modes / visible / badge | expert / – / – |
| refreshMs | `3000` (shell re-runs `load` → `loadLogInfo` + survey) |
| isEditing | not defined |
| load | sets default window 60, loads spots from localStorage, `loadLogInfo()`, `_loadSurvey()` |

#### WS commands

| command | params | purpose |
|---|---|---|
| `eltako/reception/survey` | `{window: seconds, address: receptionAddress\|null}` | survey (gateways + links) |
| `eltako/telegram_log/info` | – | recording enabled |

#### Status pills
`<n> telegram(s)` (on / warn if 0); `no signal strength` (warn, only if `!has_rssi`, title `Only ESP3 transceivers (FAM-USB, USB300, LAN gateways) report a signal strength. Everything else is counted, but without dBm.`); `<n> spot(s)`.

#### Toolbar
1. select `#reception-window`: `last minute` (60, default), `last 5 minutes` (300), `last 15 minutes` (900), `last hour` (3600)
2. select `#reception-address`: `every transmitter` + `<address> - <name>` (from current survey links; the watched address is kept even if absent)
3. spacer
4. input `#spot-name` placeholder `Name of this spot…`
5. `Save this spot` (primary, icon `mdi:map-marker-plus`)
6. `Export CSV`
7. `Clear spots` (danger)

Caveat (from code reading, not run): the toolbar is built once per page entry and the shell renders it *before* `load` resolves, so on the first visit the transmitter select likely contains only `every transmitter` until the page is re-entered. Uncertain — flag for verification.

#### Content sections
1. Gateway cards (`.survey-card`, tone by quality) — or empty `No radio telegram in the selected window. Press a button on a device - what arrives here is what a gateway can hear from where it is.` Card: name (`Gateway <id>` fallback), `<avg> dBm average` or `–`, rssi bar, quality tag + hint (or `no signal strength reported`), `<n> telegrams of <k> transmitter(s) · <x>/min`, `<p>% repeated` (+ ` - the direct path does not carry` if ≥ 25 %)
2. Links table: `Transmitter` · `Gateway` · `Signal` · `last` · `avg` · `min / max` · `Telegrams` · `Repeated` · `Last heard`. Signal cell: bar + quality tag or hint `no dBm`. Telegrams `<n>` + `<x>/min`; Repeated `<p>%` + `<r> of <n>`. Row `unknown-row` when quality weak. Order from backend: strongest avg first, then count.
3. Spots: empty notice `Measure a spot` (`Put the gateway where you want it …`) or heading `Measured spots` + `<n> saved in this browser` and table `Spot` · `Measured` · `Gateway` · `Signal` · `Quality` · `Telegrams` · `Repeated` · (blank; `remove` button). One row per gateway, rowspan per spot; `nothing heard` when spot has no gateways.
4. Hint block (radio only / ESP3 / Repeated); if `buffer_limited`: `Note: the recording buffer only reaches back to <covers_from> … Increase telegram_log_buffer_size for a longer survey.`
- Before first answer: `Measuring…`

#### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| window select | reload survey | `eltako/reception/survey` | – | – |
| transmitter select | reload survey for one address | `eltako/reception/survey` | – | – |
| `Save this spot` | snapshot `{id, name (or "Spot N"), measured_at ISO, window_seconds, address, gateways[], links[]}` → state + localStorage | – | – | no |
| `Export CSV` | download `eltako_reception_<ts>.csv` (all spots × links) | – | – | no |
| `Clear spots` | delete all spots (no-op if none) | – | – | **yes**: `Delete all saved spots of this survey?` |
| `remove` (per spot) | delete one spot | – | – | **no** |

CSV columns: `spot, measured_at, window_seconds, gateway_id, gateway_name, address, device, count, per_minute, rssi_last, rssi_avg, rssi_min, rssi_max, quality, repeated, repeated_share`

#### Thresholds / storage
- Quality (backend `observation/reception.py`): ≥ −60 `excellent` (“plenty of reserve”, tone good), ≥ −75 `good` (“survives a closed door”, good), ≥ −85 `fair` (“works, but without much reserve”, neutral), else `weak` (“one obstacle more and it is gone”, warn). None when no RSSI.
- Bar range −100 … −40 dBm, min width 3 %, warn colour < −85 dBm.
- Repeated warning share ≥ 0.25.
- Backend: default window 300 s, max 3600 s (frontend always sends its own, default 60).
- **localStorage key: `eltako-reception-spots`** (JSON array).
- Shell state: `receptionWindow`, `receptionAddress`, `receptionSpots`, `reception`.
- Settings referenced: `telegram_log_buffer_size` (text only). No Grafana.

---

### 5 Page `statistics`

| Property | Value |
|---|---|
| id | `statistics` |
| title / nav label | `Statistics` |
| subtitle | `Telegram statistics per EnOcean address incl. EEP and entity references` |
| icon / glyph | `mdi:chart-box-outline` / `▥` |
| modes / visible / badge | expert / – / – |
| refreshMs | `5000` |
| isEditing | `!!ctx.state.unknownDetails` (popup open pauses refresh) |
| styles | `DETAILS_STYLES` |
| load | `loadLogInfo()`, `loadStatistics()` |

#### WS commands

| command | params | purpose |
|---|---|---|
| `eltako/telegram_log/statistics` | – | summary, devices, unknown_devices (with suggestions) |
| `eltako/telegram_log/info` | – | recording enabled |
| `eltako/telegram_log/refresh_devices` | – | `Refresh known devices` |

(No `telegram_log/suggestions` call — popup uses suggestions already in `statistics.unknown_devices`.)

#### Status: no `renderStatus` (no pills).

#### Toolbar
1. search `#filter` placeholder `Filter address, device, EEP, entity, area…` (state `deviceFilter`)
2. checkbox `#only-unknown-devices` label `only unknown`
3. spacer
4. `Refresh known devices`
5. `Export CSV`

#### Content sections
1. Cards: `Addresses seen`, `Known` (good), `Unknown` (warn if >0), `Bus messages` (only if >0, sub `polling / discovery, no EnOcean address`), `Telegrams`, `Telegrams / min`, `Filtered polling`, `Log file` (`<written>` with sub `rotates after <d> d / <mb> MB` or `rotates after <mb> MB` or file_error; or `off` warn `telegrams are not persisted`), `Timeseries export` (only if timeseries_enabled; `<exported_count>`, sub last_error or `InfluxDB bucket <bucket>`)
2. Chips `count_by_msg_type` (sorted by count desc)
3. Identify popup (if open)
4. Table or `No telegrams recorded yet.`
5. Footnote `<n> addresses. Click a column header to sort. Intervals describe the time between two telegrams of that address.`

#### Table columns (12, exact, in order; * = sortable)
`Address`* · `Device / Entity`* · `EEP`* · `Platform` · `Area`* · `GW` · `Count`* · `in / out` · `∅ interval`* · `min / max` · `Last seen`* · `Last values`

- Sort keys: `address, name, eep, area, count, avg_interval, last_seen`; default `deviceSort: "count"`, descending. Click same column toggles direction; new column starts **descending**. Header class `sorted`.
- Address: hint `bus <local>`; Device: name or tag `unknown` + `identify…`; role tag; each entity id with **live HA state** `= <b>state unit</b>` (from `hass.states`); EEP: `eep || teach_in_profile || -`; GW: `gateway_ids` joined; Last values: `formatDecoded(last_decoded, 4)`. Row `unknown-row`.
- Filter: only unknown + text over address, local_address, name, eep, area, entity_ids, platforms.

CSV (`eltako_device_statistics_<ts>.csv`, filtered rows) columns: `address, local_address, known, role, name, eep, platforms, area, entity_ids, gateway_ids, count, count_incoming, count_outgoing, first_seen, last_seen, min_interval, avg_interval, max_interval, msg_types, last_data, last_decoded`

#### Buttons & actions

| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Refresh known devices` | backend re-reads configured devices; reload statistics + info | `eltako/telegram_log/refresh_devices` | – | no |
| `Export CSV` | download filtered statistics | – | – | no |
| column header click | sort | – | – | – |
| `identify…` | opens identify popup (same `unknownDetails` popup; no Signal row; candidates from statistics) | – | – | – |
| `+ Add device` / candidate chips | `pendingNewDevice = {address, eep, platform, name: hw_type}`; navigate `devices` | – | – | no |
| `Close` / × / backdrop | close popup | – | – | – |

- Storage: none. Shell state: `deviceFilter`, `onlyUnknownDevices`, `deviceSort`, `deviceSortDescending`, `unknownDetails` (**shared with telegrams page**).
- Settings read via statistics summary: `file_logging_enabled`, `file_written_count`, `file_error`, `file_rotate_after_days`, `file_max_size_mb`, `timeseries_enabled`, `timeseries.{exported_count,last_error,bucket}`.
- **Grafana: nothing on this page** (no link list, no iframe, no dashboard list). Only the “Timeseries export” card.

---

### 6 Parity mapping

| ID | Matrix text | Supported by (code) | Notes |
|---|---|---|---|
| T1 | Live list (11 columns), filters, pause, only unknown | telegrams table (11 cols), text/gateway/direction filters, only unknown, Pause/Resume, row-click JSON detail, row classes, footnote | ✔ matches count; column names see discrepancies |
| T2 | Send form: EEP fields / profile teach-in / ELTAKO teach-in / raw ESP2 | `_renderSendForm` 4 modes | ✔ |
| T3 | Identify popup for unknown address + Add | `identify…` → popup with candidates, `+ Add device`, candidate chips | ✔ |
| T4 | Export CSV / JSONL, Import telegrams, Clear, Sync dashboards, status pills | toolbar + `renderStatus` | ✔ |
| R1 | Gateway comparison (window, sender, views, all tables), Export CSV, Reset | radio page entirely | ✔ |
| S1 | Survey per gateway + links table + saved spots + CSV | reception page | ✔ |
| ST1 | Counters, columns, only unknown, refresh known, CSV, identify popup | statistics page | ✔ |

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

### 7 SPEC vs CODE discrepancies

#### §9 Live telegrams
1. **Subscribe command**: §9.1 says `eltako/telegrams/subscribe`; code uses **`eltako/telegram_log/subscribe`** (§2.5 of the spec is correct → spec is internally inconsistent).
2. **Columns**: §9.1 lists 9 columns `Time · Direction (rx/tx) · Gateway · Message type · Address · Device · Data · Status · dBm`. Code has **11**: `Time · Dir · Gateway · Address · Device / Entity · EEP · Message type · Status · Data · Signal · Values`. Missing in spec: `EEP`, `Values`. Order wrong (Address before Message type; Status before Data). Labels wrong: `Dir` (not “Direction”), values `↑ out`/`↓ in` (not rx/tx), `Device / Entity` (not “Device”), `Signal` (not “dBm”). Matrix T1 correctly says 11. §9.4 “identical labels” therefore must refer to the code labels, not §9.1.
3. Gateway cell shows `gateway_name || gateway_id` as delivered; the example “EnOcean Gateway - fam14 (Id: 0)” and message-type names `RPSMessage`, `Regular4BSMessage` are backend data — not verified here.
4. Signal: “empty for ESP2” — code shows `-` (not empty).
5. **Filters**: spec lists a **message-type filter** — does not exist (msg_type only matched by the free-text filter). Label is `only unknown`, not “only unknown senders”. Spec omits that the text filter also searches decoded values/entities/EEP.
6. **Row click**: spec says “Detail drawer: raw frame, decoded fields, EEP, device link; Identify for unknown senders”. Code: row click toggles an **inline table row with the full JSON record** (`<pre>`); no drawer, no device link, no separate raw/decoded rendering. `identify…` is a button in the Device cell, not inside the row detail.
7. **Send form**: spec says “Gateway, message type, sender, destination/data, status; Send”. Code has **no message-type, destination or status field**; fields are `Gateway *`, `Input *` (4 modes), `EEP *`, `Sender id *`/`Sent from (address) *`, EEP value fields, or `ESP2 telegram (hex) *` in raw mode. Buttons `Send`, `Close`.
8. **Export**: spec says “CSV of the filtered buffer” only; code also has `Export JSONL` (T4 has it; §9.1 omits it), plus `Import telegrams`, `Clear`, `Sync dashboards` not listed in §9.1.
9. **“keyboard behaviour MUST NOT change”**: there is no page-specific keyboard behaviour in telegrams.js.
10. **Pause**: spec implies pause/resume of a buffered stream; code **discards** telegrams while paused (no queue/backfill) and pause also freezes the radio page.
11. §9.2 raw/preview assumes ESP3 frames for USB300/LAN; current raw mode is **ESP2 only** (`raw ESP2 hex`), and teach-in modes build telegrams server-side. “Use in send form” and client validation do not exist (correctly marked new).
12. Status pills not described in §9 (only in T4); Grafana link pill not mentioned in §9 or §11.
13. Spec §9.1 says “colours … MUST NOT change” — Signal has no dBm colour coding in telegrams.

#### §10.1 Radio reception
14. Nav label is **already** `Radio reception` in v2.2.4 (`title: "Radio reception"`); “formerly Radio coverage” / “rename the nav label only” is a no-op.
15. Spec description of today’s table (“per transmitter table with last seen, telegram count, dBm min/avg/max per receiving gateway, repeater level, trend sparkline; sort by worst signal; filter by gateway / room”) does not match:
    - per transmitter × gateway the matrix shows count, rate, **avg** dBm and path levels — **no min/max per transmitter** (min/max only per gateway, in `Per gateway` hint);
    - **no trend sparkline** anywhere;
    - **no sorting** (backend order; no sortable headers);
    - **no room filter**; restrictions are gateway multi-select, sender select, text filter, window, views.
16. Spec omits most of what R1 actually contains: window select, 8 views with counts, `Compare gateways`, `Gateway against gateway` pair table, `Where the differences are`, gateway-count bars, burst table with detail, `Analyse now`, KPI cards, legend, notes. (Matrix R1 is closer than §10.1.)
17. **Thresholds**: spec “≥ −70 good, −70…−85 fair, < −85 poor”. Code radio: only `RSSI_WEAK = -85` (attention below), meter range −95…−40 with weak <55 % (≈ −64.75 dBm) / bad <30 % (≈ −78.5 dBm). Reception (backend): −60 excellent / −75 good / −85 fair / weak. There is no −70 boundary anywhere. Spec’s “keep thresholds” cannot be kept because they don’t exist; three different scales exist today.
18. “ESP2 gateways show ‘no dBm (ESP2)’ instead of an empty cell”: today the per-gateway cell shows `-` + hint `no RSSI`, bursts show `ok`/`sent`, and a page notice explains ESP2. Not an empty cell, not 0 dBm.
19. Reset label is `Reset comparison` (matrix says “Reset”); no confirm.
20. “route and storage keys stay”: radio has **no storage keys** (only in-memory shell state).

#### §10.2 Reception
21. Spec flow “pick device → press button / trigger → collect N telegrams → show dBm per gateway + recommendation (‘add repeater’, ‘move gateway’)” does not exist. Code: rolling **time window** (`last minute` … `last hour`), optional transmitter, 3 s auto-refresh; no trigger, no “collect N”, **no recommendation texts** (only quality hints like `one obstacle more and it is gone`, ` - the direct path does not carry`).
22. Spec omits saved spots (`Save this spot`, `Measured spots`, `remove`, `Clear spots` with confirm, localStorage `eltako-reception-spots`), spot CSV, the links table, buffer-limited note (all in S1 though).

#### §11 Statistics & Grafana
23. §11.1 columns “telegrams rx/tx, last seen, errors, rate per hour, gateway” vs code `Address · Device / Entity · EEP · Platform · Area · GW · Count · in / out · ∅ interval · min / max · Last seen · Last values`. **No errors column, no rate per hour** (only global `Telegrams / min` card). Spec omits EEP, Platform, Area, intervals, Last values, live entity state.
24. “Same columns, sort and **reset button**”: there is **no reset button** on statistics; the buttons are `Refresh known devices` and `Export CSV` (clearing is `Clear` on telegrams).
25. §11.2 “Keep the existing link list (5 dashboards, opened via grafana_url, token from settings)”: **no such list exists** in v2.2.4. Existing Grafana UI = `Grafana ↗` pill on telegrams (`<grafana_url>/dashboards?tag=eltako`) + `Sync dashboards` button on telegrams (token used only by backend sync). The 5 dashboards exist only as JSON in `custom_components/eltako/grafana/dashboards/` (device-analysis, errors-and-health, product-test-inspector, telegram-overview, telegrams-per-device).
26. “Dashboards ship as JSON in `grafana/`”: actual path `custom_components/eltako/grafana/dashboards/` (plus `dev/grafana/provisioning/`).
27. “A simulated preview panel (embedded iframe …) **stays** at the bottom”: does **not exist** today — it is new, not kept.
28. Matrix ST1 “same + Grafana section” presents the section as an extension, but §11.2 text claims parts are existing.
29. Settings help says Grafana URL empty “hides both” (link and Sync button), but the `Sync dashboards` button is **always rendered** (code bug vs. help text).

#### Cross-cutting
30. §2.3 DIAGNOSE order “Live telegrams, Radio reception, Reception, Statistics, Logs” differs from committed nav order (…Radio reception, **Statistics, Reception**…). (The uncommitted panel change adopts the spec order.)
31. §14.1 is headed “Kept (ST1)” for **Settings**, but matrix ST1 = statistics, SE1 = settings → ID collision in spec.
32. §2.5 popup close via Esc correctly marked [new] — confirmed absent today.
33. §2.6 lists telegrams identify popup + statistics as `+ Add device` entry points: today they hand off via `state.pendingNewDevice = {address, eep, platform, name: <hw_type>}` + `navigate("devices")`; candidate chips also hand off (not mentioned in spec).
34. §16.3 error contract `{code, message}` / `busy`: these four pages do not use `data-busy-block` or `isBusy`; errors surface as `alert()` (sync, import), inline notice (send), or the shell “Websocket request failed” notice.
35. Spec never mentions `telegram_log_buffer_size` vs. the hard 500 cap in the shell: the footnote tells users to change `telegram_log_buffer_size`, but the frontend caps at 500 regardless (setting max is 100000).


---

# Part 5 – Tools and system: logs, tests, simulation, settings, help, about

## Inventory 5: tools and system pages (logs, tests, simulation, settings, help, about)

Source: `git show HEAD:custom_components/eltako/frontend/pages/<page>.js` (HEAD equals tag v2.2.4 for the frontend).
Backend details were checked where the page relies on them (HEAD versions of `observation/integration_log.py`, `tools/device_tests.py`, `simulation/service.py`, `simulation/core/presets.py`, `config/general_settings.py`, `const.py`, `catalog/help_catalog.py`).

**Uncommitted changes:** `git diff HEAD` shows changes only in `pages/home.js` and `pages/devices_config.js`. **None of the six pages covered here has uncommitted changes.** The untracked `tests/test_frontend_ui_contract.py` asserts that `pages/simulation.js` contains `"ctx.api.call"` and `"error"`. Treat that as a contract marker.

**Shell facts that apply to all six pages** (`eltako-panel.js` @HEAD):
- `pageModes = (page) => page.modes || ["expert"]`. A page without `modes` appears **only in Expert**. That is the case for logs, tests, simulation and settings.
- The refresh timer runs only if `page.refreshMs` is set. It skips a tick when `state.editor`, `state.gatewayEditor` or `state.sendForm` is set, or when `page.isEditing(ctx)` returns true.
- `_onActivityChanged`: when the last activity job finishes, the current page gets one `load()` + render (unless it is editing).
- **None of the six pages uses `data-busy-block`, `localStorage` or `sessionStorage`.** All their state lives in `ctx.state.*` and only lasts for the session.

---

### 1 Logs (`logs.js`)

| Property | Value |
|---|---|
| id | `logs` |
| title / nav label | `Logs` |
| subtitle | `What the integration writes - and how much of it` |
| icon / glyph | `mdi:text-box-search-outline` / `▤` |
| modes | not set, so **expert only** |
| visible / badge | none |
| refreshMs | `4000` (const `REFRESH_MS`) |
| isEditing | none. The 4 s refresh keeps running while the user types in search. Search is debounced at 300 ms and calls `requestContentRender()`. |

#### WS commands
| command | params | purpose |
|---|---|---|
| `eltako/logs/recent` (`WS.LOGS_RECENT`) | `{limit: 500, level: state.logLevelFilter \|\| null, search: state.logSearch \|\| null}` | Reads the backend ring buffer of the Python logger **`eltako`** (`RingBufferHandler`, capacity `BUFFER_SIZE = 2000`). Level and search filtering happen in the backend. Search matches message or logger, case-insensitive. The response has `entries, total, dropped, buffer_size, now, level, effective, options`. |
| `eltako/logs/level` (`WS.LOGS_LEVEL`) | `{level}` where level is one of `inherit, debug, info, warning, error` | Changes the integration log level **and persists it** as general setting `log_level` (backend `async_set_overrides`). It is applied directly, without reloading gateways. |
| `eltako/logs/clear` (`WS.LOGS_CLEAR`) | none | Clears the ring buffer and resets the `seen` counter. |

#### Sections (render order)
1. **Toolbar** (`renderToolbar`, class `log-toolbar`):
   - `Log level` select (`#log-level`). Options come from the backend (`logs.options`, fallback `["inherit"]`). The selected value is `logs.level || "inherit"`.
   - Level hint: the `LEVEL_HINTS` text for the selected level, then `· effective: <b>{effective}</b>`.
   - `Show` select (`#log-filter-level`).
   - Search input (`#log-search`, type `search`, placeholder `filter (text or logger)`).
   - Buttons `download` and `clear buffer`.
2. **KPI cards**: `Records shown` (entries.length), `Warnings` (WARNING count), `Errors` (ERROR + CRITICAL), `Buffer` (`{buffer_size} lines`).
3. **Dropped hint** (if `logs.dropped`): `{n} older record(s) already left the buffer - the Home Assistant log file has them all.`
4. **Log lines** (`#log-lines`, max-height 62vh, monospace).

Empty and error states:
- If `logs` is null: `The log could not be read.`
- If there are no entries: `Nothing in the buffer[ for this filter]. The buffer starts empty after a restart of Home Assistant; with the level on <b>inherit</b> only warnings and errors usually arrive.`

#### Exact strings
- `LEVEL_HINTS`:
  - `inherit`: "as configured in Home Assistant (`logger:`)"
  - `debug`: "everything, including every telegram of the bus - a lot, and the answer to most questions"
  - `info`: "what the integration does: gateways, scans, teach-ins"
  - `warning`: "only what went wrong or looks wrong"
  - `error`: "failures only"
- `Show` options: `everything` (""), `info and worse` (info), `warnings and worse` (warning), `errors only` (error).

#### Line format / columns
The grid has three columns, plus an optional row for the exception:
1. **time**: time of day only (the part after `T`). The full timestamp is in `title`.
2. **level**: label `debug / info / warning / error / critical`, with tone muted / "" / warn / bad / bad. Lines with tone `bad` get a highlighted background.
3. **message**: prefixed with `[logger]` when the logger is not `eltako`. The `eltako.` prefix is stripped.
4. **exception**: shown as `<pre class="log-exception">` when present.

On narrow screens (<700px) the columns stack.

#### Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Log level` select (change) | Sets and persists the integration level, reloads, re-renders. On failure: `alert(lastError.message \|\| "The log level could not be changed.")` | `eltako/logs/level` | none | no |
| `Show` select (change) | Sets the `state.logLevelFilter` minimum level, reloads | `eltako/logs/recent` | none | no |
| search input (input) | `state.logSearch`, 300 ms debounce, reloads (backend search) | `eltako/logs/recent` | none | no |
| `download` | Downloads `eltako_log_<timestampForFilename()>.log` (`text/plain`). One line per entry: `${time} ${level} [${logger}] ${message}`, with the exception on the next line. **Only the currently loaded entries are included** (max 500, after filtering). | none (client side) | none | no |
| `clear buffer` | Clears the backend buffer, reloads | `eltako/logs/clear` | none | **no** |
| (implicit) tail-follow | `afterRender` keeps the scroll at the bottom while the user is less than 40 px from it. Scrolling up stops following (`this._stickToBottom`). | none | none | n/a |

#### Storage / settings
- localStorage / sessionStorage: none.
- ctx.state keys: `logs`, `logLevelFilter`, `logSearch`.
- Settings: none read directly. The level select writes setting `log_level` through the backend.

#### Parity mapping
| Function | Matrix |
|---|---|
| Level select (changes integration level, persisted) | L1 "Level select" |
| Show filter | L1 "show filter" |
| Search | L1 "search" |
| download | L1 "download" |
| clear buffer | L1 "clear" |
| tail-follow (sticky bottom) | L1 "tail-follow" |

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

### 2 Tests (`tests.js`)

| Property | Value |
|---|---|
| id | `tests` |
| title / nav label | `Tests` |
| subtitle | `Functional device tests against the real hardware (link reliability, cover travel times)` |
| icon / glyph | `mdi:test-tube` / `✓` |
| modes | not set, so **expert only** |
| visible | `settings.enable_test_page !== false && settings.enable_test_page !== "False"`, read from `ctx.state.integrationInfo.general_settings`. Visible by default when the key is missing. |
| badge | none |
| refreshMs | none. Updates arrive by websocket subscription. |
| isEditing | none |

#### WS commands
These are local constants, not `WS.*`.

| command | params | purpose |
|---|---|---|
| `eltako/integration_info` (via `ctx.loadIntegrationInfo()`) | none | Gateways and settings, used for visibility |
| `eltako/device_tests/info` | none | `{gateways[{id,name,connected,wired}], tests[descriptors], actuators{gwId:{actuators[]}}, covers{gwId:{covers[], default_sequence}}, running, test, log, result}` |
| `eltako/device_tests/start` | `{test, params}` | Starts one test (`config` / `actuator` / `burst` / `cover`). The backend refuses if a gateway's bus is busy (`_check_bus_is_free`). |
| `eltako/device_tests/stop` | none | Stops the running test |
| `eltako/device_tests/subscribe` | none (via `hass.connection.subscribeMessage`) | Event kinds: `log` (`line`, `style`) is appended live to `#dt-log` and capped at 200 lines. `status` (`running`) and `result` (`result`) trigger a content re-render. **It never unsubscribes** (there is no `leave` hook). |

#### Tests that exist in v2.2.4
There are exactly four, from backend `TEST_DESCRIPTORS`. They render in this order:

| Order | id | name (backend) | gateway constraint |
|---|---|---|---|
| 1 | `config` | `Configuration check` | Any gateway or "all gateways". Sends nothing. |
| 2 | `actuator` | `Actuator / teach-in test` | One gateway. Only switch and light with a sender. Has a `warning`. |
| 3 | `burst` | `Bus burst test` | `wired_gateways_only: true`. Needs at least 2 wired gateways (FAM14, FGW14-USB). |
| 4 | `cover` | `Cover travel time test` | One gateway of any kind |

#### Sections (render order)
0. If there are no gateways, only this notice: `No gateways`: "The tests drive the gateways of the running integration. Configure at least one gateway first (page **Devices**)."
1. **Status cards**:
   - `Gateways` (`connected / total`, sub `all connected` or `not every gateway is connected`)
   - `Test state` (pulsing `{test}` or `idle`)
   - `Last result` (`successful` / `failed` / `–`)
   - Notice `Two wired gateways needed for the burst test` if fewer than 2 wired gateways are connected.
2. **Configuration check** card:
   - Field `Gateway` (`#config-gw`, first option `all gateways`). Help: "The check reads the configuration only - no telegram is sent, nothing is changed."
   - Button `Check configuration`. Hint: "Safe at any time, also while the bus is busy."
3. **Actuator / teach-in test** card:
   - `Gateway` (`#actuator-gw`).
   - `Command per device` (`#actuator-command`): `on_off` "switch on, then off", `off_on` "switch off, then on", `on` "switch on only", `off` "switch off only".
   - `Answer timeout (s)` (default 3, 0.5–30, step 0.5).
   - `Pause (s)` (default 1, 0–10, step 0.5).
   - Actuator checkbox list: checked if the actuator has a sender. Without a sender the box is disabled and shows `missing – cannot be tested`.
   - Warning notice `The actuators really switch` (text from the backend).
   - Button `Start actuator test`.
4. **Bus burst test** card:
   - Fewer than 2 wired gateways: notice `Not enough wired gateways` with `gateway_requirement`, plus a count of the excluded wireless gateways.
   - Otherwise: `Gateway 1 (sends)`, `Gateway 2 (receives)`, `Telegrams` (default 44, 1–1000), `Delay (s)` (default 0.01), `Runs` (default 1, 1–100), and button `Start burst test`.
5. **Cover travel time test** card:
   - `Gateway` (`#cover-gw`).
   - `Movement sequence` (default from the backend `default_sequence`, else `up:25,pause:2,down:25`).
   - `Runs` (default 1, 1–20).
   - Cover checkboxes, all checked. Each shows its sender and `opens X s / closes Y s`.
   - `Actuator addresses` (placeholder `00-00-00-06, 00-00-00-07`) and `Sender addresses` (placeholder `00-00-B0-06, 00-00-B0-07`).
   - Button `Start cover test`. Hint: "The covers really move – make sure nobody is standing in the way."
6. **Log** (`<h2>Log</h2>`):
   - While running: `{test} is running` and button `Stop`.
   - `{n} line(s)`, plus buttons `Copy` and `Clear view`.
   - `#dt-log` box. Empty text: `No test executed yet.`
7. **Result** (only when there is a result and nothing is running): header `Result` + `successful`/`failed` + `{test} test`, then one view per test:
   - **burst**: cards Runs / Telegrams sent / Received / Lost (loss %) / Foreign telegrams. Table columns `Run | Sent | Received | Lost | Foreign | Result` (the first 6 missing addresses). Hint when telegrams were lost.
   - **actuator**: cards Answered / Devices / Slowest answer. Table columns `Device | Platform | Sender | Command | Answer | Result`. "No answer from …" hint.
   - **config**: cards Errors / Warnings / Hints / Checked. Table columns `Severity | Device | Check | What to do` (badges error→failed, warning→unknown, info→role). Or "Nothing to complain about …".
   - **cover**: cards Movements / Covers / Foreign telegrams. Recommendations table `Cover | Measured up | time_opens | Measured down | time_closes | Suggestion` ("configure at least **N s**"). Movements table `Run | Step | Cover | Command | Reaction | Measured | Reported | Direction | End position | Result`.
   - Any other result: the `result.error` notice.

#### Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Check configuration` | `start("config", {gateways: value ? [Number] : null})` | `eltako/device_tests/start` | none (disabled while `info.running`) | no |
| `Start actuator test` | Without a selection: `alert("Select at least one actuator. A device without a sender cannot be tested - configure a sender for it first.")`. Otherwise starts with `{gateway, devices, command, timeout, settle}`. | `…/start` | none (disabled if running or no actuators) | no (warning notice only) |
| `Start burst test` | `{gateway1, gateway2, count, delay, runs}` | `…/start` | none (disabled while running) | no |
| `Start cover test` | `{gateway, covers: explicit addresses \|\| checked, senders \|\| null, sequence, runs}` | `…/start` | none (disabled while running) | no |
| `Stop` (`#dt-stop`, danger) | Stops the running test | `eltako/device_tests/stop` | none | no |
| `Copy` | Copies the log lines to the clipboard. Label shows `Copied` for 1.5 s. On failure: alert `The log could not be copied to the clipboard.` | none | none | no |
| `Clear view` | Clears only the client log array. The backend log and result stay. | none | none | no |
| gateway selects (actuator/cover) | Change triggers a re-render with that gateway's actuators/covers. Cover gateway change resets the sequence to the default. | none | none | no |

Start failure: `alert("Cannot start the test:\n" + message)`.

#### Storage / settings
- localStorage / sessionStorage: none.
- ctx.state keys: `deviceTests`, `dtConfigGateway`, `dtActuatorGateway`, `dtActuatorCommand`, `dtCoverGateway`, `dtCoverSequence`, `dtCoverAddresses`, `dtCoverSenders`.
- Settings read: `enable_test_page` (visibility).

#### Parity mapping
| Function | Matrix |
|---|---|
| Configuration check | TE1 "Config check" |
| Actuator / teach-in test | TE1 "actuator" |
| Bus burst test | TE1 "burst" |
| Cover travel time test | TE1 "cover tests" |
| Log box (live) | TE1 "log" |
| Result views | TE1 "results" |
| Stop button | TE1 "stop" |
| Visibility by `enable_test_page` | §2.2 / §12.3 (not a TE1 column item) |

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

### 3 Simulation (`simulation.js`)

| Property | Value |
|---|---|
| id | `simulation` |
| title / nav label | `Simulation` |
| subtitle | `Gateways and devices without hardware - define values and trigger telegrams` |
| icon / glyph | `mdi:flask-outline` / `⚗` |
| modes | not set, so **expert only** |
| visible | none (always visible in Expert) |
| badge | `String(simulation.device_count)` if greater than 0, else null |
| refreshMs | `20000` |
| isEditing | `!!(state.simulationNewDevice \|\| state.simulationNewGateway \|\| state.simulationTeachIn)` |

#### WS commands
| command | params | purpose |
|---|---|---|
| `eltako/simulator/form` | none | Overview: `gateways[]`, `device_count`, `active`, `paused`, `repeating_count`, `seen_addresses`, `sender_eeps`, `interval_suggestions`, `interval_range`, `platforms` (descriptor), `presets`, `device_presets`, `gateway_types`, `real_gateways`, `hint`. On failure the page shows the "not available" view. |
| `eltako/integration_info` | none | via `loadIntegrationInfo()` |
| `eltako/simulator/preset` | `{with_devices: true}` (starter set) or `{gateway_id}` (+ Examples) | Starter set: 3 gateways with example devices. Or example devices added to one gateway. |
| `eltako/simulator/import` | `{content, dry_run: true}`, then `{content, dry_run: false}` | Imports PCT14 / EODM / Eltako integration export as simulated gateways and devices. Preview first. |
| `eltako/simulator/gateway_add` | `{device_type, name \|\| null, with_devices}` | Creates a simulated gateway |
| `eltako/simulator/gateway_remove` | `{gateway_id}` | Removes a simulated gateway and its simulated devices |
| `eltako/simulator/base_id` | `{gateway_id}` | Simulated gateway emits its base-id info telegram |
| `eltako/simulator/device_add` | `{gateway_id, device:{platform, eep, sender_eep, name, hw_type, address}}` | Adds a virtual device. This also works on a real gateway. |
| `eltako/simulator/device_update` | `{gateway_id, address, device:{interval}}` | Starts or stops periodic sending (0 = off) |
| `eltako/simulator/device_remove` | `{gateway_id, address}` | Deletes a virtual device |
| `eltako/simulator/trigger` | `{gateway_id, address, kind: "state"\|"teach_in"\|"eltako_teach_in", state: {field: value} \| null}` | Sends a telegram. For `kind=state` the typed values are also stored. |
| `eltako/simulator/teach_in` | `{gateway_id, address, sender_id, sender_eep, name}` or `{…, sender_id, remove: true}` | Teaches a sender into, or removes it from, a simulated actuator |
| `eltako/simulator/activate` | `{active: bool}` | Activates or deactivates the whole simulation |

#### Gateway types actually offered
- **Starter set** (`GATEWAY_PRESETS`):
  - `mgw-lan` "Simulated LAN gateway"
  - `enocean-usb300` "Simulated USB300"
  - `fam14` "Simulated FAM14"
- **"+ Add gateway" select**: the presets first, as `{name} ({device_type})`. Then every other value of `GatewayDeviceType`, sorted: `esp2-network-reverse-bridge, esp3-gateway, eul_lan, fam-usb, fgw14usb, ftd14, lan, lan-gw-esp2`. That makes 11 types in total.
- Uncertain: I did not check whether the backend `gateway_add` accepts every type.

#### Sections (render order)
1. **Toolbar** (`renderToolbar`), in order:
   - `Deactivate simulation` / `Activate simulation`. The tooltip explains the effect.
   - `Create starter set`. Tooltip: "Creates a simulated LAN gateway, a USB300 and a FAM14 - each with example devices".
   - `Import configuration…` with hidden file input, `multiple`, accept `.eodm,.xml,.yaml,.yml,.txt`.
   - `+ Add gateway`.
   - Status text `Working…` while busy, otherwise "The telegrams are sent by the backend - this page does not have to stay open."
   - While `simulationBusy`, every toolbar button is disabled.
2. **Intro**: the backend `hint`, plus a count line `{n} simulated gateway(s), {m} device(s)[, {k} sending on their own][, deactivated]`.
3. **Notices**: `simulationMessage` (`settings-ok`) and `simulationError` (`form-error`). They are always rendered, also when the page is in the unavailable or loading state.
4. **Deactivated notice** (if `active === false`): "The simulation is deactivated …", with button `Activate simulation` (`#sim-resume`).
5. **New gateway form** (if open): "Add a simulated gateway".
   - `Gateway type` select.
   - `Name` (placeholder `Simulator`).
   - `With example devices` checkbox, checked by default.
   - Buttons `Create gateway` and `Cancel`.
6. **One card per hosting gateway** (simulated, or real with virtual devices):
   - Head: icon, name, tag `simulated` or `real gateway`, device-type tag, pill `ready` / `not connected` / `not set up`. Buttons: `Send base id` (simulated only), `+ Add device` / `Close form`, `+ Examples`, `Remove gateway` (simulated only, danger).
   - Meta row:
     - `Gateway id`
     - `Base id`
     - `Addresses`: `local (00-00-00-xx), senders 00-00-B0-xx` or `wireless, inside the base id range`
     - `Connection {serial_path}`
     - `Telegrams are injected into this gateway` or `Telegrams are **really transmitted** by this gateway`
   - Add-device form (if open for this gateway).
   - Device table, or empty text "No device yet. **+ Examples** creates one of each kind (…)".
7. **Empty state** (no gateways): "Nothing is simulated yet". Shows the preset cards (name, description, device_type, "– exists already"), the "Example devices per gateway" list, and button `Create starter set` (`#sim-starter-empty`).
8. **Real gateways without virtual devices**: notice "Put a virtual device on a real gateway". One card per free real gateway (name, device_type, base id) with `+ Add device` and its add-device form.
9. Footnote on the two meanings of teach-in (Profile teach-in vs ELTAKO teach-in).
10. Footnote: "A simulated device is not configured yet: press **Search devices** on the device page (or **Search for gateways & devices** on the overview) …"

Unavailable view (`eltako/simulator/form` failed): "The simulation is not available in this Home Assistant", showing the error code, two steps (restart HA, hard reload) and button `Try again`.

#### Device table columns
`Address` (+hw_type) | `Name` | `Kind` (platform, plus "controlled by HA" for actuators) | `EEP` | `Sender` | `Values it reports` | `Sends on its own` | `Last sent` (+ `{n}x`) | actions.

- **Sender** cell:
  - sender_id and sender_eep.
  - Chips for taught-in senders (id, eep, name), each with an `×` button to forget it.
  - `+ teach in` button (actuators only).
  - The inline teach-in form when open.
- **Values it reports**: one text input per field (fields starting with `_` are hidden). Empty text: "This profile carries no values." Below it, the per-row note (ok / warn).
- **Sends on its own**:
  - Number input for the interval in seconds (datalist `sim-interval-list` from `interval_suggestions`).
  - `Start` / `Stop` button.
  - `sending every N s` when running.
  - Changing the interval while it runs applies it directly.
- **Actions**:
  - `Send telegram` (primary).
  - `Profile teach-in[ (KIND)]`, only if `device.teach_in`.
  - `ELTAKO teach-in`, only if `device.eltako_teach_in`. The tooltip shows eep, payload and address.
  - `Delete` (danger).

#### Forms and fields
- **Add device** ("Add a device to {gateway}"):
  - `Kind` (platform select from the descriptor, with platform help).
  - `Device (optional template)`. Value `eep|hw_type|sender_eep`. First option `— none, choose the profile below —`. Picking a template prefills eep, hw_type, sender_eep and name.
  - `Profile (EEP)`, with help: "Only the profiles Home Assistant accepts for this kind are offered …".
  - `Sender profile (how Home Assistant controls it)`, actuators only.
  - `Name`.
  - On **real** gateways only: `Address (optional)`.
    - Bus gateway hint: "The local bus address of the device, e.g. 00-00-00-05."
    - Wireless gateway: the client validates the base-id range base … base+127 and shows the error inline.
  - Buttons `Add device` and `Cancel`.
  - Hint: "Address and sender address are taken from the free range of this gateway - nothing has to be entered." On real gateways: "An empty address is taken from the free range of this gateway."
  - Address validation errors:
    - `'{typed}' is not a valid EnOcean address (e.g. FF-C0-02-01).`
    - `{addr} cannot be transmitted by this gateway: a wireless transceiver only sends addresses of its own base id range, {base} to {base+127}.`
  - If the platform descriptor is missing, the form does not open and this error shows: "The backend did not deliver the device profiles - reload the page (Ctrl/Cmd + Shift + R) and, if it stays, restart Home Assistant."
- **Teach-in form**:
  - Address (placeholder `FF-AA-BB-CC`, datalist `sim-seen-list` of non-simulated recently seen addresses with telegram counts).
  - Sender EEP select (first option: the device's sender_eep, or `profile of Home Assistant`).
  - `name (optional)`.
  - Buttons `Teach in` and `Cancel`.
  - Hint: "Press the button of a real switch once - it then appears in the suggestions of the address field."

#### Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Deactivate simulation` / `Activate simulation` (toolbar) | Toggles `active` | `simulator/activate` | none (disabled while `simulationBusy`) | no |
| `Activate simulation` (`#sim-resume` in notice) | `active: true` | `simulator/activate` | none | no |
| `Create starter set` (toolbar and empty state) | Starter set with devices | `simulator/preset {with_devices:true}` | none | no |
| `Import configuration…` | For each file: dry run first, then `confirm("Import {file} as simulated devices?\n\n- {gw} ({n} device(s))…\n\nWarnings:…")`, then the real import | `simulator/import` | none | **yes (confirm)** |
| `+ Add gateway` | Toggles the new-gateway form | none | none | no |
| `Create gateway` | Creates the gateway | `simulator/gateway_add` | none | no |
| `Cancel` (gateway form) | Closes the form | none | none | no |
| `Send base id` | Base-id telegram | `simulator/base_id` | none | no |
| `+ Add device` / `Close form` | Toggles the add-device form, focuses and scrolls to it | none | none | no |
| `+ Examples` | Adds the example devices to the gateway | `simulator/preset {gateway_id}` | none | no |
| `Remove gateway` | Removes the gateway | `simulator/gateway_remove` | none | **no** |
| `Add device` | Adds the device | `simulator/device_add` | none | no |
| `Cancel` (device form) | Closes the form | none | none | no |
| `+ teach in` | Toggles the inline teach-in form | none | none | no |
| `Teach in` | Teaches in the sender | `simulator/teach_in` | none | no |
| `Cancel` (teach-in form) | Closes the form | none | none | no |
| `×` (sender chip) | Forgets the sender (`remove:true`) | `simulator/teach_in` | none | **no** |
| `Start` / `Stop` (interval) | Sets the interval or 0. Start with an empty interval gives the note "Enter how many seconds should pass between two telegrams." | `simulator/device_update` | none | no |
| interval input (change while running) | Applies the new interval | `simulator/device_update` | none | no |
| `Send telegram` | Trigger `state` with the typed values. Note `Telegram sent: {telegram}` | `simulator/trigger` | none | no |
| `Profile teach-in (KIND)` | Trigger `teach_in`. Note `Profile announced: …` | `simulator/trigger` | none | no |
| `ELTAKO teach-in` | Trigger `eltako_teach_in`. Note `ELTAKO teach-in sent: …` | `simulator/trigger` | none | no |
| `Delete` | Removes the device | `simulator/device_remove` | none | **no** |
| `Try again` | Reloads the form | `simulator/form` | none | no |

Every mutating action goes through `_call`. It sets `simulationBusy`, clears message and error, re-renders, calls the command, writes a success message (exact templates below) or the error, then reloads and renders. Success messages:
- `Created {n} simulated gateway(s) with {m} device(s). Press "Search devices" to take them over into the configuration.`
- `Every gateway of the starter set exists already.`
- `Imported {g} simulated gateway(s) and {d} simulated device(s).`
- `Created simulated {type} with id {id}.`
- `Removed the gateway and {n} simulated device(s). Devices which were already configured stay - remove them on the device page.`
- Activate: `The simulation is active: {g} gateway(s) and {d} device(s) are back in Home Assistant, {r} send on their own.`
- Deactivate: `The simulation is deactivated: {d} device(s) and {g} gateway entry/entries were taken out of Home Assistant. Nothing is lost - {n} device(s) keep their interval.`
- `{sender} controls {address} from now on.` plus " The simulation does not understand that profile yet - …" when `understood === false`.
- `{sender} does not control {address} anymore.`
- `Gateway {id} reported its base id {base_id}: {telegram}`
- `Added {n} example device(s) to gateway {id}.`
- `Added {platform} {address} ({eep}) to gateway {id}.`
- `{address} sends its telegram every {n} s.`
- `{address} does not send on its own anymore.`
- `Removed the simulated device {address}.`

#### Storage / settings
- localStorage / sessionStorage: none.
- ctx.state keys: `simulation`, `simulationUnavailable`, `simulationBusy`, `simulationMessage`, `simulationError`, `simulationNewGateway`, `simulationNewDevice`, `simulationTeachIn`, `simulationNotes` (per row key `"{gwId}|{address}"`), `simulationFocusForm`.
- Settings read: none directly. `loadIntegrationInfo` is called.

#### Parity mapping
| Function | Matrix |
|---|---|
| Simulated gateways (add, remove, list, status pill) | SI1 "Gateways" |
| Add device, device table, + Examples, delete | SI1 "devices", "examples" |
| Value inputs per field | SI1 "values" |
| Send telegram | SI1 "trigger" |
| Interval start/stop | SI1 "interval" |
| Profile teach-in / ELTAKO teach-in / teach a sender into an actuator / forget a sender | SI1 "teach-in" |
| Send base id | SI1 "base id" |
| Virtual devices on real gateways (+ address field with range check) | SI1 "virtual devices on real gateways" |
| Import configuration (dry run and confirm) | SI1 "import" |
| Starter set | SI1 "examples" (partly; the matrix does not name it) |
| Activate / deactivate | SI1 "activate" |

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

### 4 Settings (`settings.js`)

| Property | Value |
|---|---|
| id | `settings` |
| title / nav label | `Settings` |
| subtitle | `General settings of the integration - they override configuration.yaml` |
| icon / glyph | `mdi:cog-outline` / `⚙` |
| modes | not set, so **expert only** |
| visible / badge | none |
| refreshMs | none |
| isEditing | none (not needed: there is no refresh) |

#### WS commands
| command | params | purpose |
|---|---|---|
| `eltako/settings/get` | none | Descriptor: `groups[{id,label,help}]`, `settings[{group,name,type,label,help,options,min,max,locked,restart_required,value,origin,fallback,fallback_origin,default}]`, `read_only{enable_teach_in_buttons}`, `has_yaml_section`, `telegram_logger_name` |
| `eltako/settings/set` | `{settings: {name: value, …ALL settings}}` | Saves overrides. The response has `{form, applied:{telegram_logger_restarted, reloaded_gateways}}`. The backend ignores locked settings. |
| `eltako/settings/reset` | `{names:[…]}` | Removes overrides. The value falls back to yaml or the default. The response has `{form, reset:[names]}`. |
| `eltako/integration_info` | none | Called after load, save and reset, so the nav (e.g. Tests visibility) and the header re-render live |

#### Groups and keys (backend descriptor @HEAD, render order)
1. `general` "General": `fast_status_change` (boolean), `show_dev_id_in_dev_name` (boolean)
2. `plug_and_play` "Plug & Play": `plug_and_play` (boolean), `plug_and_play_interval` (number 0–10080, label `Check every (minutes)`)
3. `web_ui` "Web UI": `enable_frontend` (boolean, **locked**, restart_required), `show_panel_in_sidebar` (boolean), `enable_test_page` (boolean)
4. `telegram_log` "Telegram recording":
   - `log_enocean_telegrams`
   - `telegram_log_filename` (text)
   - `telegram_log_format` (select jsonl/csv)
   - `telegram_log_max_file_size_mb` (0.1–1024)
   - `telegram_log_rotate_days` (0–3650)
   - `telegram_log_backup_count` (0–100)
   - `telegram_log_include_polling`
   - `telegram_log_decode_eep`
   - `telegram_log_buffer_size` (0–100000)
5. `timeseries` "Timeseries export (Grafana)":
   - `timeseries_enabled`
   - `timeseries_url`
   - `timeseries_token` (**type text, not masked**)
   - `timeseries_org`
   - `timeseries_bucket`
   - `timeseries_measurement`
   - `grafana_url`
   - `grafana_token` (**type text, not masked**)
6. `log_levels` "Log levels":
   - `log_level` (select `inherit, debug, info, warning, error`)
   - `log_level_incoming`, `log_level_outgoing`, `log_level_unknown_devices`, `log_level_bus_messages`, `log_level_polling`, `log_level_decode_errors` (all from `LOG_LEVEL_OPTIONS`)
   - The group help also shows `Logger: <code>{telegram_logger_name || "eltako.telegrams"}</code>`.
- Read only: `enable_teach_in_buttons`, shown as text.

#### Sections (render order)
1. **Head**:
   - "**These values are live.** Changing them here stores an override which wins over `configuration.yaml`, so the integration can be configured without writing yaml."
   - When there is no yaml section: "Your configuration.yaml has no `general_settings` section - everything below comes from the defaults."
   - Legend tags `web ui` overrides / `yaml` from configuration.yaml / `default`.
2. **One `form-card` per group** (`#settings-form`):
   - `<h3>` label and group help.
   - `form-grid` from `renderFields` (lib/form.js).
   - Per field, the help is the descriptor help plus an origin sentence. The origin sentence is one of:
     - "Overridden here. Without it: {fallback} ({fallback_origin})."
     - "Currently from configuration.yaml."
     - "Currently the default value."
   - Then "Takes effect after a restart of Home Assistant." if restart_required and not locked.
   - If the group has overrides: an "origins" list with one row per overridden setting: tag `web ui`, label, button `reset`.
3. Error (`form-error`) and success message (`settings-ok`).
4. **Form actions**:
   - `Save settings` (primary).
   - `Reset all {n} override(s)`. Shown only if overrides exist; locked settings are excluded from the count.
   - Text "Read only: teach-in buttons = {yes|no|not set} (derived at runtime)".
5. **Footnote**: "Changes are applied immediately: the telegram logger is restarted and the gateways are reloaded. Settings marked accordingly need a restart of Home Assistant."

Fallback: if the descriptor has no groups, everything is rendered under one group "Settings". Loading text: `Loading settings…`.

#### Locked fields
`setting.locked === true` gives `disabled: true`. lib/form.js then renders the field greyed with 🔒 (`&#128274;`, title `Cannot be changed here`). The value is still sent on save; the backend skips locked names. Locked settings get no reset button and are not counted in "Reset all". Only `enable_frontend` is locked.

#### Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| `Save settings` | Reads **all** fields of all groups (one global save, not per group). Booleans are sent explicitly; an emptied text field sends `""`; anything missing sends the current value. Success: `Saved. Telegram logger restarted: {yes\|no}, gateways reloaded: {n}.`, then integration info reloads and the nav re-renders. Error: lastError or `Could not save the settings.` | `settings/set` | none | no |
| `reset` (per overridden field, `data-reset`) | Removes that one override. Message `Reset {names} to the configuration.yaml/default value.` | `settings/reset {names:[name]}` | none | no |
| `Reset all {n} override(s)` | Removes all non-locked overrides. Message `Reset {n} override(s).` | `settings/reset {names}` | none | **no** |

#### Storage / settings
- localStorage / sessionStorage: none.
- ctx.state keys: `settingsForm`, `settingsError`, `settingsMessage`.
- Settings read: all of them (from the descriptor).

#### Parity mapping
| Function | Matrix |
|---|---|
| Groups rendered from the backend descriptor | SE1 "Groups from descriptor" |
| Locked field (disabled + 🔒) | SE1 "locked" |
| Per-field reset, Reset all | SE1 "reset" |
| Save settings | SE1 "save" |
| Live apply (integration info reload, logger restart, gateway reload, message) | SE1 "live apply" |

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

### 5 Help (`help.js`)

| Property | Value |
|---|---|
| id | `help` |
| title / nav label | `Help` |
| subtitle | `Documentation, tutorials and everything this integration supports` |
| icon / glyph | `mdi:help-circle-outline` / `?` |
| modes | `["user", "expert"]` |
| visible / badge | none |
| refreshMs | none |
| isEditing | none |

#### WS commands
| command | params | purpose |
|---|---|---|
| `eltako/help/catalog` | none | `summary{device_count,bus_device_count,eep_count,entity_eep_count,gateway_count,platform_count,document_count}`, `documentation[{title,path,url}]`, `links[]`, `gateways[]`, `platforms[]`, `devices[]`, `eeps[]`, `repository` |

#### Sections (render order)
1. **Cards**:
   - `Devices` (sub `{n} of them on the RS485 bus`)
   - `EEP profiles` (sub `{n} can become an entity`)
   - `Gateways`
   - `Platforms`
   - `Documents`
2. Notice **"This page is generated"**: the tables are compiled from the code (device catalog, platform schemas, `eltakobus` profile registry, `docs` directory).
3. **Contents** (`#help-contents`): an ordered TOC of 7 anchors, using `data-help-anchor` with smooth scroll:
   - `Panel pages`
   - `Documentation and tutorials`
   - `External links`
   - `Supported gateways`
   - `Supported platforms`
   - `Supported devices`
   - `EEP profiles`
4. **Panel pages** (`#help-pages`):
   - Hint about standalone pages (`python -m eltako_standalone serve`).
   - `PAGE_GUIDE` cards, each with icon, title link `#/{id}`, text, `Open page` link, and doc links resolved against `catalog.documentation`.
   - Ids in order: home "Simple view", overview, control*, devices, configurations*, telegrams, radio "Radio", reception, statistics, logs, tests, simulation, settings, about. (* standaloneOnly, shown only if `window.eltakoStandalone`.)
   - **There is no card for `help` itself.** The Tests card is shown even if `enable_test_page` is off.
5. **Documentation and tutorials** (`#help-documents`):
   - Link grid of the docs (title + path).
   - If there are no docs: "The `docs` directory is not part of this installation. The documentation is in the repository." with a link to `{repository}/tree/main/docs`.
6. **Links** (`#help-links`; the TOC calls it "External links"):
   - The backend `EXTERNAL_LINKS`: `Repository`, `Community forum`, `ELTAKO PCT14`, `EnOcean Device Manager`, `EnOcean Alliance - EEP specification`, `ELTAKO product catalog`.
   - Each has icon, title and description, `target=_blank`.
7. **Supported gateways** table: `Type | Hardware | Brand | Protocol | Connection (chips RS485 bus/network/radio) | docs link`.
8. **Supported platforms** table: `Platform | Device EEPs | Sender EEPs` ("receive only" when none).
9. **Supported devices** (`#help-devices`):
   - Search input `#help-filter`, placeholder `Filter devices and EEPs…`. Help: "Matches the device name, its description, brand and EEP."
   - Table: `Device | Brand | Description | Profiles (eep → platform chips) | Addresses | Mounting (RS485 bus / radio)`.
10. **EEP profiles** table: `EEP (+ "not decodable by the installed eltakobus") | Description | Platforms ("recording and analysis only") | Usable as sender | Devices`.
    - The **same filter** applies to both the devices and the EEP tables.

Empty texts: `No gateway types.`, `No platforms.`, `No device matches the filter.`, `No EEP matches the filter.`, `Loading the catalog…`.

#### Buttons & actions
| label (exact) | what it does | ws command | data-busy-block | confirm? |
|---|---|---|---|---|
| TOC links (`data-help-anchor`) | `scrollIntoView({behavior:"smooth"})`, with preventDefault | none | none | no |
| `Open page` / page title links | `#/{id}` navigation | none | none | no |
| Filter input | `state.helpFilter`, `requestContentRender(true)`, keeps focus and caret | none | none | no |
| External, doc and gateway docs links | open in a new tab | none | none | no |

#### Storage / settings
- localStorage / sessionStorage: none.
- ctx.state: `helpCatalog`, `helpFilter`.
- `window.eltakoStandalone` is read to decide which page cards to show.
- Settings: none.

#### Parity mapping
| Function | Matrix |
|---|---|
| Gateways, platforms, devices and EEP tables | HE1 "Catalog tables" |
| Documentation list | HE1 "docs" |
| Filter | HE1 "search" |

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

### 6 About (`about.js`)

| Property | Value |
|---|---|
| id | `about` |
| title / nav label | `About` |
| subtitle | `Information about the Home Assistant ELTAKO integration` |
| icon / glyph | `mdi:information-outline` / `ℹ` |
| modes | `["user", "expert"]` |
| visible / badge | none |
| refreshMs | none |
| isEditing | none |

#### WS commands
| command | params | purpose |
|---|---|---|
| `eltako/integration_info` (`ctx.loadIntegrationInfo()`) | none | `name, version, prerelease, issue_tracker, home_assistant_version, gateways[], entities{device_count, entity_count, count_by_platform}, iot_class, requirements[], general_settings{}` |
| `eltako/telegram_log/info` (`ctx.loadLogInfo()`) | none | Loaded in parallel, but **not used by `render`** (uncertain why; maybe a leftover, or used for the shell status line) |

#### Sections (render order)
1. Notice (warn) **"Community variant"**: "This is a community-maintained open source project (MIT license) and NOT an official product of ELTAKO GmbH. … Please report problems in the issue tracker of the project, not to the ELTAKO support."
2. **Pre-release notice** (if `info.prerelease`):
   - Heading "This is a pre-release – version {version}".
   - Explains rc and beta, that HACS shows it only when "show beta versions" is on, and how to go back.
   - Links to the issue tracker.
3. Notice **"{name || ELTAKO} — EnOcean / ELTAKO Baureihe 14 for Home Assistant"** with a short description.
4. **Cards**:
   - `Integration version` (mono, + `pre-release` tag)
   - `Home Assistant` (version)
   - `Gateways` (count)
   - `Devices`
   - `Entities`
   - `IoT class`
5. **`<h2>Features</h2>`**:
   - Intro "{34} features in {6} areas. Optional ones show whether they are switched on here – they are turned on and off on the settings page."
   - Feature cards per `FEATURE_GROUPS`. Group heading links to `DOCS_URL/{doc}` where set. Item titles link to their doc.
   - The `on`/`off` pill appears for items with `setting`. Title tooltip: `General setting '{name}'`.
   - Footnote linking to the help page and to `{REPOSITORY_URL}/blob/main/changes.md` ("change log").
   - Groups and item counts:
     - "Gateways and connection" (7)
     - "Devices and entities" (6)
     - "Insight into the RS485 bus" (5)
     - "Telegram analysis" (5)
     - "Automations" (4)
     - "Operation and development" (7)
   - Settings with live state: `plug_and_play`, `enable_teach_in_buttons`, `log_enocean_telegrams`, `timeseries_enabled`, `enable_test_page`.
6. **`<h2>Where to go from here</h2>`** links:
   - `#/help` "Help – documentation, tutorials and every supported device, EEP and gateway"
   - `#/settings` "Settings – configure the integration without writing yaml"
   - `Repository` (`https://github.com/grimmpp/home-assistant-eltako`)
   - `Report an issue` (only if `info.issue_tracker`)
7. **`<h2>Platforms</h2>`**: chips with counts for light, switch, cover, climate, sensor, binary_sensor, button, select (`count_by_platform`).
8. **`<h2>Dependencies</h2>`**: chips of `info.requirements`. Footnote "The web ui is part of this integration – no additional package is needed."

#### Buttons & actions
Links only. There are no buttons, no WS mutations, no confirms and no busy-block.

Note that in **Simple** mode the `#/settings` link points to an expert-only page. Per §2.2, a hash wins over the stored mode, so it still opens. Uncertain whether the mode switches.

#### Storage / settings
- localStorage / sessionStorage: none.
- Settings read (from `integrationInfo.general_settings`): `plug_and_play`, `enable_teach_in_buttons`, `log_enocean_telegrams`, `timeseries_enabled`, `enable_test_page`.
- Contract test `tests/test_frontend_about_features.py` requires:
  - at least 5 groups and at least 25 items
  - doc links pointing to existing files
  - feature settings that exist as general settings
  - `<h2>Features</h2>`, `_renderFeatures` and `ABOUT_STYLES` present in about.js

#### Parity mapping
| Function | Matrix |
|---|---|
| Integration version / HA version cards | A1 "Versions" |
| Feature list with live setting pills | A1 "features with live setting state" |
| Dependencies chips | A1 "dependencies" |
| **Gateway types** | A1 claims it, but **About has no gateway-type list**. Only a "Gateways" count card, plus feature text naming the gateway models. The gateway-type table is on **Help** ("Supported gateways"). |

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

### 7 SPEC vs CODE discrepancies

These are places where spec.md describes "today" (v2.2.4) differently from what the code at HEAD does.

#### §3 matrix / §12.1 Logs
1. **Logs "pause" and "copy" do not exist.** §12.1 says "level filter, text search, pause, copy, download". The v2.2.4 page has: Log level select, Show filter, search, `download`, `clear buffer`, and implicit tail-follow (sticky bottom). There is no pause button (it refreshes every 4 s; scrolling up only stops auto-scroll) and no copy button. A "Copy" button exists on the **Tests** page log, not on Logs. Note that L1 in the matrix correctly lists clear and tail-follow, which §12.1 omits.
2. **Source of the lines.** §12.1 says "live HA log lines filtered to `custom_components.eltako`". The page actually reads an in-memory ring buffer (2000 records) of the Python logger **`eltako`** (and children such as `eltako.telegrams` and `eltako.device_tests`). It does not read the HA log and does not use the `custom_components.eltako` logger name. Only records since the HA start are there, and older ones drop out (the "dropped" hint).
3. **Where the log level is changed.** §12.1 says "Log levels are still changed in Settings → Log levels". In v2.2.4 the Logs page **itself** has a `Log level` select that changes and persists the integration level (`eltako/logs/level`, stored as setting `log_level`). Settings → Log levels holds the same `log_level` plus the six per-category telegram levels. The proposed "Change log level" deep link would be in addition to an existing in-page control, which must stay.
4. **Show-filter levels.** The page filter has only `everything` / `info and worse` / `warnings and worse` / `errors only`. There is no debug-only option and no critical-only option.

#### §12.2 Tests
5. **The test list in the spec is fictional.** §12.2 lists "gateway connection, bus scan, teach-in, switching round trip, cover run, climate setpoint, telegram decode". v2.2.4 has exactly **four** tests:
   - `config` "Configuration check"
   - `actuator` "Actuator / teach-in test" (this one covers "teach-in" and "switching round trip")
   - `burst` "Bus burst test"
   - `cover` "Cover travel time test"
   There is no gateway-connection, bus-scan, climate-setpoint or telegram-decode test.
6. **Per-test status, duration and log do not exist.** There is no per-test status (idle/running/passed/failed/skipped) and no per-test duration column. There is one page-wide "Test state" card, **one shared** log box and **one** result section for the last test. Durations appear only inside the result tables (answer time, reaction, measured, reported).
7. **There is no "Run all".** Each test has its own start button: `Check configuration`, `Start actuator test`, `Start burst test`, `Start cover test`. Only one test runs at a time.
8. **Stop does not go through the activity banner.** Stop is an in-page `Stop` button calling **`eltako/device_tests/stop`**, not `eltako/bus/cancel`. The tests do not register as activity jobs and the page uses no `data-busy-block`. The busy relation is the reverse: the backend **refuses to start** a test while a gateway bus is busy (`_check_bus_is_free`), and the start buttons are disabled only while a test runs. §12.3 "Busy lock blocks parallel bus actions" is therefore new behaviour, not parity.
9. **Visibility default.** The page is hidden only when `enable_test_page` is `false`/`"False"`; missing means visible. That matches "visible only when enable_test_page is on" only if the default is on.
10. **The backend help text is stale.** The help text of `enable_test_page` in `general_settings.py` says it "runs the test suites of the project (integration, standalone runtime, EnOcean Device Manager) … the suites run in the standalone runtime". That is no longer what the page does (device tests against hardware, available in HA). This is likely where the spec's "test suites" wording came from. The text should be corrected.
11. The page also has `Copy` / `Clear view` for the log and a live websocket subscription (`eltako/device_tests/subscribe`). The spec does not mention either.

#### §13 Simulation
12. **Gateway types.** §13 says "create simulated gateways (FAM14, FGW14-USB, USB300, MGW-LAN)".
    - The v2.2.4 starter set is **MGW-LAN (`mgw-lan`), USB300 (`enocean-usb300`) and FAM14 (`fam14`)**. There is no FGW14-USB.
    - The "+ Add gateway" select offers the 3 presets plus **all** other `GatewayDeviceType` values (`esp2-network-reverse-bridge, esp3-gateway, eul_lan, fam-usb, fgw14usb, ftd14, lan, lan-gw-esp2`), so 11 in total. FGW14-USB is available there, along with FAM-USB, FTD14, ESP3, EUL-LAN, LAN-ESP2 and the reverse bridge.
    - I did not check whether the backend accepts all of them.
13. **The "SIM" chip.** §13 Safety says tx telegrams carry an "SIM" chip everywhere. On the simulation page the tag text is `simulated` (`tag simulated`), and real hosting gateways show `real gateway`. Telegrams-page marking is outside this inventory.
14. **SI-c presets and SI-a are partly already there.** The *starter set* and *+ Examples* (one of each kind: light, dimmer, cover, climate, temperature/humidity, motion, 4-way rocker, window contact) already exist. Profile teach-in and ELTAKO teach-in per device also exist. Per-device one-click value presets (dim 50 %, cover up/down, etc.) do **not** exist; values are typed into free-text inputs.
15. **SI-b typed fields.** Today the value inputs are plain `type="text"` inputs per field name. There is no range check and no frame preview. The frame hex is shown only after sending, in the row note.
16. **No confirms on destructive simulation actions.** `Remove gateway`, `Delete` (device), `×` (forget sender) and `Deactivate simulation` run without a confirm. Only Import has a `confirm()`. The spec does not mention this. Any redesign that adds confirms is a change, not parity.
17. The matrix row SI1 does not mention the **unavailable view**, the **badge** (device count), the **teach-a-sender-into-a-simulated-actuator** form with seen-address suggestions, or **forget sender**. All exist.

#### §14 Settings
18. **There is no "Restore defaults" per group.** §14.1 says "Save per group, 'Restore defaults' per group". v2.2.4 has:
    - **One global** `Save settings` button, which sends all settings of all groups at once.
    - A per-**field** `reset` button, shown only for fields overridden in the web UI, listed under each group.
    - A global `Reset all {n} override(s)`.
    Reset does **not** restore defaults. It removes the web-UI override, so the value falls back to **configuration.yaml or the default** (message "Reset … to the configuration.yaml/default value.").
19. **Tokens are not masked.** §14.1 says "token masked". `timeseries_token` and `grafana_token` are descriptor `type: 'text'` and render as plain text inputs showing their value. I found no masking in `settings.js` or `lib/form.js`, and none found in the backend `ws_settings_get` (grep for token/mask showed nothing).
20. **"Live apply" detail.** A save restarts the telegram logger and **reloads the gateways** (the message reports both). A `log_level` change from the Logs page skips the gateway reload. The spec does not state this difference.
21. §14.1 lists the groups correctly. It omits the origin model (ui/yaml/default, fallback text), the read-only `enable_teach_in_buttons`, the locked `enable_frontend`, and the restart markers. All of these exist.

#### §15 Help / About
22. **About "licence, credits, links (GitHub, issues, docs), Eltako logo".**
    - Licence: present only as the text "(MIT license)" inside the Community-variant notice. There is no licence section or link.
    - Credits: **none**.
    - Links: `Repository` (GitHub) and `Report an issue` (only if `issue_tracker`) are present. There is **no direct "docs" link** in "Where to go from here"; docs are reached through feature-group and item doc links, the Help link and the change log link.
    - Eltako logo: **not on the About page**. The logo is in the shell header (`img/eltako-logo.svg`/png), not in about.js.
    - Prerelease tag: present (card tag + notice).
    - Frontend and backend versions side by side: not present today. Only the integration version and the HA version are shown.
23. **A1 "gateway types" is not on About.** About shows a gateway **count** card. The gateway-type table ("Supported gateways") is on **Help**. A1's "gateway types" would map to HE1 or Help.
24. A1 "dependencies": present (`info.requirements` chips). About also has **Platforms with entity counts**, IoT class and the HA version, which A1 does not mention.
25. **Help "Keep all existing content"**: content that HE1 ("Catalog tables + docs, search") does not list:
    - the Panel pages guide
    - the External links grid
    - summary cards
    - the TOC anchors
    - the "generated" notice
    The help page has no card for `help` itself and none for any `buttons` page. §15's new anchors must be added to `PAGE_GUIDE` and the TOC.
26. Help's page guide calls the radio page **"Radio"** ("Compare reception of the same radio telegram across gateways…"). §10.1 says the nav label is "Radio reception", formerly "Radio coverage". The help card title is a third variant.

#### §2 shell (as it touches these pages)
27. Logs, Tests, Simulation and **Settings** have no `modes`, so they are **expert-only**. §2.2 Simple mode lists "My devices, Control, Help, About" and §2.3 puts Settings under SYSTEM in Expert, which is consistent. But About's "Settings" link and the Feature intro link (`#/settings`) point Simple-mode users to an expert-only page. That is today's behaviour; the spec does not mention it.
28. None of these six pages uses `data-busy-block`. The §2.5 busy-lock contract does not apply to them today. That includes Tests, despite §12.3.


---

# Part 6 – Backend: websocket commands, settings, time series, locks

## Inventory 6: Backend (websocket API, settings, time series, locks, errors, simulator, tests)

Repo: `<repo>/`, branch `version2.2`. HEAD = `v2.2.12` (`6b23cca`), baseline `v2.2.4`.
Unless a line says otherwise, everything below describes **HEAD (committed code)**. Working-tree differences are in section 1.3 and section 2.
All paths are relative to `custom_components/eltako/` unless they start with `eltako_standalone/` or `tests/`.
Line numbers point to the `@websocket_api.websocket_command(` line. `@websocket_api.require_admin` sits on the line directly above it when present.

Legend for the table:
- **Bus/serial**: `—` = no hardware I/O. `TX` = puts a telegram on a gateway (serial/TCP). `BUS-LOCK` = takes the exclusive RS485 bus lock (`gateway.try_acquire_bus(reason)`). `RELOAD` = reloads or creates gateway config entries, which closes and reopens serial ports. `PORT-OPEN` = opens serial ports to probe them. `HTTP` = outbound HTTP request.
- **Lock / token**: the job the command creates in `eltako/activity`, with its `blocks` tokens. `checks busy` means the handler refuses up front if `gateway.is_bus_busy`.
- **Admin**: `require_admin` decorator present. In standalone the shim makes `require_admin` a no-op (`eltako_standalone/hass_shim/.../websocket_api/__init__.py:50`, comment "standalone runs locally as admin").

### 1. Websocket commands

Registration: `core/integration.py:263-277` calls `register_websockets` (core/websocket.py:25) and one `register_websocket_commands` per module. Some modules register themselves during their own setup: bus_members `:625`, device_activity `:88`, enocean_logger `:595` and `:1593` (registered even when recording is disabled, "so that the web ui can display a hint"), plug_and_play `:1412`. sender_gateway is registered from inside `device_config.register_websocket_commands` (`config/device_config.py:948`). `eltako/onboarding/consume` is registered **only** while the onboarding is pending (`core/onboarding.py:61`).

Counts: **77** commands registered by the integration (in HA and in standalone). **14** more registered only by the standalone runtime (`eltako_standalone/runtime.py:152-154`). **2** more defined but never registered (`eltako_standalone/test_runner.py`: `eltako/tests/suites` and `eltako/tests/run`; `register_websocket_commands` there has no caller).

#### 1.1 Table (HEAD, sorted by name)

| Command | File:line | Request (besides `type`) | Response (top-level keys; list item keys) | Bus/serial | Lock / token | dry_run | Admin |
|---|---|---|---|---|---|---|---|
| `eltako/activity` | core/websocket.py:553 | – | `{busy, jobs:[…]}`. A detection job has `kind:'detection', step, stage, started_at, added, blocks:['detection','bus']`. A bus job has `kind:'bus', gateway_id, gateway_name, reason, progress, started_at, blocks:['bus','gateway:<id>']` | — (reads state only, "no io and no locks") | reads locks | no | yes |
| `eltako/bridge/list` | tools/serial_bridge.py:559 | – | `{bridges: bridge_status()}` | — | — | no | yes |
| `eltako/bridge/start` | tools/serial_bridge.py:565 | `role` req `'publish'\|'attach'`; `device` str opt; `baud_rate` int opt; `host` str opt; `port` int opt (default `DEFAULT_TCP_PORT`); `link` str opt (default `DEFAULT_PTY_LINK`) | result of `start_bridge()` (keys not traced) | opens the serial port / pty / TCP | — | no | yes |
| `eltako/bridge/stop` | tools/serial_bridge.py:587 | `name` str req | result of `stop_bridge()` | closes the bridge | — | no | yes |
| `eltako/bus/cancel` | observation/bus_members.py:840 | `gateway_id` opt (int or None; left out = every bus) | `{gateways:[{gateway_id, was_busy, reason, released, messages_waiting}], cancelled:[the entries with was_busy]}`; on an exception the item is `{gateway_id, was_busy:None, error, released:False}` | releases the bus lock | sets the cancel flag and force-releases (`gateway.cancel_bus_operation`, core/gateway.py:519) | no | yes |
| `eltako/bus/delete_memory_line` | observation/bus_members.py:1633 | `gateway_id` int req; `bus_address` int req; `memory_line` int req; `sensor_id` opt str/None (safety check) | `{deleted:True, sensor_id, bus_address, …}`. Errors via send_error: `no_answer`, `line_changed`, `write_failed`, `bus_busy` | BUS-LOCK, memory write | reason `"deleting a memory line"`; checks busy | no (`sensor_id` is a guard, not a dry run) | yes |
| `eltako/bus/members` | observation/bus_members.py:703 | – | `{members:[…], scans_running:{gw:bool}, busy_with:{gw:reason}, scan_progress:{gw:…}, teach_in_progress:{gw:…}, programmed:{gw:…}, hint}`. A member item has `gateway_id, bus_address, polled_count, answer_count, first_seen, last_seen, model, device_class, model_candidates, size, memory_size, is_fam, external_address` (+ `scanned_at`, `taught_in`, `memory_rows_read` … when restored), plus `local_address, configured, configured_name, configured_platform, configured_eep, description, suggested_eep, suggested_sender_eep, suggested_platform, pct14_function_group, pct14_key_function, ha_device_id, channel_count?, parent_bus_address` | — (passive, "no bus lock and no active scan needed") | — | no | yes |
| `eltako/bus/program_gateway` | observation/bus_members.py:1598 | `gateway_id` int req (FAM14); `target_gateway_id` int req | `{results, base_id, target_gateway_id, target_gateway_name}` | BUS-LOCK, memory writes | reason `"programming the senders of '<name>'"` | no | yes |
| `eltako/bus/read_memory` | observation/bus_members.py:749 | `gateway_id` int req | `{started:True}` or `{started:False, reason:'already_running', busy_with}` (busy is a **result**, not an error) | BUS-LOCK (scan runs in its own thread; up to 600 s; may reload the gateway config entry afterwards) | reason `"bus scan"`; checks busy | no | yes |
| `eltako/bus/teach_in_senders` | observation/bus_members.py:1570 | `gateway_id` int req; `address` str opt | `{results:[…]}` (when the lock is lost in a race: `[{status:'busy', message}]` inside results) | BUS-LOCK, memory writes | reason `"teaching in the senders"`; checks busy (`bus_busy` error) | no | yes |
| `eltako/config/export` | config/config_import.py:868 | – | `{filename:'eltako-backup.yaml', content}` | — | — | no | yes |
| `eltako/config/import` | config/config_import.py:852 | `content` str req; `dry_run` bool opt, **default True** | dry run: `{format, dry_run:True, gateways:[{device_type, base_id, name, serial_path, already_configured, device_count, devices_by_platform, …}], warnings, unknown_count}`. Applied: `{format, dry_run:False, created_gateways, created_devices, skipped_gateways, skipped_devices, warnings, imported_unknown}` | RELOAD when applied (creates config entries) | — | **yes** | yes |
| `eltako/config/remove_all` | config/config_import.py:876 | – | `{removed_devices, removed_gateways, yaml_untouched:True}` | RELOAD (removes config entries) | — | no | yes |
| `eltako/configured_gateways` | core/websocket.py:210 | schema `{'type':…, 'required': []}` (legacy dict form) | **list** of `{name, id, type, config_entry_id, unique_id, baud_rate, serial_path, base_id, model, auto_reconnect, message_delay, reconnect_timeout, bus_gateway_id, native_protocol, connected, ha_device_id, simulated}` | — | — | no | **no** |
| `eltako/device_tests/info` | tools/device_tests.py:897 | – | `_info()`: keys seen include `running, test, log, result, tests, gateways, actuators, covers, default_sequence, device_type` (some may be nested) | — | — | no | **no** |
| `eltako/device_tests/start` | tools/device_tests.py:902 | `test` str req; `params` dict opt | `{started:True}` | TX (burst / cover tests send telegrams) | own manager; does **not** use the bus lock (not verified in depth) | no | **no** |
| `eltako/device_tests/stop` | tools/device_tests.py:916 | – | `{stopped:True}` | — | — | no | **no** |
| `eltako/device_tests/subscribe` | tools/device_tests.py:922 | – | `result null`, then event messages | — | — | no | **no** |
| `eltako/devices/activity` | observation/device_activity.py:251 | – | `{activity:[…], session_started}` | — | — | no | yes |
| `eltako/devices/activity_clear` | observation/device_activity.py:262 | – | `{cleared: bool}` | — | — | no | yes |
| `eltako/devices/add` | config/device_config.py:1101 | `gateway_id` int req; `platform` str req; `device` dict req | `{device}` | RELOAD (not verified; the config entry is updated) | — | no | yes |
| `eltako/devices/add_unknown` | config/device_config.py:1122 | `device` dict req | `{device, entity_created:False}` | — | — | no | yes |
| `eltako/devices/form` | config/device_config.py:983 | – | `{platforms:[{…fields, device_types}], areas, gateways:[{id, name, base_id, config_entry_id}]}` | — | — | no | yes |
| `eltako/devices/list` | config/device_config.py:1094 | – | `{devices:[…]}`. An item has `gateway_id, gateway_name, gateway_set_up, simulated, config_entry_id, platform, source, editable, address, external_address, activity, sender_activity, ha_device_id, entity_ids, name, eep, gfvs_eep, area, sender, sender_taught_in, config` | — | — | no | yes |
| `eltako/devices/remove` | config/device_config.py:1160 | `gateway_id` int req; `platform` str req; `address` str req | `{removed:True, devices:[…]}` | — | — | no | yes |
| `eltako/devices/remove_all` | config/device_config.py:1184 | `gateway_id` int opt | `{removed, devices}` (the `devices` from the helper are overwritten by the `_describe_devices` list) | — | — | no | yes |
| `eltako/devices/sender_gateway` | config/sender_gateway.py:443 | `target_gateway_id` int req; `gateway_id` int opt (left out = every bus); `address` str opt; `program` bool opt, default True | per bus: `{target_gateway_id, target_gateway_name, base_id, buses:[answer], updated:int, failed:int}`; with no `gateway_id`: the same keys from `async_assign_default_gateway` | BUS-LOCK when `program` (memory writes), or TX (radio teach-in) | reason `"programming the senders of '<name>'"`; checks busy (`bus_busy`) | `program:false` = "stores the addresses without touching the bus" (similar to a dry run, but it does persist) | yes |
| `eltako/devices/teach_in` | config/device_config.py:1002 | `gateway_id` int req; `address` str req | bus device: `{kind:'bus_memory', sender_id, results}`. Radio: `{kind:'telegram', sender_id, eep, results:[{role, sender_id, eep, teach_in_eep, result, telegram}]}` (`telegram` = `str(telegram)`, **not** hex) | bus: BUS-LOCK (via `async_teach_in_senders`); radio: TX | bus: reason `"teaching in the senders"`; no up-front busy check | no | yes |
| `eltako/devices/update` | config/device_config.py:1138 | `gateway_id` int req; `platform` str req; `address` str req; `device` dict req | `{device}` | — / RELOAD (not verified) | — | no | yes |
| `eltako/frontend/version` | core/websocket.py:189 | – | `{version}` (newest mtime_ns of the frontend files) | — | — | no | yes |
| `eltako/gateways/add` | config/gateway_config.py:583 | `gateway` dict req | `{gateway:{k:str}, config_entry_created, flow_result, reason}` | RELOAD (starts a config flow, which opens the port) | — | no | yes |
| `eltako/gateways/form` | config/gateway_config.py:575 | – | `{gateways:[{id, name, device_type, base_id, configured_base_id, base_id_inherited, base_id_source_id, serial_path, address, port, auto_reconnect, message_delay, reconnect_timeout, bus_gateway_id, source, simulated, editable, description, …}], bus_gateways, types, next_free_id, ports:[{device, name, free, by_id, suggested_device_types}], default_base_id, editable_fields, hint}` | — (port enumeration in the executor) | — | no | yes |
| `eltako/gateways/remove` | config/gateway_config.py:638 | `gateway_id` int req | `{removed, removed_config_entries}` | RELOAD | — | no | yes |
| `eltako/gateways/repair` | config/gateway_config.py:662 | `gateway_id` int req | `{repaired, flow_result?, reason}` (`reason` can be `'unknown_gateway'` or `'already_set_up'`, returned as a **result**) | RELOAD | — | no | yes |
| `eltako/gateways/scan` | tools/gateway_scan.py:422 | – | `{ports:[…+used_by, free], gateways_without_port, device_types, hint}` | — (enumerates ports, does not open them as far as I traced) | — | no | yes |
| `eltako/gateways/update` | config/gateway_config.py:614 | `gateway_id` int req; `gateway` dict req | `{gateway, reloaded_bus_transports, **applied}` | RELOAD | — | no | yes |
| `eltako/grafana/sync` | observation/enocean_logger.py:1629 | – | `{success, grafana_url, grafana_version, datasource_uid, folder, dashboards:[{title, uid, success, url, message}], error, available:[{file, uid, title, panels}]}`. Early failure: `{success:False, error, dashboards:[]}` | HTTP to Grafana | — | no | yes |
| `eltako/help/catalog` | core/websocket.py:475 | – | `build_catalog()`: `summary, devices, eeps, gateways, platforms, documentation, links, repository, …counts` | — | — | no | yes |
| `eltako/info` | core/websocket.py:160 | schema `{'type':…, 'required': []}` | manifest.json contents | — | — | no | **no** |
| `eltako/integration_info` | core/websocket.py:561 | – | `{domain, name, version, prerelease, documentation, issue_tracker, codeowners, iot_class, requirements, home_assistant_version, general_settings:{…all values incl. tokens}, telegram_logging_enabled, gateways:[as configured_gateways], gateways_not_set_up, entities:{entity_count, device_count, count_by_platform, areas}}` | — | — | no | yes |
| `eltako/logs/clear` | observation/integration_log.py:275 | – | `{cleared:True}` | — | — | no | yes |
| `eltako/logs/level` | observation/integration_log.py:250 | `level` req, `vol.In(LOG_LEVELS)` = `['inherit','debug','info','warning','error']` | `{level, effective, options}` | — (deliberately **no** reload) | — | no | yes |
| `eltako/logs/recent` | observation/integration_log.py:237 | `limit` opt int 1..BUFFER_SIZE (default 300); `level` opt str/None; `search` opt str/None | `{entries, total, dropped, buffer_size, now, …}` | — | — | no | yes |
| `eltako/onboarding/consume` | core/onboarding.py:124 | – | `{open, url}` | — | — | no | yes (conditionally registered) |
| `eltako/plug_and_play/cancel` | tools/plug_and_play.py:1522 | – | `{cancelled:True, bus_operations:[…cancel results], status}` or `{cancelled:False, reason:'not_running', status}` | cancels every bus operation | `cancel_all_bus_operations` | no | yes |
| `eltako/plug_and_play/probe` | tools/plug_and_play.py:1550 | `include_mdns` bool opt (default True) | `{ports_scanned, ports_probed, ports_skipped, mdns_found, gateways_detected, gateways_suggested, …}` | PORT-OPEN (`serial.Serial(device…)`, tools/plug_and_play.py:145) | — | detect-only (creates nothing) | yes |
| `eltako/plug_and_play/run` | tools/plug_and_play.py:1483 | `rescan_bus` bool opt (default False); `enable` opt bool/None (also stores setting `plug_and_play`) | `{started:True, status}` or `{started:False, reason:'already_running'\|'disabled', status}` | PORT-OPEN + BUS-LOCK (bus scan) + RELOAD (creates gateways and devices) | job `kind:'detection'`, `blocks:['detection','bus']` | **no** | yes |
| `eltako/plug_and_play/status` | tools/plug_and_play.py:1476 | – | `{enabled, interval, periodic, running, step, stage, stages, bus_scans, started_at, last_run, last_report, setting:'plug_and_play', hint, …}` | — | — | no | yes |
| `eltako/potential_usb_ports` | core/websocket.py:197 | schema `{'type':…, 'required': []}` | **list** of path strings (globs `/dev/serial/by-id/*`, `/dev/serial/by-path/*`) | — | — | no | **no** |
| `eltako/radio_comparison/clear` | observation/enocean_logger.py:1408 | – | `{cleared}` | — | — | no | yes |
| `eltako/radio_comparison/report` | observation/enocean_logger.py:1362 | `limit` opt 1..200 (default 50); `window_ms` opt int in range; `filter` opt str/None; `gateway_ids` opt list/None; `address` opt str/None | report dict (`bursts`, … not fully traced) | — | — | no | yes |
| `eltako/reception/survey` | observation/reception.py:272 | `window` opt int 5..MAX_WINDOW (default DEFAULT_WINDOW); `address` opt; `gateway_id` opt int/str/None | `{recording, window_seconds, telegrams, links:[…], gateways:[…], has_rssi, buffer_limited, buffer_size}` | — | — | no | yes |
| `eltako/send_telegram` | core/websocket.py:421 | `gateway_id` int req; `mode` opt `'eep'\|'raw'\|'teach_in'\|'eltako_teach_in'`; `raw` str opt; `sender_id` str opt; `eep` str opt; `fields` dict opt | `{sent:True, mode, count, telegram, hex}` | TX (if the bus is busy the gateway queues the telegram, `BUS_DEFER_SECONDS = 20`) | no check | no | yes |
| `eltako/send_telegram_form` | core/websocket.py:409 | – | `{gateways, eeps:[{eep, fields, defaults, field_info, conditional, sendable, teach_in, eltako_teach_in, description}], teach_in:{kinds, profile_description, eltako_description, eltako_eeps}}` | — | — | no | yes |
| `eltako/settings/get` | config/general_settings.py:421 | – | `{groups:[{id,label,help}], settings:[descriptor + value, origin, fallback, fallback_origin, default], read_only:{enable_teach_in_buttons}, has_yaml_section, telegram_logger_name}` | — | — | no | yes |
| `eltako/settings/reset` | config/general_settings.py:449 | `names` [str] req | `{reset:[names], applied, form}` | RELOAD of **every** gateway entry if anything was reset | — | no | yes |
| `eltako/settings/set` | config/general_settings.py:428 | `settings` dict req | `{settings:{validated}, applied:{telegram_logger_restarted, reloaded_gateways, plug_and_play_enabled, panel_in_sidebar, log_level}, form}` | RELOAD of **every** gateway entry, whichever setting changed (`async_apply_settings`, general_settings.py:400-404) | — | no | yes |
| `eltako/simulator/activate` | simulation/websocket.py:245 | `active` bool req | service result | — (simulated) | — | no | yes |
| `eltako/simulator/base_id` | simulation/websocket.py:124 | `gateway_id` int req | service result | — | — | no | yes |
| `eltako/simulator/device_add` | simulation/websocket.py:140 | `gateway_id` int req; `device` dict req | `{device}` | — | — | no | yes |
| `eltako/simulator/device_remove` | simulation/websocket.py:174 | `gateway_id` int req; `address` str req | `{removed}` | — | — | no | yes |
| `eltako/simulator/device_update` | simulation/websocket.py:156 | `gateway_id` int req; `address` str req; `device` dict req | `{device}` | — | — | no | yes |
| `eltako/simulator/form` | simulation/websocket.py:38 | – | `get_overview()`: keys include `active, paused, gateways, real_gateways, gateway_types, platforms, presets, device_presets, sender_eeps, seen_addresses, interval_range, interval_suggestions, repeating_count, hosting, hint` | — | — | no | yes |
| `eltako/simulator/gateway_add` | simulation/websocket.py:89 | `device_type` opt str/None; `name` opt str/None; `with_devices` bool opt (default False) | service result (+`devices:[addresses]`) | — | — | no | yes |
| `eltako/simulator/gateway_remove` | simulation/websocket.py:109 | `gateway_id` int req | service result | — | — | no | yes |
| `eltako/simulator/import` | simulation/websocket.py:46 | `content` str req; `dry_run` bool opt, **default True** | service result | — | — | **yes** | yes |
| `eltako/simulator/preset` | simulation/websocket.py:63 | `keys` opt [str]/None; `with_devices` bool opt (default True); `gateway_id` opt int/None; `device_keys` opt [str]/None | `{devices, device_count}` (with gateway_id) or the service result | — | — | no | yes |
| `eltako/simulator/teach_in` | simulation/websocket.py:213 | `gateway_id` int req; `address` str req; `sender_id` str req; `sender_eep` opt; `name` opt; `remove` bool opt (default False) | service result | — | — | no | yes |
| `eltako/simulator/trigger` | simulation/websocket.py:190 | `gateway_id` int req; `address` str req; `state` opt dict/None; `kind` opt `'state'\|'teach_in'\|'eltako_teach_in'` (default `'state'`) | service result | — (injects into the receive path) | — | no | yes |
| `eltako/telegram_log/clear` | observation/enocean_logger.py:1420 | – | `{cleared}` | — | — | no | yes |
| `eltako/telegram_log/import` | observation/enocean_logger.py:1506 | `content` str req (CSV/JSON rows) | `{imported, skipped, errors:[≤50], unknown_device_count}` | — ("No telegram is transmitted") | — | no | yes |
| `eltako/telegram_log/info` | observation/enocean_logger.py:1281 | – | `get_info()` (`enabled, total_count, buffer_size, file_*, timeseries, timeseries_enabled, grafana_url, log_levels, …`) or `{enabled:False, hint}` | — | — | no | yes |
| `eltako/telegram_log/recent` | observation/enocean_logger.py:1301 | `limit` opt 1..100000 (default 200) | `{telegrams:[record]}`. Record keys = `CSV_COLUMNS` (enocean_logger.py:117): `seq, timestamp, direction, gateway_id, gateway_name, gateway_type, protocol, msg_type, org, address, local_address, status, data, raw, known, role, eep, device_name, entity_ids, platforms, area, rp_count, repeated, teach_in_profile, teach_in_manufacturer, decoded, rssi_dbm` (+ `decode_error` when set) | — | — | no | yes |
| `eltako/telegram_log/refresh_devices` | observation/enocean_logger.py:1569 | – | `{known_address_count}` | — | — | no | yes |
| `eltako/telegram_log/statistics` | observation/enocean_logger.py:1290 | – | `{summary, devices, unknown_devices, count_by_gateway, count_by_msg_type, …counts}` or `{summary:{enabled:False,hint}, devices:[]}` | — | — | no | yes |
| `eltako/telegram_log/subscribe` | observation/enocean_logger.py:1313 | – | `result null`, then one event per telegram record | — | — | no | yes |
| `eltako/telegram_log/suggestions` | observation/enocean_logger.py:1330 | `address, data, status, msg_type, teach_in_profile` all opt str/None; `limit` opt 1..20 (default 6) | `{suggestions:[{eep, confidence:'confirmed'\|'likely'\|'possible'\|'unknown', …}], best}` | — | — | no | yes |
| **standalone only** (`eltako_standalone/runtime.py:152-154`) | | | | | | | |
| `eltako/entities/call` | eltako_standalone/entity_api.py:151 | `entity_id` str req; `action` str req; `data` dict opt | `{done:True, state, attributes}` | TX (through the entity) | — | no | n/a |
| `eltako/entities/list` | eltako_standalone/entity_api.py:145 | – | `{entities}` | — | — | no | n/a |
| `eltako/entities/subscribe` | eltako_standalone/entity_api.py:176 | – | `null`, then events `{entity_id, state, attributes}` | — | — | no | n/a |
| `eltako/standalone/configurations/delete` | eltako_standalone/configurations.py:317 | `filename` str req | `{deleted:True, filename}` | — | — | no | n/a |
| `…/details` | eltako_standalone/configurations.py:285 | `filename` str req | `{filename, content, **summary}` | — | — | no | n/a |
| `…/export` | eltako_standalone/configurations.py:158 | – | `{filename:'eltako-<active>.yaml', content}` | — | — | no | n/a |
| `…/import` | eltako_standalone/configurations.py:145 | `name` str req; `content` str req | `async_import` result | — | — | no | n/a |
| `…/list` | eltako_standalone/configurations.py:137 | – | `{configurations, active, storage_dir}` | — | — | no | n/a |
| `…/load` | eltako_standalone/configurations.py:212 | `filename` str req | `{loaded:True, filename, reload_required:True}` | full runtime reload | — | no | n/a |
| `…/load_content` | eltako_standalone/configurations.py:245 | `content` str req; `filename` opt (default `'browser-configuration.yaml'`) | the same | full reload | — | no | n/a |
| `…/load_empty` | eltako_standalone/configurations.py:268 | – | `{loaded:True, filename:'empty', reload_required:True}` | full reload | — | no | n/a |
| `…/save` | eltako_standalone/configurations.py:193 | `name` str req | `{saved:True, name, filename, path}` | — | — | no | n/a |
| `…/storage` | eltako_standalone/configurations.py:300 | `path` str opt | `{storage_dir}` or `{storage_dir, configurations}` | — | — | no | n/a |
| `…/switch` | eltako_standalone/configurations.py:169 | `name` str req | `{switched:True, name, reload_required:True}` | full reload | — | no | n/a |
| *(defined, not registered)* `eltako/tests/run` | eltako_standalone/test_runner.py:155 | `suite` str req | run result | — | — | no | – |
| *(defined, not registered)* `eltako/tests/suites` | eltako_standalone/test_runner.py:148 | – | `{suites:[{id,name,description,path,available}]}` | — | — | no | – |

(`…/` = `eltako/standalone/configurations/`. These names are also declared in `const.py:318-328`, but only the standalone runtime registers them.)

Notes:
- `eltako/info`, `eltako/potential_usb_ports` and `eltako/configured_gateways` use the legacy dict schema `{'type': '…', 'required': []}`. Their names exist only as literals in core/websocket.py, not as `WS_*` constants in const.py. They are the only integration commands without `require_admin`, together with the four `eltako/device_tests/*`.
- Frontend cross-check: `frontend/lib/api.js` `WS` holds 78 names. Every one of them exists in the backend. Backend commands **not** in api.js (they use local constants in pages): bridge/*, device_tests/*, devices/activity(_clear), entities/*, onboarding/consume, plug_and_play/probe. There is an existing guard test: `tests/test_frontend_api_constants.py`.

#### 1.2 Differences v2.2.4 → HEAD (`git diff v2.2.4 HEAD -- custom_components/eltako`)

No command was added, removed or renamed, and no request schema changed. Only additive response or form changes, all for the FJ62 GFVS feature:
- `eltako/devices/list`: new item key `gfvs_eep` (config/device_config.py:880).
- `eltako/devices/form`: the cover platform has a new optional field `gfvs_eep` (select, option `A5-3F-7F - FJ62/FJ62NP GFVS`).
- `eltako/devices/teach_in` (radio branch): result items gain `teach_in_eep`; the teach-in payload now uses `gfvs_eep` when it is set.
- `eltako/devices/sender_gateway` (radio sender path): job/result items gain `teach_in_eep`.
- `eltako/config/import`: PCT14 cover entries can carry `gfvs_eep` (input content, not the response shape).
- Cover schema: `vol.Optional(CONF_GFVS_EEP): vol.In(['A5-3F-7F'])`. New const `CONF_GFVS_EEP = "gfvs_eep"`.
- Not ws, but relevant to the base-id display: core/gateway.py now stores the ESP3 base id that `send_base_id_request()` returns. Manifest `eltako14bus>=2.0.6`, version `2.2.12`.
- `eltako_standalone/`: no diff in that range.

#### 1.3 Differences HEAD → working tree (`git diff HEAD`)

No ws command added, removed or changed. Backend changes only add the setting `ui_menu_position` (see section 2). Effects on responses:
- `eltako/settings/get`: one more `settings[]` descriptor (`group:'web_ui', name:'ui_menu_position', type:'select', options:['top','side']`).
- `eltako/integration_info.general_settings` gains `ui_menu_position`.
- `eltako/settings/set` accepts `ui_menu_position`. Values outside `['top','side']` give `invalid_setting`.
- `eltako_standalone/`: unchanged.

### 2. General settings (config/general_settings.py, working tree; HEAD is identical except `ui_menu_position`)

Precedence (docstring): defaults (`DEFAULT_GENERAL_SETTINGS`, config/config_helpers.py) < yaml `general_settings` < web-UI overrides. Overrides are stored in HA Store key `eltako_general_settings` (version 1), shape `{'overrides': {...}}`. Validation goes through `GeneralSettings.ENTITY_SCHEMA` (config/schema.py:125ff) one key at a time (`validate_setting`). Unknown keys raise `"'<name>' is not an editable general setting."`.

| Group | Key | Type (descriptor) | Default | Validation (schema) | Notes |
|---|---|---|---|---|---|
| general | `fast_status_change` | boolean | False | cv.boolean | |
| general | `show_dev_id_in_dev_name` | boolean | False | cv.boolean | |
| plug_and_play | `plug_and_play` | boolean | False | cv.boolean | also set by `plug_and_play/run {enable}` |
| plug_and_play | `plug_and_play_interval` | number (min 0, max 10080) | 1440 | Coerce(int), Range 0..10080 | |
| web_ui | `enable_frontend` | boolean | True | cv.boolean | **`locked: True`, `restart_required: True`**. Changes in set are dropped and logged; reset skips it. The deprecated yaml key `enable-frontend` is honoured |
| web_ui | `show_panel_in_sidebar` | boolean | True | cv.boolean | applied live (panel re-registration) |
| web_ui | `ui_menu_position` | select `['top','side']` | `"top"` | `vol.In(["top","side"])` | **working tree only (new)**. Help text: "The change is applied immediately". Like any `settings/set`, it still reloads every gateway entry |
| web_ui | `enable_test_page` | boolean | True | cv.boolean | |
| telegram_log | `log_enocean_telegrams` | boolean | True | cv.boolean | |
| telegram_log | `telegram_log_filename` | text | `""` | cv.string | |
| telegram_log | `telegram_log_format` | select `jsonl`,`csv` | `jsonl` | vol.In | |
| telegram_log | `telegram_log_max_file_size_mb` | number 0.1..1024 | 10 | Coerce(float), Range | |
| telegram_log | `telegram_log_rotate_days` | number 0..3650 | 7 | Coerce(float), Range | |
| telegram_log | `telegram_log_backup_count` | number 0..100 | 3 | Coerce(int), Range | |
| telegram_log | `telegram_log_include_polling` | boolean | False | cv.boolean | |
| telegram_log | `telegram_log_decode_eep` | boolean | True | cv.boolean | |
| telegram_log | `telegram_log_buffer_size` | number 0..100000 | 500 | Coerce(int), Range | |
| timeseries | `timeseries_enabled` | boolean | False | cv.boolean | |
| timeseries | `timeseries_url` | text | `""` | cv.string | |
| timeseries | `timeseries_token` | **text** | `""` | cv.string | secret, but **not masked** |
| timeseries | `timeseries_org` | text | `""` | cv.string | |
| timeseries | `timeseries_bucket` | text | `"eltako"` | cv.string | |
| timeseries | `timeseries_measurement` | text | `"eltako_telegram"` | cv.string | |
| timeseries | `grafana_url` | text | `""` | cv.string | |
| timeseries | `grafana_token` | **text** | `""` | cv.string | secret, but **not masked** |
| log_levels | `log_level` | select `['inherit','debug','info','warning','error']` | `''` | `vol.In(LOG_LEVELS + [""])` | also set by `eltako/logs/level` (no reload there) |
| log_levels | `log_level_incoming` / `_outgoing` / `_unknown_devices` / `_bus_messages` / `_polling` / `_decode_errors` | select `off,debug,info,warning` | `off` | vol.In | 6 keys |
| (read-only) | `enable_teach_in_buttons` | – | False | – | `READ_ONLY_SETTINGS`, returned in `read_only`, not editable |

Deprecated yaml-only keys (accepted, no effect, a warning is logged): `enable-frontend`, `frontend-dev-url`, `enable_telegram_web_ui`.

Behaviour flags:
- Descriptor flags that exist: `locked` (only `enable_frontend`) and `restart_required` (only `enable_frontend`). There is **no** `secret`/`masked` flag and **no** per-setting "requires reload" flag.
- Effectively, **every** `settings/set` and every non-empty `settings/reset` restarts the telegram logger, applies the log level, plug & play and the sidebar, and **reloads all gateway config entries**, which closes and reopens serial ports (general_settings.py:400-404). `eltako/logs/level` is the only path that avoids this.
- Secrets are exposed in plain text in `eltako/settings/get` (`value`, `fallback`), in `eltako/integration_info.general_settings`, and probably in `eltako/config/export`. The export deep-copies the in-memory yaml config, which includes the yaml `general_settings` section. This was not verified by running it, and the UI overrides are **not** exported.
- Standalone seeds settings at startup (`eltako_standalone/defaults.py`): `enable_frontend`, `log_enocean_telegrams`, `telegram_log_filename`, `timeseries_*` (pointing at a local InfluxDB), `grafana_url`.

### 3. Time series (InfluxDB) and Grafana

Writer: `observation/timeseries.py` (`TimeseriesExporter` thread, urllib, no client library). It POSTs to `{url}/api/v2/write?org=…&bucket=…&precision=ns` with header `Authorization: Token <token>`. Batches hold up to 500 lines or flush every 5 s. The queue holds 50000 records; on overflow records are dropped and counted.
- Built by `create_exporter_from_settings` (enocean_logger.py:526-527). Records are submitted in enocean_logger.py:665 (`self._timeseries.submit(record)`), next to the file writer (`:662`). Backfill: service `eltako.export_telegram_log_to_timeseries` (enocean_logger.py:1607-1624, jsonl files only).
- **Measurement**: the setting `timeseries_measurement`, default `eltako_telegram`. It is the only measurement.
- **Tags** (`TAG_KEYS`, timeseries.py:61): `gateway_id, direction, msg_type, address, local_address, device_name, eep, area, known, role, decode_error`, plus `platform` (the first entry of the record's `platforms`). A tag is omitted when its value is None or empty. `decode_error` is only present on undecodable telegrams. The module docstring (timeseries.py:25-26) does **not** list `local_address` or `decode_error`, so the doc and the code disagree.
- **Fields**: `count=1i` (always), `FIELD_KEYS = ['status','data','raw','rp_count','rssi_dbm']`, plus every key of `record['decoded']` (EEP values, e.g. `temperature`, `humidity`, `switching_command`, `state` …). Types: bool, int (`i`), float or string.
- **Timestamp**: record `timestamp` (ISO) in ns, plus `seq % 1000` ns to keep points unique.
- Exporter status (`get_status`) is shown in `eltako/telegram_log/info.timeseries`: `url, bucket, measurement, exported_count, dropped_count, failed_count, batch_count, queued_count, last_error, last_export_at`.

Grafana dashboards: `custom_components/eltako/grafana/dashboards/*.json` (shipped with the integration):

| File | uid | title | panels |
|---|---|---|---|
| device-analysis.json | `eltako-devices` | Eltako - Device analysis | 5 |
| errors-and-health.json | `eltako-errors` | Eltako - Errors and bus health | 9 |
| product-test-inspector.json | `eltako-inspect` | Eltako - Product and test inspector | 11 |
| telegram-overview.json | `eltako-telegrams` | Eltako - Telegram overview | 12 |
| telegrams-per-device.json | `eltako-per-device` | Eltako - Telegrams per device | 5 |

The dashboards query the measurement through `${measurement}`. Fields they use include `count` (27×), `rssi_dbm`, `rp_count`, `data`, `status`, `state`, `raw`, `switching_command`, plus `${value}`. Tags they use include `device_name`, `address`, `eep`, `known`, `decode_error`, `direction`. Template variables: `bucket, measurement, device, address, eep, value, payload, search`. Datasource uid `eltako-influxdb`. Changing any tag or field name breaks these dashboards.
- Other locations: `dev/grafana/provisioning/{dashboards/eltako.yml, datasources/influxdb.yml}` (dev-container file provisioning, folder "Eltako") and `docs/grafana/readme.md`.
- **Sync** (`eltako/grafana/sync` → `tools/grafana_sync.py:sync`, run in an executor, "Never raises"):
  1. It needs `grafana_url`. Otherwise it returns `error: "No Grafana URL configured (see the settings on the about page)."`.
  2. It loads the dashboard files. If there are none: `"No dashboard found in <dir>."`.
  3. `GET /api/health`. If the status is not 200: `"Grafana at <url> did not answer (status N). …"`.
  4. It resolves the datasource: uid `eltako-influxdb`, or else the first InfluxDB datasource. If there is none: `"No InfluxDB datasource found in Grafana. …"`.
  5. It ensures a folder `Eltako`.
  6. It POSTs each file to `/api/dashboards/db` with `overwrite: True`, `message: 'synced by the Eltako integration'` and `id` removed.

  Auth: `grafana_token` is sent as a token, or as basic auth when it has the form `user:password`. Errors are part of the **result** (`success:false, error`), never a ws error.

### 4. Activity / busy-lock model

- **Lock primitive**: one non-blocking `threading.Lock` per gateway (core/gateway.py:127). `try_acquire_bus(reason)` returns False if the lock is taken ("two scans in parallel are not a queueing problem but a mistake, and the caller can say so ('already_running')"). `exclusive_bus_access()` raises `BusBusyError("The bus of gateway <id> is busy with '<reason>'.")`. A generation counter keeps a cancelled operation from releasing the lock of the next one.
- **Reasons** in use: `"bus scan"`, `"teaching in the senders"`, `"programming the senders of '<name>'"`, `"deleting a memory line"`, `"base id / version request"` (gateway.py:195), `"reading the device memories"` (gateway.py:610).
- While the lock is held, outgoing ESP2/VLD telegrams are **queued**, not refused (gateway.py:819). They are dropped after `BUS_DEFER_SECONDS = 20`, and at most `BUS_DEFERRED_LIMIT = 64` are kept.
- **`eltako/activity`** (core/websocket.py:466ff) returns `{busy, jobs}`. Jobs are built only from plug & play state and `gateway.is_bus_busy`. Tokens in `blocks`: `'detection'`, `'bus'`, `'gateway:<id>'`. Token `'any'` is a **frontend-only** convention (`frontend/lib/activity.js:136-139` `blockingJob(jobs, token="any")`: `"any"` matches every job). `data-busy-block` values used in the pages today: `any` (4×), `bus` (5×), `detection` (1×). Device tests, simulator actions, settings reloads, grafana sync, config import and bridge are **not** represented as jobs.
- **`eltako/bus/cancel`**: idempotent. It sets the cancel flag and force-releases the lock even when the operation hangs (gateway.py:519-549). `eltako/plug_and_play/cancel` additionally cancels the asyncio task and calls `cancel_all_bus_operations`.
- **How conflicts are reported** (not consistent):
  - ws **error** `bus_busy`: `bus/teach_in_senders` ("The bus is busy with '<reason>' - try again afterwards. Only one operation may talk on the bus at a time."), `bus/delete_memory_line`, `bus/program_gateway` and `devices/sender_gateway` (passed through from the answer dict). Messages are "The bus is busy with '<reason>' - try again when it has finished." or "The bus is busy with '<reason>'.".
  - **result** `{started:False, reason:'already_running', busy_with}`: `bus/read_memory`. `{started:False, reason:'already_running', status}`: `plug_and_play/run`.
  - **result item** `{status:'busy', message}` inside `results`: `bus/teach_in_senders` and `devices/teach_in` (bus branch) when the lock is lost between the check and the acquire.
  - `send_telegram`: never refused; it is silently queued.

### 5. Error conventions today vs spec §16.3

Transport: `connection.send_error(id, code, message)`, giving the HA shape `{"success": false, "error": {"code", "message"}}`. There is **no `details`** anywhere. Shim generic codes (standalone): `unknown_command`, `invalid_format` (schema errors), `unknown_error` (uncaught exception). In HA, schema errors are HA's `invalid_format` too.

Codes in use (exact strings):
- gateways / lookup: `unknown_gateway` (message `"No gateway with id <n>"`), `not_a_bus_gateway` (`"Gateway <id> (<type>) has no RS485 bus."`), `same_gateway`, `no_gateway`, `no_fam14`, `no_base_id`
- devices: `unknown_device`, `no_sender`, `invalid_device`, `invalid_unknown_device`, `not_editable`
- bus: `bus_busy`, `no_answer`, `line_changed`, `write_failed`
- operations: `teach_in_failed`, `send_failed`, `trigger_failed`, `base_id_failed`, `activate_failed`, `preset_failed`, `cannot_start`, `bridge_failed`
- validation: `invalid_setting`, `invalid_level`, `invalid_gateway`, `invalid_file`, `invalid_import`, `invalid_simulation_import`
- state: `not_enabled` (telegram recording off; message = `_disabled_response()['hint']`)
- standalone: `invalid_configuration`, `unknown_configuration`, `save_failed`, `load_failed`, `details_failed`, `storage_failed`, `delete_failed`, `invalid_action`, `action_failed`, `invalid_suite`, `timeout`

Many "soft" failures are returned as **results** instead of errors: `{started:False, reason}`, `{repaired:False, reason:'unknown_gateway'|'already_set_up'}`, `{cancelled:False, reason:'not_running'}`, grafana `{success:False, error}`, and per-item `result: 'error'|'unsupported'|'busy'`.

Spec §16.3 asks for `{code, message, details?}` with codes `busy`, `not_connected`, `invalid`, `timeout`, `unsupported`.
- `busy` ≠ existing `bus_busy`, and busy is often not an error at all (see section 4).
- `not_connected`: not used anywhere. A disconnected gateway is visible only via `connected` in gateway lists.
- `invalid`: today it is split into `invalid_*` variants plus HA's `invalid_format`.
- `timeout`: only in the unregistered standalone test runner.
- `unsupported`: appears only as a per-item `result` value, never as an error code.
- `details`: never sent. HA's `send_error` takes (code, message), and a `details` payload would need the newer HA `translation_*`/data mechanism or the result channel. Not verified which HA version is the minimum.
- To keep it additive, map the old codes to the new ones in the frontend, or add new codes without renaming the existing ones.

### 6. Spec §16 vs existing commands

§16.1 "New commands": **none of them exist**.

| Spec command | Exists? | Closest existing |
|---|---|---|
| `eltako/telegram_log/decode` | no | decode logic exists internally (`enocean_logger.decoded_eep_to_dict`, `telegram_suggestions.suggest` gives per-EEP values); `send_telegram_form.eeps[].field_info` |
| `eltako/bus/memory_plan` | no | `eltako/bus/members` (members + `taught_in`, `programmed`), `devices/list.sender_taught_in` |
| `eltako/settings/export` | no | `eltako/settings/get` (values incl. secrets); `eltako/config/export` (devices/gateways YAML) |
| `eltako/settings/import` | no | `eltako/settings/set` (no dry_run, no diff rows) |
| `eltako/attention/list` | no | data is scattered: `devices/list` (`sender_taught_in`, `activity`), `telegram_log/statistics.unknown_devices` |

§16.2 "Extended commands":

| Spec command | Exists? | State today |
|---|---|---|
| `eltako/plug_and_play/run` + `dry_run` | name yes, `dry_run` **no** | Params are only `rescan_bus`, `enable`. `eltako/plug_and_play/probe` is detect-only (gateways, no bus scan, creates nothing), so it covers part of this. Spec G1 (§9, line 537) relies on this dry run |
| `eltako/config/import` multi-file / per-device diff / merge mode | partly | One `content` string. `dry_run` exists (**default True**). The plan is per **gateway** (`already_configured`, `device_count`, `devices_by_platform`), with no per-device `{new, changed, same, conflict}` and no merge mode |
| `eltako/config/export` + `include_general_settings` | name yes, param **no** | yaml `general_settings` are probably already included implicitly (see section 2). UI overrides are not |
| `eltako/devices/form` + `category`, `teach_in` | name yes, keys **no** | returns `platforms[]` (fields, `device_types`), `areas`, `gateways` |
| `eltako/devices/suggestions` | **name does not exist** | `eltako/telegram_log/suggestions` already returns several candidates (`limit` up to 20) with `confidence` (`confirmed/likely/possible/unknown`), not a numeric score, plus `best` |
| `eltako/devices/teach_in` + sent frame hex | name yes, hex **no** | results carry `telegram: str(telegram)` (a human-readable repr). `eltako/send_telegram` already returns `hex` |
| `eltako/bus/members` + `parent_bus_address`, `is_fam`, `scanned_at` | **already present** | `parent_bus_address` is always computed. `is_fam` is in every entry (often None). `scanned_at` is present on restored/scanned entries (bus_members.py:223-239) |
| `eltako/gateways/list` | **name does not exist** | `eltako/configured_gateways` (list with `bus_gateway_id`, `simulated`, `serial_path`, `connected`, `native_protocol`, no `connection`), `eltako/gateways/form.gateways`, `eltako/integration_info.gateways` |
| `eltako/simulator/*` dBm/repeater/loss/shared air/bus scan answers/scenarios/replay | **no** | nothing about rssi/repeater/loss/replay/scenario in `simulation/` (grep) |

Other names the spec mentions:

| Name in spec | Exists? | Note |
|---|---|---|
| `eltako/telegrams/subscribe` (spec line 801) | **no** | The real name is `eltako/telegram_log/subscribe`. The spec uses that name elsewhere too, so it is inconsistent |
| `eltako/logs/recent` | yes | integration_log.py:237. It filters by `level` (exact/min not verified) and `search` |
| `eltako/bus/members` "(scan)" (spec G1 line 537, line 718) | yes, but **passive** | the active scan is `eltako/bus/read_memory` |
| `eltako/bus/teach_in_senders`, `eltako/bus/cancel`, `eltako/activity` | yes | |
| `eltako/devices/teach_in`, `eltako/devices/sender_gateway`, `eltako/devices/add`, `eltako/devices/update` | yes | |
| `eltako/plug_and_play/run` | yes | |
| `eltako/config/import`, `eltako/config/export`, `eltako/config/remove_all` | yes | |
| `eltako/potential_usb_ports` | yes | not admin-only; it only globs `/dev/serial/by-id|by-path`, so it returns nothing on macOS/Windows. `eltako/gateways/scan` and `gateways/form.ports` are richer |
| `eltako/gateways/form`, `eltako/gateways/add` | yes | |
| `eltako/settings/get`, `eltako/help/catalog`, `eltako/frontend/version`, `eltako/send_telegram_form`, `eltako/telegram_log/suggestions` | yes | |

### 7. Simulator backend today

- **The simulator is not `core/virtual_network_gateway.py`.** That file is `VirtualNetworkGateway` (`dev_type 'esp2-network-reverse-bridge'`, name "ESP2 Netowrk Reverse Bridge" [sic]). It is a TCP server on port 12345 with zeroconf. It forwards **every** telegram from the global event bus (from all gateways, including simulated ones) to connected TCP clients, and sends base-id info frames. It opens no serial port itself.
- The simulator lives in `simulation/` (runtime.py, service.py, core/…). `SimulatedGateway(EnOceanGateway)` replaces the connection with `SimulatorBus`: no port or socket is opened, `send()` records the message and calls `async_handle_command`, and the base id/version/repeater requests are no-ops.
- **Simulatable gateway types**: any `GatewayDeviceType` (service.py:71-73 validates with `GatewayDeviceType.find`, default `fam14`). `bus_gateway` semantics (local addresses) apply to `BUS_GATEWAY_TYPES = {'fam14','fgw14usb','ftd14'}`. Simulated platforms: sensor, binary_sensor, light, switch, cover, climate (`SIMULATED_PLATFORMS`).
- **Does a simulated FAM14 answer bus scans or memory reads? No.**
  - `SimulatedGateway.read_memory_of_all_bus_members` only logs "has no device memory to read".
  - Plug & play skips simulated buses (plug_and_play.py:876, :1208).
  - `eltako/bus/read_memory`, `bus/teach_in_senders`, `bus/delete_memory_line` and `bus/program_gateway` have **no** `is_simulated` guard. They would take the lock and call `bus.exchange(...)` / `bus.set_callback` / `locking.lock_bus(bus)` on a `SimulatorBus`, which defines none of these. Expected result: an exception or a failed scan. This was not executed.
  - `eltako/bus/members` for a simulated bus only shows positions learned from traffic (none, since there is no polling).
  - Simulated devices are found by detection through `service.derive_candidates` instead.
- **Can a simulated gateway write to a real serial port?** Not through its own bus. `SimulatorBus` never touches hardware, and simulated device telegrams enter the receive path (`simulate_incoming`) and the global dispatcher. Real gateways do not retransmit global-bus telegrams to their port. But there are indirect paths, and there is **no guard** against them:
  1. `eltako/send_telegram` accepts any `gateway_id`, including real gateways.
  2. Additional-sender fan-out (core/entity.py:265ff): a wireless device declared on a simulated **and** a real gateway repeats every HA command through the real gateway's port.
  3. `VirtualNetworkGateway` forwards simulated telegrams to TCP clients (network, not serial).

  CLAUDE.md requires "Simulation never writes to real serial ports". Today this holds by architecture, not by an explicit check.

### 8. Tests

- Layout: `tests/` has 121 `test_*.py` files (125 `.py` files including `__init__.py`, `mocks.py`, `frontend_dom_stub.py`), plus `tests/fixtures/` (untracked, `ui-redesign/`). `eltako_standalone/tests/` has 12 `test_*.py` files.
- Runner: **no pytest config** (no `pytest.ini`, `setup.cfg`, `tox.ini`, `conftest.py`, or `[tool.pytest]` in pyproject.toml). CI (`.github/workflows/test_on_push.yml`) runs `ruff check custom_components tests` and then `python -m unittest discover tests -v` with Python 3.14. CLAUDE.md says `pytest -q` (it works because the tests are unittest TestCases). `quick_checks.yml` runs `python -m unittest tests.test_json_files -v`. pyproject has the extra `test = ["pytest"]` for the standalone Tests page.
- Node tests: CLAUDE.md names `node --test custom_components/eltako/frontend/tests/`, but **that directory does not exist**. Instead, 16 Python test files call `shutil.which('node')`, write temporary `.mjs` harnesses and run them with `subprocess` (`@unittest.skipUnless(NODE, 'node is not installed')`). Example: tests/test_frontend_activity.py:27, :101-110. CI does not install Node explicitly, so these tests may be skipped there (not verified).
- Frontend contract tests: 22 files `tests/test_frontend_*.py`. The ones relevant here:
  - `test_frontend_api_constants.py`: every `WS` name in `frontend/lib/api.js` must exist in the backend.
  - `test_frontend_activity.py`: busy-lock tokens.
  - `test_frontend_ui_contract.py` (**untracked**, new): checks phrases in `docs/architecture/web-ui.md` ("KPI cards", "data-busy-block", "entity_hub.js" …) and the frontend sources.
  - `test_frontend_simple_view.py` (modified in the working tree).
  - Others: `_send_teach_in`, `_sender_gateway`, `_bus_scan_progress`, `_reception`, `_radio_page`, `_live_updates`, `_view_modes`, `_render`, `_style_scope`.
- Backend tests relevant to the contracts: `tests/test_general_settings.py` (working tree adds `ui_menu_position` validation: `'bottom'` is rejected, the default is `'top'`), `tests/test_grafana_sync.py`, and the issue tests added since v2.2.4 (`test_issue_190_fdg14.py`, `_192_decentralized_devices.py`, `_193_fj62_gfvs.py`, `_240_release_import.py`).

### Uncertainties

- Response keys marked "not traced" (bridge start/stop, radio_comparison report, simulator service results, device_tests `_info` nesting) were not followed into every helper.
- Whether `devices/add|update` reloads the config entry was not verified.
- What a bus scan on a simulated FAM14 does (section 7) is inferred from the code, not executed.
- That `config/export` contains the yaml `general_settings` is inferred from `copy.deepcopy(config)` of `ELTAKO_CONFIG`.
- Whether CI actually runs the node-based tests depends on whether the runner image has `node`.

