# Open questions and decisions

Rule (AGENT-INSTRUCTIONS §7): spec vs existing v2.2.4 behaviour → existing behaviour wins until
decided otherwise. "Decided" entries are what the implementation does now; please confirm or
overrule. "Open" entries need an answer before the PR named in brackets.

## Decided

| # | Topic | Decision | Where |
|---|---|---|---|
| D1 | Baseline | Parity baseline = v2.2.4 frontend (identical to the committed v2.2.12 frontend) plus every backend feature up to v2.2.12. Uncommitted work found at start was saved unchanged to the local branch `wip/simple-view-nav`; redesign branches start from clean `version2.2`, WIP parts are ported per PR after review. | all |
| D2 | Menu position default | Spec wins over the UX concept: default `top`, side rail collapses below 700 px (UX concept said side / 768 px). | PR 1 |
| D3 | Header in side mode | Layout per screenshots 22/23: title, version and view switch at the top of the rail, logo at its foot; HA menu button stays left of the title. No header element removed (§2.1 [keep]). Below 700 px every side rule is off, so the top bar is used unchanged. | PR 1 |
| D4 | Top bar shape | v2.2.4 structure kept (header row, nav row, logo centred over both – guarded by `test_frontend_branding.py`). The one-row compact header of the WIP belongs to the Simple view (screenshot 01) and moves to PR 3. Group labels + dividers are shown in the top bar; a group wraps as a whole. | PR 1 |
| D5 | `ctx.openAdd` before the Add dialog exists | Every v2.2.4 "+ Add device" entry calls `ctx.openAdd({address, gatewayId, suggestion:{eep, platform, name}, wizard})`. Until PR 4 the shell routes it to exactly the v2.2.4 form: page hook `openAdd` (home → its popup, devices → descriptor form D11) or the `pendingNewDevice` hand-over to the device page (statistics, telegrams). Prefill identical, verified by the existing popup tests. | PR 1 |
| D6 | Saving settings reloads all gateways | Kept for every setting, with one exception: if `ui_menu_position` is the only value that changed, gateways are not reloaded (a reload reopens all serial ports and would break a running bus scan). Saving without any change still reloads, as before. | PR 1 |
| D7 | Help catalog | `docs/ui-redesign/` (copied by setup.sh, has its own README) is excluded from the Help page's documentation list – otherwise the requirements package appeared as a user guide. | PR 1 |
| D8 | Page without nav group | Any visible expert page not listed in the groups lands in a trailing "More" group instead of disappearing (relevant until `buses` exists, and for future pages). | PR 1 |
| D9 | JS unit tests | `node --test 'custom_components/eltako/frontend/tests/*.test.mjs'` (Node ≥ 22 rejects a directory argument); also run from `tests/test_frontend_shell_nav.py` so CI (`unittest discover`) covers them. | PR 1 |
| D10 | Verification screenshots | Playwright could not be installed in this environment (install was blocked); screenshots are taken with the installed Chrome (headless, DevTools protocol). "Dark" = HA default dark theme variables injected, because the standalone shell sets no HA theme variables (see Q10). | PR 1 |
| D11 | Add flow in two parts (your choice) | Part 1 (`ui/04a-add-dialog`): Add dialog §5.1, wizard frame, G1 (starts the existing search, H12), G2 (existing gateway wizard), G3 multi-file import, G4 restore (extend / delete first), Wizard B incl. B2 travel time and Finish. Part 2 after PR 2: Wizard A + sensor picker (decode), C (memory plan), Review with per-device diff, G1 with dry-run review. | PR 4a |
| D12 | Prefilled hand-overs | `ctx.openAdd` without prefill opens the dialog; with prefill (unknown address + suggestion, bus channel) it still opens the v2.2.4 form with the same data until A and C exist (§5.10 "same data"). Tiles A, C, "Not sure" and catalog hits for sensors / series 14 open the descriptor form with the template preselected. | PR 4a |
| D13 | Wireless vs series 14 | Until `devices/form` returns `category` (§16.2), a type name with "14" right after a letter (FSR14_2x, FD2G14, F2L14, FHK14) counts as series 14; actuator platforms with a sender EEP otherwise count as wireless actuator. Verified against the full catalog (node test). | PR 4a |
| D14 | Wizard B writes before the test | The backend teaches in the sender of a *configured* device, so B creates the device right before "Send teach-in telegram" (not at the end). Leaving the wizard afterwards asks "Keep it?" – Cancel removes it again (`devices/remove`). | PR 4a |
| D15 | G3/G4 preview granularity | v2.2.x previews per gateway (device count, already configured → skipped), not per device; each file is imported with its own `config/import` call. Per-device New/Changed/Conflict and merge modes come with PR 2 (§16.2). G4's port check ("use /dev/ttyAMA10 instead") is part 2. | PR 4a |

## Open

| # | Topic | Question | Before |
|---|---|---|---|
| Q1 | §9.1 telegram columns | Spec lists 9 columns in another order; v2.2.4 has 11 (`Time · Dir · Gateway · Address · Device / Entity · EEP · Message type · Status · Data · Signal · Values`), no message-type filter, inline JSON row instead of a drawer, no message-type/destination/status fields in the send form. Keep the code's columns/labels (existing wins)? Are drawer / message-type filter wanted as new features? | PR 6 |
| Q2 | §12.2 test suites | The listed suites don't exist; v2.2.4 has 4 tests (config, actuator, burst, cover), one shared log, in-page Stop via `eltako/device_tests/stop`, no activity job. Mirror v2.2.4 exactly and treat per-test status / Run all / banner-stop as new? | PR 9 |
| Q3 | §11.2 Grafana | "Keep the existing link list (5 dashboards)" and "preview panel stays" – neither exists in v2.2.4 (only the `Grafana ↗` pill and `Sync dashboards` on Live telegrams). Treat both as new? | PR 9 |
| Q4 | §10.1 dBm thresholds | Spec "≥ −70 good / −85" exists nowhere; today: radio −85 attention + meter −95…−40, reception −60/−75/−85, telegrams no colours. Which scale should be the shared one? | PR 5/10 |
| Q5 | Settings | No per-group save, no "Restore defaults" (per-field `reset` to yaml/default + "Reset all overrides" exist). Tokens (`timeseries_token`, `grafana_token`) are not masked and come back in plain text from `settings/get` and `integration_info`; there is no secret flag in the descriptor, which §14.3 export needs. Add a `secret` flag + masking (additive)? | PR 7 |
| Q6 | §16 command names | Spec names that don't exist: `eltako/telegrams/subscribe` (= `telegram_log/subscribe`), `eltako/gateways/list` (= `configured_gateways`), `eltako/devices/suggestions` (= `telegram_log/suggestions`); `plug_and_play/run` has no `dry_run` (`plug_and_play/probe` is detect-only); `config/import` has `dry_run` (default true) but one file per call. Plan: extend the real commands additively, no aliases. OK? | PR 2 |
| Q7 | §16.3 error contract | ~40 specific codes today (`bus_busy`, `invalid_*`, …), never `details`; conflicts reported three ways. Plan: keep codes, add optional `details` and map `bus_busy`→banner in the frontend; no renames. OK? | PR 2 |
| Q8 | Devices D2 / D7 / D10 | Sorting is not reachable in v2.2.4 (headers never rendered); "delete memory line" is the × in the Taught-in column, not in the side panel; the unknown block has no "+ add". Parity = as is? Sorting as new work? | PR 10 |
| Q9 | Shell quirks found | Pages hidden by `visible()` are still reachable by URL; scroll preservation doesn't cover side drawers; the telegram subscription is never retried if recording was off at start. Keep as is or fix (and in which PR)? | PR 1 follow-up |
| Q10 | Standalone theme | The standalone shell has no dark theme (no HA variables). DoD asks for "no console errors in HA light, HA dark and standalone" – is a standalone dark theme expected, or only HA dark? | PR 10 |
| Q11 | Simulation safety (rule 5) | Simulated gateways never open a port themselves, but there is no explicit guard: `send_telegram` accepts real gateways, and a device declared on both a simulated and a real gateway repeats its commands through the real one. Add a hard guard in PR 2 already? | PR 2 |
| Q12 | Simulated FAM14 | Cannot answer bus scan / memory read today; the required integration tests ("simulated FAM14 bus scan returns modules", Buses & radio without hardware) depend on SI-f. Pull SI-f forward to PR 2/5? | PR 2 |
| Q13 | Control page | Teach-in has no confirm and no `data-busy-block` (rule 4 says every bus action uses the lock). Fix as part of the redesign (behaviour change) or keep? | PR 10 |
| Q14 | WIP `home.js` | The saved WIP loses H8 (teach-in popup unreachable), effectively H13, one-chip-per-entity, disables controls of never-reported devices, has a stale on/off label bug, and reads device fields `eltako/devices/list` doesn't send (`bus_label`, `channel`, `dali_group`, `rssi`, …). PR 3 will rebuild on v2.2.4 `home.js` and port the WIP visuals; backend fields come in PR 2. OK? | PR 2/3 |
| Q15 | Security | `eltako/info`, `potential_usb_ports`, `configured_gateways` and the four `device_tests/*` commands lack `require_admin`. Out of scope or fix additively? | PR 2 |
| Q16 | `enable_test_page` help text | Still describes "test suites of the project"; the page runs device tests. Correct the text? | PR 9 |
| Q17 | JS tests location | `frontend/tests/` is inside the served folder, so it ships with the integration (HACS). Acceptable, or move to `tests/js/`? | PR 2 |
| Q18 | Spec ID collision | §14.1 is headed "Kept (ST1)" for Settings; matrix ST1 = Statistics, SE1 = Settings. Checklist uses SE1 for settings. | – |

## Spec vs code – full list from the inventory

The detailed discrepancy lists of the inventory follow verbatim (numbering is per source part).

### From: overview, devices

| Unknown block: candidates, `+ keep as unknown`, `copy yaml`, `copy all as yaml` | D10 (`+ add` in the unknown block does **not** exist in v2.2.4; see the discrepancies) |
| Add/edit editor from `eltako/devices/form`, device template, `edit type` multi-edit | D11 |
| Import…, Export YAML, Remove all devices & gateways (2 confirms + optional backup) | D12 |

### From: overview, devices

#### Discrepancies between the matrix/spec and v2.2.4 (flag to spec owner)

1. **D2 / §7 "sortable (`${label}${arrow}`); newest-first default for activity columns"**: users cannot reach this in v2.2.4. `_renderTable` and the sortable headers are never rendered, and the hierarchy uses the static `TABLE_HEAD`. Either drop "sort" from parity or treat it as new work.
2. **D7 "Memory side panel, delete memory line"**: the delete (`×`) lives in the "Taught in" column of the device row. The side panel only lists senders and offers `+ add`.
3. **D10 "+ add" in the unknown block**: the unknown rows only have `+ keep as unknown` and `copy yaml`. The candidate chips are not clickable. `+ add` / `+ add device` exist in the memory panel, on unconfigured channels and on memory-detected senders. Adding an unknown address to a real device in v2.2.4 happens via statistics/telegrams (`pendingNewDevice`).
4. **§7 column list** says "Last seen / Last reported" and "Possible EEPs / devices for unknown". In v2.2.4 the configured tables say `Last reported`, and the unknown table says `Last seen`, `Possible EEPs`, `Possible devices`, `Telegrams seen` and `Count`. §7 also omits `Telegrams seen` and `Count`.
5. **§6 Gateways "telegram rate"**: v2.2.4 shows `Recorded telegrams` (an absolute count per gateway), not a rate. §6 also says "button Buses & radio", which is new.
6. **§6 "every finding row disappears … next 5 s refresh"**: consistent with `refreshMs: 5000`. The devices page refreshes every 15 s.
7. The overview `open device` uses `window.dispatchEvent` (not composed) and ignores standalone mode. lib/details.js `openInHomeAssistant` is composed and gated by `canOpenInHa`. A redesign should unify on the latter.
8. The `device-view` fast poll is broken (see above). Decide whether parity means "as is" or "as intended".

### From: Diagnose: telegrams, radio, reception, statistics

| T1 | Live list (11 columns), filters, pause, only unknown | telegrams table (11 cols), text/gateway/direction filters, only unknown, Pause/Resume, row-click JSON detail, row classes, footnote | ✔ matches count; column names see discrepancies |
| T2 | Send form: EEP fields / profile teach-in / ELTAKO teach-in / raw ESP2 | `_renderSendForm` 4 modes | ✔ |
| T3 | Identify popup for unknown address + Add | `identify…` → popup with candidates, `+ Add device`, candidate chips | ✔ |
| T4 | Export CSV / JSONL, Import telegrams, Clear, Sync dashboards, status pills | toolbar + `renderStatus` | ✔ |
| R1 | Gateway comparison (window, sender, views, all tables), Export CSV, Reset | radio page entirely | ✔ |
| S1 | Survey per gateway + links table + saved spots + CSV | reception page | ✔ |
| ST1 | Counters, columns, only unknown, refresh known, CSV, identify popup | statistics page | ✔ |

### From: Diagnose: telegrams, radio, reception, statistics

#### 7 SPEC vs CODE discrepancies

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

### From: Tools and system: logs, tests, simulation, settings, help, about

#### 7 SPEC vs CODE discrepancies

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