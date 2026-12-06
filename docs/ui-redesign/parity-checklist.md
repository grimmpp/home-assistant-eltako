# Parity checklist

One row per parity ID (spec §3) and per additions block (`parity-additions.md`). A row is
ticked by the PR that touched it, with how it was verified. Unticked = not touched yet (still
v2.2.4 code). All rows must be ticked before the final acceptance (spec §20.3).

Test baseline (clean `version2.2`, `pytest tests`): 3 failed / 38 errors already present
(`test_frontend_control_page`, `test_frontend_send_teach_in`, `test_frontend_tests_page`,
`test_send_message_service`, `test_setup_without_configuration`). Every PR must keep exactly
this set or shrink it.

## Matrix rows

| ID | Page (v2.2.4) | Feature | Status | Verified |
|---|---|---|---|---|
| H1 | home | Cards per device, grouped by room, “Without room” last | ☐ |  |
| H2 | home | Chip is the switch (light/switch/cover toggle by clicking the state chip) | ☐ |  |
| H3 | home | Explicit buttons (cover up/stop/down, on/off) | ☐ |  |
| H4 | home | Live state via entity hub, no periodic reload | ☐ |  |
| H5 | home | Card flashes and “last reported” updates on telegram | ☐ |  |
| H6 | home | Rename (name + room with HA area suggestions) | ☐ |  |
| H7 | home | Remove device (with confirm) | ☐ |  |
| H8 | home | Teach-in popup per actuator: gateway picker + teach-in / write | ☐ |  |
| H9 | home | Details popup (address, profile, gateway, sender, entities, activity, source) | ☐ |  |
| H10 | home | “Open in Home Assistant” inside details | ☐ |  |
| H11 | home | Initial Setup guide, 4 steps with done-ticks, fold state in localStorage | ☐ |  |
| H12 | home | Step 2 “Search devices & teach in” (plug & play run, `rescan_bus`) | ☑ PR 4a | PR 4a: G1 calls the same `plug_and_play/run {rescan_bus: true}` with `data-busy-block="any"` – contract test |
| H13 | home | Step 4 “Use for all devices” (default gateway for everyday use) | ☐ |  |
| H14 | home | Automatic detection progress + report | ☐ |  |
| H15 | home | Gateways as cards incl. configured-but-not-set-up | ☐ |  |
| H16 | home | Newly discovered addresses with one-click add (prefilled from suggestions) | ☑ PR 1 + PR 4a | PR 1: one-click add of a discovered address now calls `ctx.openAdd`, opens the same home popup with address/EEP/platform/name – `test_frontend_shell_nav` + browser check / PR 4a: discovered address keeps the v2.2.4 popup with the same prefill (routeAdd → form) – node test |
| H17 | home | Toolbar: search, Import… (.eodm .xml .yaml, multiple), Export YAML, Remove all & search again, + Add device | ☑ PR 1 + PR 4a | PR 1: `+ Add device` calls `ctx.openAdd({})` → same home popup; other toolbar items untouched – `test_frontend_simple_view` green / PR 4a: `+ Add device` opens the Add dialog; Import… / Export YAML / Remove all & search again unchanged; Import (.eodm .xml .yaml, multiple) additionally as G3 – e2e: Musterhaus_1.OG → 70 devices |
| H18 | home | Remove all & search again: one confirm, waits for gateways, then full search | ☐ |  |
| O1 | overview | Home Assistant info, areas, entities per platform | ☐ |  |
| O2 | overview | Gateways list + gateway wizard (add/edit/remove/repair) | ☑ PR 4a | PR 4a: G2 opens the existing gateway wizard via `pendingNewGateway` – e2e: lands on #/overview |
| O3 | overview | Plug & play switch + 3-stage flow + reports + candidates to confirm | ☐ |  |
| O4 | overview | Serial ports / USB scan table (by-id path, chip id, descriptor) | ☐ |  |
| O5 | overview | Configured gateways without port / not set up: set up again or remove | ☐ |  |
| O6 | overview | Toolbar Import / Export YAML | ☐ |  |
| D1 | devices | Hierarchy per bus (positions, channels) + radio section | ☐ |  |
| D2 | devices | Columns incl. Taught in, Sender, Last seen, Telegrams; sort; filter; only never reported | ☐ |  |
| D3 | devices | Sender picker per row (switched by) | ☐ |  |
| D4 | devices | Scan bus & read memory per gateway, per-bus progress, cancel | ☐ |  |
| D5 | devices | Check & teach in configured senders | ☐ |  |
| D6 | devices | Program another gateway (FAM14 only) | ☐ |  |
| D7 | devices | Memory side panel, delete memory line | ☐ |  |
| D8 | devices | Teach-in relations highlight on row click | ☐ |  |
| D9 | devices | Add gateway module found on bus (opens gateway wizard prefilled) | ☐ |  |
| D10 | devices | Unknown block with candidates, + add, + keep as unknown, copy yaml | ☐ |  |
| D11 | devices | Add/edit popup from backend descriptor, device template, edit type | ☑ PR 1 + PR 4a | PR 1: toolbar `+ Add device` and bus-row `+ add device` route through `ctx.openAdd` → identical editor (platform default, gateway, values) – `test_frontend_device_editor_popup` 10/10, browser: form opens, Esc closes / PR 4a: reachable from the dialog ("Expert: create manually") and from Wizard B with the known address/EEP – e2e: dialog → manual → "Add device" form |
| D12 | devices | Import…, Export YAML, Remove all devices & gateways (confirm + optional backup) | ☑ PR 4a | PR 4a: Import… unchanged; G3/G4 use the same `config/import` dry-run → apply calls – e2e |
| C1 | control\* | Entities by area, type bar, send fields, teach-in | ☐ |  |
| K1 | configurations\* | Folder, list, load, save as, import, export, details, delete | ☐ |  |
| T1 | telegrams | Live list (11 columns), filters, pause, only unknown | ☐ |  |
| T2 | telegrams | Send form: EEP fields / profile teach-in / ELTAKO teach-in / raw ESP2 | ☐ |  |
| T3 | telegrams | Identify popup for unknown address + Add | ☑ PR 1 | PR 1: identify popup `+ Add device` / candidate chips → `ctx.openAdd` → same `pendingNewDevice` hand-over to devices – `test_frontend_unknown_telegram` 16/16 |
| T4 | telegrams | Export CSV / JSONL, Import telegrams, Clear, Sync dashboards, status pills | ☐ |  |
| R1 | radio | Gateway comparison (window, sender, views, all tables), Export CSV, Reset | ☐ |  |
| S1 | reception | Survey per gateway + links table + saved spots + CSV | ☐ |  |
| ST1 | statistics | Counters, columns, only unknown, refresh known, CSV, identify popup | ☑ PR 1 | PR 1: statistics identify popup add buttons → `ctx.openAdd` (same hand-over) – `test_frontend_unknown_telegram::TestTheSameButtonInTheStatistics` |
| L1 | logs | Level select, show filter, search, download, clear, tail-follow | ☐ |  |
| TE1 | tests | Config check, actuator, burst, cover tests, log, results, stop | ☐ |  |
| SI1 | simulation | Gateways, devices, values, trigger, interval, teach-in, base id, virtual devices on real gateways, import, examples, activate | ☐ |  |
| SE1 | settings | Groups from descriptor, locked, reset, save; live apply | ☑ PR 1 | PR 1: new field `ui_menu_position` (web_ui), validation `top|side`; a change of only this field skips the gateway reload, everything else unchanged – `test_general_settings` 25/25 |
| HE1 | help | Catalog tables + docs, search | ☐ |  |
| A1 | about | Versions, features with live setting state, dependencies, gateway types | ☐ |  |

## Additions (must-keep, not in the matrix)

| ID | Block | Status | Verified |
|---|---|---|---|
| PA-1 | Shell and lib modules (routing, modes, ctx contract, activity/busy locks, outlet, scroll, version poll, recording notice, …) | ☑ PR 1 (shell parts) | Shell changes are additive: page registry, routing, mode storage `eltako-panel-mode`, hash precedence, version poll, activity banner, outlet, scroll capture unchanged (diff review). Nav keeps every page (groups + "More" fallback, node tests), header keeps menu button/icon/title/version/logo/watermark (`test_frontend_branding` 100 %, `test_frontend_shell_nav`). Browser: no console errors in light/dark/top/side/narrow. |
| PA-2 | home, control, configurations | ☐ (home: only the two add entry points changed in PR 1) | |
| PA-3 | overview, devices | ☐ (devices: only the add entry points changed in PR 1) | |
| PA-4 | telegrams, radio, reception, statistics | ☐ (telegrams/statistics: only the add hand-over changed in PR 1) | |
| PA-5 | logs, tests, simulation, settings, help, about | ☐ | |

## New behaviour delivered (not parity, for reference)

| PR | Spec | Item | Verified |
|---|---|---|---|
| 1 | §2.3 | Expert nav groups Operate/Diagnose/Tools/System, hidden when empty | node `shell.test.mjs`, screenshots `verify/01-shell-expert-*` |
| 1 | §2.4 | `ui_menu_position` top/side, browser override `eltako-menu-position`, 220 px rail, collapse < 700 px, re-render without reload | node tests, `test_frontend_shell_nav`, screenshots `01-shell-expert-side*`, settings save path calls `loadIntegrationInfo` + `requestRender` |
| 1 | §2.5 | Esc closes the topmost popup via its × handler | browser check (devices add form opens, Esc closes), `test_frontend_shell_nav` |
| 1 | §2.6 | `ctx.openAdd(options)` on every page | `test_frontend_shell_nav`, popup tests |
| 4a | §5.1 | Add dialog: product search over the backend catalog, category chips, whole installation / single devices / not sure / another gateway, expert link | e2e (focus kept while typing, hits), screenshots `verify/04a-add-*` |
| 4a | §5.7 | G3 import of one or more files with dry-run preview, confirm names the effect; G4 restore with Extend / Delete first + "I understand" + backup download | `test_frontend_add_wizard`, e2e G3 |
| 4a | §5.4/5.5/5.8 | Wizard B (product → gateway & address with live sender suggestion → learn mode + teach-in → test → [travel time] → name & room) | node tests (sender offsets), e2e up to learn mode, screenshots `verify/04a-wizard-b-*` |

