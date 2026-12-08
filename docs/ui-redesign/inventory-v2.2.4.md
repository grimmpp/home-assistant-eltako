# Frontend inventory – v2.2.4 baseline

This inventory records the current implementation before the redesign. It is intentionally
descriptive: it does not mark a feature as implemented merely because a page exists.

## Runtime and shell

| Area | Current implementation |
|---|---|
| Runtime | `frontend/eltako-panel.js`, plain ES modules, no bundler |
| Modes | `user` and `expert`; `localStorage["eltako-panel-mode"]`; HA defaults to user, standalone to expert |
| Routes | `home`, `overview`, `control`, `devices`, `configurations`, `telegrams`, `radio`, `statistics`, `reception`, `logs`, `tests`, `simulation`, `settings`, `help`, `about` |
| Routing | Hash routes; unknown routes fall back to the current mode home page |
| Shared state | API client, entity hub, activity state, telegram buffer (maximum 500), page state and popup outlet |
| Refresh | Frontend version polling every 5 s; page refresh timers where declared; entity hub for simple-view live state |
| Navigation | Horizontal page list and mode switch; no grouped expert navigation or side/top setting yet |
| Add entry | Existing page-specific add actions; no global `ctx.openAdd(options)` contract yet |
| Popups | `renderModal`/`bindModal` and detail drawer outlet; existing close/backdrop handling is page-specific |

## Pages and currently used backend contracts

| Page | File | Refresh/live behaviour | Current capabilities |
|---|---|---|---|
| My devices | `pages/home.js` | Entity hub; no periodic page reload | Cards by room, setup guide, detection, gateways, discovered devices, search, add/edit/remove, teach-in and import/export actions |
| Overview | `pages/overview.js` | 5 s | HA summary, areas/entities, gateway list and wizard, plug-and-play, serial/USB scan, orphan gateways |
| Control | `pages/control.js` | 3 s | Standalone-only entity dashboard, type filters, send fields, teach-in |
| Devices | `pages/devices_config.js` | 15 s | Bus/radio hierarchy, filters/sort, sender picker, memory scan/write, teach-in, add/edit/import/export/remove |
| Configurations | `pages/configurations.js` | 10 s | Standalone-only saved YAML configuration list/load/save/import/export/details/delete |
| Live telegrams | `pages/telegrams.js` | Live subscription | Telegram list, filters, pause, send form, identify, CSV/JSONL, import, Grafana sync |
| Radio reception | `pages/radio.js` | Live subscription | Gateway comparison, time window, sender/view filters, tables, CSV/reset |
| Reception | `pages/reception.js` | 3 s | Survey, links, saved spots, CSV |
| Statistics | `pages/statistics.js` | 5 s | Counters, filters, refresh known devices, CSV, identify |
| Logs | `pages/logs.js` | Short polling | Level/filter/search, tail-follow, clear, download |
| Tests | `pages/tests.js` | Stream/activity | Configuration, actuator, burst and cover tests, results and stop |
| Simulation | `pages/simulation.js` | 20 s | Simulated gateways/devices, values, triggers, interval, teach-in, base ID, virtual devices, import/examples/activate |
| Settings | `pages/settings.js` | On demand | Backend descriptor-driven groups, locked fields, reset/save |
| Help | `pages/help.js` | On demand | Backend help catalog, search and docs links |
| About | `pages/about.js` | On demand | Versions, feature/settings state, dependencies and gateway types |

## Websocket usage by page

| Page | Commands currently used |
|---|---|
| Home | `devices/form`, `devices/list`, `devices/add`, `devices/update`, `devices/remove`, `devices/remove_all`, `gateway/form`, `gateway/remove`, `plug_and_play/run`, `plug_and_play/status`, `plug_and_play/cancel` |
| Overview | `gateways/form`, `gateways/add`, `gateways/update`, `gateways/remove`, `gateways/repair`, `gateways/scan`, plug-and-play run/status/cancel |
| Devices | device form/list/add/add_unknown/update/remove, config import/export/remove_all, bus members/read memory/cancel/teach-in/program/delete-memory |
| Control | device list, send form, send telegram, device teach-in |
| Configurations | standalone configuration list/storage/details/load/load-content/load-empty/save/import/export/delete |
| Telegrams | recent/info/statistics/subscribe/clear/import/suggestions/refresh-devices, send form/send, Grafana sync |
| Radio | radio comparison report/clear |
| Reception | reception survey |
| Logs | logs recent/level/clear |
| Settings | settings get/set/reset |
| Simulation | simulator form/preset/gateway add/remove/base-id/device add/update/remove/trigger/teach-in/activate/import |
| Shared | `integration_info`, `frontend/version`, `activity`, `bus/cancel`, onboarding consume |

## Browser storage keys

| Key | Purpose |
|---|---|
| `eltako-panel-mode` | Simple/expert mode |
| `eltako-simple-setup-open` | Simple-view setup guide fold state |
| `eltako-reception-spots` | Saved reception survey spots |

The redesign additionally requires `eltako-menu-position`; it does not exist in the baseline.

## Baseline observations

- The baseline already has the core 15-page feature surface and most existing websocket contracts.
- There is no `buses` page; bus information is distributed over Overview and Devices.
- Add, import and teach-in flows are distributed among pages rather than represented by one shared
  dialog/wizard runtime.
- The current shell has no grouped expert navigation or configurable side navigation.
- Several requirements need additive backend data (`attention/list`, decode, memory plan, settings
  import/export and richer form/import results) before the frontend can implement them correctly.
- The current source tree contains unrelated local changes from earlier work; those must remain
  untouched while the redesign is implemented.
