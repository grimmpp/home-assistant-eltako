# Eltako HA integration – Web UI implementation spec (for Codex)

2026-12-04 · Philipp Grimm

## 0 How to use this spec

This spec describes the complete web UI of the Eltako integration as it
shall be after the redesign. It is written for an implementing agent
(Codex) working in `grimmpp/home-assistant-eltako`, starting from tag
**v2.2.4**. Every existing feature listed in section 3 MUST still exist
afterwards, at least as capable as today. The click dummy (design canvas
“Eltako HA-Integration – UX-Verbesserungen & Teach-in-Wizards”) shows
the target look; where dummy and spec differ, the spec wins.

**Non-negotiable rules**

1.  **No feature loss.** Before removing or moving any control, find its
    row in the parity matrix (section 3). If a feature is not in the
    matrix, keep it where it is and add a row to the matrix in the PR
    description.

2.  **Plain JavaScript ES modules, no build step, no new runtime
    dependencies.** Keep `frontend/eltako-panel.js` as the shell and one
    module per page in `frontend/pages/`. Shared code goes to
    `frontend/lib/`.

3.  **Backend descriptors stay the source of truth.** Device forms
    (`eltako/devices/form`), settings (`eltako/settings/get`), help
    catalog (`eltako/help/catalog`), send-telegram fields
    (`eltako/send_telegram_form`) and telegram suggestions are rendered,
    never re-declared as literal lists in the frontend.

4.  **Brand tokens only.** Colours, radii and spacing come from
    `lib/styles.js` CSS variables, so light, dark and custom Home
    Assistant themes keep working.

5.  **Both runtimes.** Everything must work inside Home Assistant and in
    the standalone runtime (`window.eltakoStandalone`). Standalone-only
    pages stay standalone-only; links into Home Assistant are only
    offered where `canOpenInHa` is true.

6.  **Live state without full re-render.** Pages that show entity states
    use the entity hub (`lib/entity_hub.js`) and patch single elements.
    An open form, popup or text input must never be destroyed by a
    refresh (`isEditing` contract).

7.  **Bus safety.** Every button that talks to a bus carries
    `data-busy-block` and is disabled with a reason while a conflicting
    job runs (activity banner, section 2).

8.  **English UI text**, sentence case, short. Technical identifiers
    (EEP, addresses, entity ids) in monospace.

9.  **Escape everything** that comes from configuration, devices or
    telegrams (`escapeHtml`).

10. **Ship in small PRs** in the order of section 20; each PR passes the
    existing tests plus the acceptance criteria of the sections it
    touches.

**Notation used below**

| Notation            | Meaning                                                              |
|---------------------|----------------------------------------------------------------------|
| MUST / SHOULD / MAY | RFC 2119 strength                                                    |
| `eltako/x/y`        | websocket command of the integration                                 |
| \[keep\]            | existing behaviour, unchanged                                        |
| \[new\]             | new behaviour                                                        |
| \[changed\]         | existing behaviour, presented or wired differently                   |
| `00-00-B0-xx`       | local HA sender on a bus; `xx` = bus address of the actuator channel |

## 1 Baseline v2.2.4 and scope

The baseline is tag v2.2.4 (2026-12-04): 15 pages, 10 lib modules, about
13 700 lines of frontend code, about 100 websocket commands. The
redesign touches every page but replaces none of their capabilities.

**Existing pages (v2.2.4)**

| id               | File                    | Mode today                   | Refresh           | Purpose today                                                                                                  |
|------------------|-------------------------|------------------------------|-------------------|----------------------------------------------------------------------------------------------------------------|
| `home`           | pages/home.js           | user                         | none (entity hub) | My devices: cards by room, setup guide, detection, gateways, newly discovered                                  |
| `overview`       | pages/overview.js       | expert                       | 5 s               | HA info, areas, entities per platform, gateways + wizard, plug & play flow, serial/USB scan, unset-up gateways |
| `control`        | pages/control.js        | user+expert, standalone only | 3 s               | Entities like a dashboard, type bar, send fields                                                               |
| `devices`        | pages/devices_config.js | expert                       | 15 s              | Device hierarchy per bus + radio, memory, sender picker, add/edit/import/export, unknown block                 |
| `configurations` | pages/configurations.js | expert, standalone only      | 10 s              | Saved YAML configurations (folder, load, save as, import, export)                                              |
| `telegrams`      | pages/telegrams.js      | expert                       | live stream       | Live list, filters, send form, identify popup, CSV/JSONL export, import, Grafana sync                          |
| `radio`          | pages/radio.js          | expert                       | live stream       | Radio reception: one telegram as every gateway received it                                                     |
| `statistics`     | pages/statistics.js     | expert                       | 5 s               | Per address counters, intervals, last values, unknown, CSV                                                     |
| `reception`      | pages/reception.js      | expert                       | 3 s               | Site survey: signal per gateway and transmitter, saved spots                                                   |
| `logs`           | pages/logs.js           | expert                       | few s             | Ring buffer of the `eltako` logger, search, level, download                                                    |
| `tests`          | pages/tests.js          | expert, `enable_test_page`   | stream            | Config check, actuator, burst, cover tests                                                                     |
| `simulation`     | pages/simulation.js     | expert                       | 20 s              | Simulated gateways and devices, virtual devices on real gateways                                               |
| `settings`       | pages/settings.js       | expert                       | none              | General settings from the backend descriptor                                                                   |
| `help`           | pages/help.js           | user+expert                  | none              | Catalog: devices, gateways, platforms, EEPs, docs                                                              |
| `about`          | pages/about.js          | user+expert                  | none              | Versions, features with live setting state, dependencies                                                       |

**Shared modules (v2.2.4)**: `activity.js` (activity banner), `api.js`
(websocket client), `bus_scan.js` (per-bus scan rows + cancel),
`details.js` (details popups, `renderModal`, open HA device page),
`entity_hub.js` (live entity states), `form.js` (device forms from
descriptors), `sender_gateway.js` (which gateway switches an actuator),
`styles.js` (tokens), `telegram_form.js` (EEP fields for sending),
`utils.js` (icons with glyph fallback, decoded-value chips).

**General settings (v2.2.4)**, groups from `config/general_settings.py`:

| Group         | Settings                                                                                                                    |
|---------------|-----------------------------------------------------------------------------------------------------------------------------|
| general       | fast_status_change, show_dev_id_in_dev_name                                                                                 |
| plug_and_play | plug_and_play, plug_and_play_interval                                                                                       |
| web_ui        | enable_frontend, show_panel_in_sidebar, enable_test_page (+ enable_teach_in_buttons)                                        |
| telegram_log  | log_enocean_telegrams, filename, format, max file size, rotate days, backup count, include polling, decode EEP, buffer size |
| timeseries    | timeseries_enabled, url, token, org, bucket, measurement, grafana_url, grafana_token                                        |
| log_levels    | log_level, incoming, outgoing, unknown devices, bus messages, polling, decode errors                                        |

**In scope:** all pages above, the new pages Buses & radio and the
Add/wizard flow, new and changed websocket commands (section 16),
settings import/export. **Out of scope:** changes to eltako14bus beyond
what section 16 names, Home Assistant core, the Grafana dashboard JSON
content (only the export tags and the sync are specified).

## 2 Shell and global behaviour

The shell (`eltako-panel.js`) keeps its responsibilities: routing,
modes, shared state, live telegram subscription, activity banner, popup
outlet. It gains grouped navigation, a menu-position setting and an Add
entry that every page can open.

### 2.1 Header \[changed\]

- Left: HA menu button (`ha-menu-button`, fallback ☰ firing
  `hass-toggle-menu`) \[keep\], then the **access-point-network icon**
  (`mdi:access-point-network`, glyph fallback) and the title **“ELTAKO
  EnOcean Tool”** \[keep – the dummy’s “E” square is NOT used\], version
  `vX.Y.Z` with the pre-release tag \[keep\].

- Right: Eltako logo (`img/eltako-logo.svg`, png fallback) \[keep\],
  watermark behind the page \[keep\], mode switch Simple \| Expert
  \[keep\].

- Below the header, in this order: page title + subtitle +
  `renderStatus` \[keep\], **activity banner** \[keep\], page toolbar
  \[keep\], content.

### 2.2 Modes and pages \[keep + changed\]

| Mode            | Pages (nav order)                                  |
|-----------------|----------------------------------------------------|
| Simple (`user`) | My devices, Control (standalone only), Help, About |
| Expert          | grouped, see 2.3                                   |

- Mode stored in `localStorage["eltako-panel-mode"]`; default `user` in
  HA, `expert` in standalone \[keep\].

- A bookmarked hash `#/<page>` wins over the stored mode \[keep\]. New
  page ids: `buses` (Buses & radio). The old id `overview` stays valid.
  Unknown ids fall back to the mode’s home page.

- `page.visible(ctx)` hooks and `page.badge(ctx)` \[keep\] (e.g. Tests
  hidden when `enable_test_page` is off).

### 2.3 Expert navigation groups \[new\]

| Group    | Pages                                                         |
|----------|---------------------------------------------------------------|
| OPERATE  | Overview, Devices, Buses & radio, Control\*, Configurations\* |
| DIAGNOSE | Live telegrams, Radio reception, Reception, Statistics, Logs  |
| TOOLS    | Tests, Simulation                                             |
| SYSTEM   | Settings, Help, About                                         |

\* standalone only. A group header is shown only if at least one of its
pages is visible.

### 2.4 Menu position \[new\]

- Setting `ui_menu_position` with values `top` \| `side`, group
  `web_ui`, default `top` (today’s layout). A per-browser override is
  stored in `localStorage["eltako-menu-position"]`; the browser value
  wins.

- **top**: today’s horizontal bar, groups separated by a thin divider
  and a small group label; horizontal scroll on narrow screens keeps its
  scroll position across re-renders \[keep\].

- **side**: vertical nav, 220 px wide, group labels in caps, active page
  highlighted; collapses to the top bar below 700 px width.

- Changing the setting re-renders the shell without page reload; the
  open page keeps its state.

### 2.5 Shared runtime behaviour \[keep\]

- `eltako/frontend/version` poll every 5 s; a changed version triggers a
  full reload.

- Live telegrams via `eltako/telegram_log/subscribe`, buffer max 500 in
  the shell; every page gets `onTelegram` (flash of rows/cards).

- Notice “EnOcean telegram recording is disabled” with the way to enable
  it where a page needs recording.

- Activity banner (`lib/activity.js`): polls `eltako/activity`, lists
  running jobs with progress, since-when and the reason to wait; per-bus
  cancel and “cancel all” (`eltako/bus/cancel`); `applyBusyLocks`
  disables every element with `data-busy-block` whose token matches a
  running job and sets its tooltip to the reason.

- Popups: `renderModal` + `bindModal` from `lib/details.js`; every
  `aside.modal-overlay` is moved into the shell’s outlet; close via ×,
  Close button, click on backdrop, and **Esc** \[new\].

- Entity hub: pages register entity ids and patch only their
  chips/buttons.

- `isEditing()` contract: while it returns true, the shell does not
  re-render the page content.

### 2.6 Global Add entry \[new\]

- `ctx.openAdd(options)` opens the Add dialog (section 5) from any page.
  Options: `{ product?, address?, gatewayId?, suggestion?, wizard? }`.
  Existing entry points (`+ Add device` on home, devices, statistics,
  telegrams identify popup, unknown block) MUST call it with the data
  they have today, so the prefill they provide today is not lost.

## 3 Feature parity matrix

Every row is a feature of v2.2.4 that MUST survive. “New place” says
where it lives after the redesign; “same” means the page keeps it in
place. A PR that touches a page ticks its rows in the PR description.

| ID  | Today (page)     | Feature                                                                                                                       | New place                                         | Note                                                   |
|-----|------------------|-------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------|--------------------------------------------------------|
| H1  | home             | Cards per device, grouped by room, “Without room” last                                                                        | My devices                                        | grouping extended: room → floor fallback (4.3)         |
| H2  | home             | Chip is the switch (light/switch/cover toggle by clicking the state chip)                                                     | same                                              |                                                        |
| H3  | home             | Explicit buttons (cover up/stop/down, on/off)                                                                                 | same                                              |                                                        |
| H4  | home             | Live state via entity hub, no periodic reload                                                                                 | same                                              |                                                        |
| H5  | home             | Card flashes and “last reported” updates on telegram                                                                          | same                                              |                                                        |
| H6  | home             | Rename (name + room with HA area suggestions)                                                                                 | gear popup → General                              |                                                        |
| H7  | home             | Remove device (with confirm)                                                                                                  | gear popup                                        |                                                        |
| H8  | home             | Teach-in popup per actuator: gateway picker + teach-in / write                                                                | gear popup → Teach-in                             | uses `eltako/devices/sender_gateway`                   |
| H9  | home             | Details popup (address, profile, gateway, sender, entities, activity, source)                                                 | gear popup → Details                              |                                                        |
| H10 | home             | “Open in Home Assistant” inside details                                                                                       | house icon on card + inside popup                 | only where `canOpenInHa`                               |
| H11 | home             | Initial Setup guide, 4 steps with done-ticks, fold state in localStorage                                                      | My devices, top                                   | step 4 default gateway kept                            |
| H12 | home             | Step 2 “Search devices & teach in” (plug & play run, `rescan_bus`)                                                            | same + Add dialog                                 |                                                        |
| H13 | home             | Step 4 “Use for all devices” (default gateway for everyday use)                                                               | same                                              |                                                        |
| H14 | home             | Automatic detection progress + report                                                                                         | same                                              | per-bus rows via banner                                |
| H15 | home             | Gateways as cards incl. configured-but-not-set-up                                                                             | same                                              |                                                        |
| H16 | home             | Newly discovered addresses with one-click add (prefilled from suggestions)                                                    | same + Attention filter                           |                                                        |
| H17 | home             | Toolbar: search, Import… (.eodm .xml .yaml, multiple), Export YAML, Remove all & search again, + Add device                   | toolbar: search, + Add, More menu                 | Import routes through Add dialog G3/G4 but keeps .eodm |
| H18 | home             | Remove all & search again: one confirm, waits for gateways, then full search                                                  | More menu                                         | REMOVE typing added (5.9)                              |
| O1  | overview         | Home Assistant info, areas, entities per platform                                                                             | same                                              |                                                        |
| O2  | overview         | Gateways list + gateway wizard (add/edit/remove/repair)                                                                       | same; also Buses & radio                          |                                                        |
| O3  | overview         | Plug & play switch + 3-stage flow + reports + candidates to confirm                                                           | same                                              |                                                        |
| O4  | overview         | Serial ports / USB scan table (by-id path, chip id, descriptor)                                                               | same                                              |                                                        |
| O5  | overview         | Configured gateways without port / not set up: set up again or remove                                                         | same + attention list                             |                                                        |
| O6  | overview         | Toolbar Import / Export YAML                                                                                                  | same                                              |                                                        |
| D1  | devices          | Hierarchy per bus (positions, channels) + radio section                                                                       | same                                              | Buses & radio adds the overview, does not replace      |
| D2  | devices          | Columns incl. Taught in, Sender, Last seen, Telegrams; sort; filter; only never reported                                      | same                                              |                                                        |
| D3  | devices          | Sender picker per row (switched by)                                                                                           | same                                              |                                                        |
| D4  | devices          | Scan bus & read memory per gateway, per-bus progress, cancel                                                                  | same + Buses & radio                              |                                                        |
| D5  | devices          | Check & teach in configured senders                                                                                           | same + Buses & radio                              |                                                        |
| D6  | devices          | Program another gateway (FAM14 only)                                                                                          | same                                              |                                                        |
| D7  | devices          | Memory side panel, delete memory line                                                                                         | same                                              |                                                        |
| D8  | devices          | Teach-in relations highlight on row click                                                                                     | same                                              |                                                        |
| D9  | devices          | Add gateway module found on bus (opens gateway wizard prefilled)                                                              | same                                              |                                                        |
| D10 | devices          | Unknown block with candidates, + add, + keep as unknown, copy yaml                                                            | same                                              |                                                        |
| D11 | devices          | Add/edit popup from backend descriptor, device template, edit type                                                            | same; Add dialog delegates here for expert fields |                                                        |
| D12 | devices          | Import…, Export YAML, Remove all devices & gateways (confirm + optional backup)                                               | same                                              |                                                        |
| C1  | control\*        | Entities by area, type bar, send fields, teach-in                                                                             | same                                              | standalone                                             |
| K1  | configurations\* | Folder, list, load, save as, import, export, details, delete                                                                  | same                                              | standalone                                             |
| T1  | telegrams        | Live list (11 columns), filters, pause, only unknown                                                                          | same                                              |                                                        |
| T2  | telegrams        | Send form: EEP fields / profile teach-in / ELTAKO teach-in / raw ESP2                                                         | same + live values (9.3)                          |                                                        |
| T3  | telegrams        | Identify popup for unknown address + Add                                                                                      | same                                              |                                                        |
| T4  | telegrams        | Export CSV / JSONL, Import telegrams, Clear, Sync dashboards, status pills                                                    | same                                              |                                                        |
| R1  | radio            | Gateway comparison (window, sender, views, all tables), Export CSV, Reset                                                     | same                                              |                                                        |
| S1  | reception        | Survey per gateway + links table + saved spots + CSV                                                                          | same                                              |                                                        |
| ST1 | statistics       | Counters, columns, only unknown, refresh known, CSV, identify popup                                                           | same + Grafana section                            |                                                        |
| L1  | logs             | Level select, show filter, search, download, clear, tail-follow                                                               | same                                              |                                                        |
| TE1 | tests            | Config check, actuator, burst, cover tests, log, results, stop                                                                | same                                              |                                                        |
| SI1 | simulation       | Gateways, devices, values, trigger, interval, teach-in, base id, virtual devices on real gateways, import, examples, activate | same + improvements (13)                          |                                                        |
| SE1 | settings         | Groups from descriptor, locked, reset, save; live apply                                                                       | same + import/export + UI group                   |                                                        |
| HE1 | help             | Catalog tables + docs, search                                                                                                 | same                                              |                                                        |
| A1  | about            | Versions, features with live setting state, dependencies, gateway types                                                       | same                                              |                                                        |

## 4 Simple view – My devices (`home`)

My devices shows **every configured device** (no sampling, no “N
shown”), keeps all home.js behaviour (H1–H18) and adds KPI row, filter
chips, kind sub-groups, attention states and two icons per card.
Reference data set: the anonymised “Musterhaus” installation (3 PCT14
buses + USB300, 201 devices).

### 4.1 Page order (top to bottom)

1.  **Toolbar**: search input (`simple-filter`) \[keep\] · spacer · **+
    Add** (primary, opens the Add dialog) \[changed from “+ Add
    device”\] · **More ▾** menu \[new\] with: Import PCT14 / EODM /
    YAML… · Export configuration (backup) · Restore a backup… ·
    separator · Remove all & search again… (danger,
    `data-busy-block="any"`).

2.  **Initial Setup** guide \[keep H11–H13\]: `<details>` with 4 steps
    and `done/4`, fold state in
    `localStorage["eltako-simple-setup-open"]`, open by default when no
    device exists.

3.  **Detection card** \[keep H14\] while plug & play runs: stage text,
    devices added so far; no own progress bar (banner shows per-bus
    rows).

4.  **KPI row** \[new\], 4 tiles: devices set up · need attention (click
    = Attention filter) · reported today · gateways connected `n/m`
    (amber if n \< m, tooltip names the offline gateways).

5.  **Filter chips** \[new\]: All · Needs attention · Lights · Switches
    · Shutters · Heating · Sensors & weather · Push buttons · Other.
    Each chip shows its count; chips with count 0 are hidden (except
    All). One chip active at a time; state in `ctx.state.simpleKind`.

6.  **Device groups** (4.3).

7.  **Gateways** cards \[keep H15\].

8.  **Newly discovered** \[keep H16\].

### 4.2 Search and filter

- Search matches (case-insensitive substring) name, room, group label,
  product/model, address, external address, entity ids. Typing filters
  without re-rendering the toolbar (focus stays).

- Filter chip and search combine (AND). A group with no hits is hidden;
  if nothing matches show “No device matches ‘…’”.

- **Needs attention** = any card in an attention state (4.5).

### 4.3 Grouping

- **Level 1 – room.** Devices with an HA area are grouped by area,
  sorted like HA areas. Devices without area: grouped by **bus** (the
  gateway that owns the address, label = gateway name, e.g. “Bus EG ·
  FAM14 FF-D0-10-00”) or, for wireless devices without area, “Wireless ·
  \<gateway\>”. A hint above the groups says “No rooms assigned yet –
  grouped by bus. Assign rooms” when more than 50 % have no area.

- **Level 2 – kind** inside a group when the group has more than 12
  devices: Heating, Shutters, Lights, Switches, DALI groups, Weather,
  Sensors, Push buttons, Other (headings with count).

- **Collapsed by default:** a kind block whose devices are channels of
  one multi-channel module with ≥ 8 channels and of which none has ever
  reported (typical FD2G14 with 16 DALI groups). Button “Show N” /
  “Hide”; state per block in memory, not persisted. A search hit inside
  forces it open.

- Each level-1 group header: name, “x of y devices”, **Collapse/Show**
  toggle, optional **group banner** (4.6).

### 4.4 Card

| Part        | Content                                                          | Rule                                  |
|-------------|------------------------------------------------------------------|---------------------------------------|
| Title       | device name (ellipsis, full name in `title`)                     |                                       |
| Sub line    | product · channel, or “wireless via \<gateway\>”                 | from catalog/config                   |
| State chip  | live state; **click toggles** for light/switch/cover \[keep H2\] | `data-entity` for hub patching        |
| Gear icon   | opens the device popup (4.7)                                     | `aria-label="Settings of <name>"`     |
| House icon  | opens the HA device page (`openHaDevicePage(ha_device_id)`)      | hidden when not `canOpenInHa`         |
| Controls    | by platform (table below)                                        | disabled + reason in attention states |
| Status line | “Last reported …” / attention text                               | updated by `onTelegram` \[keep H5\]   |

| Platform          | Controls                                                                                                              |
|-------------------|-----------------------------------------------------------------------------------------------------------------------|
| light (switching) | Turn on / Turn off                                                                                                    |
| light (dimmable)  | toggle + brightness slider 0–100 % (sends on release)                                                                 |
| switch            | Turn on / Turn off                                                                                                    |
| cover             | Up · Stop · Down; chip shows Open / Closed / n %                                                                      |
| climate           | − / + target in 0.5 °C steps (range from entity), current temperature in chip; HVAC mode select if more than one mode |
| sensor            | main value in chip, secondary values in the status line (e.g. “52 % · feeds FHK14 Schlafen”)                          |
| binary_sensor     | state chip only                                                                                                       |
| button / event    | last press in status line; “Switches directly: …” from memory relations                                               |
| select            | dropdown                                                                                                              |

### 4.5 Card states

| State               | Condition (source)                                                           | Chip / border                                                  | Status line + action                                                        |
|---------------------|------------------------------------------------------------------------------|----------------------------------------------------------------|-----------------------------------------------------------------------------|
| OK                  | default                                                                      | state colours                                                  | Last reported …                                                             |
| Not controllable    | actuator whose HA sender is not in its memory (`sender_taught_in === false`) | amber chip “Not controllable”, amber border, controls disabled | “HA sender 00-00-B0-xx not taught in” · Teach in (gear popup, Teach-in tab) |
| Unavailable         | gateway of the device not connected                                          | grey chip, card 70 % opacity                                   | “\<gateway\> not connected”                                                 |
| Never reported      | no telegram since setup                                                      | grey chip “Never reported”                                     | –                                                                           |
| Weak signal         | ESP3 gateway, average RSSI \< −80 dBm                                        | amber dot next to chip                                         | “Weak signal −86 dBm”                                                       |
| Travel time default | cover with `time_closes`/`time_opens` from defaults                          | normal                                                         | “Travel time not measured – 25 s used” · link Measure (Wizard B2)           |
| From YAML           | device declared in configuration.yaml                                        | lock icon in title                                             | rename/remove disabled with reason                                          |

### 4.6 Group banners

- **Gateway offline** (all devices of the group behind a disconnected
  gateway): red banner “The \<gateway\> is not connected. N devices show
  as unavailable.” · Connect gateway (opens Overview gateway wizard).
  Wireless devices of other gateways in the group stay usable and are
  said to be.

- **Senders missing** (≥ 1 actuator Not controllable): amber banner
  “Home Assistant cannot control N actuators yet” · **Teach in all**
  (calls `eltako/bus/teach_in_senders` for that gateway,
  `data-busy-block="bus"`).

### 4.7 Device popup (gear)

One popup, three sections, built on `renderModal` \[changed: unifies
today’s rename, teach-in and details popups\]:

1.  **General**: Name, Room (HA areas as suggestions, free text allowed)
    \[keep H6\]. YAML devices read-only with lock notice.

2.  **Teach-in** (actuators only): today’s teach-in popup content \[keep
    H8\] – gateway picker (`renderSenderPicker`), sender address, state
    chip “Sender taught in / Not taught in”, button **Teach in now /
    again**; bus actuator = write via FAM14, wireless = put device in
    learn mode then send. For covers: “Measure travel time” (Wizard B2).

3.  **Details** (collapsible, open on request): address, external
    address, connection (bus + address or wireless + gateway + dBm),
    profile (EEP + sender EEP), last reported, source (web UI / YAML /
    imported file), entities with state \[keep H9\].

Footer: **Remove…** (confirm) \[keep H7\] · “All settings in the expert
view” (Devices page, row focused) · **Open in Home Assistant** \[keep
H10\] · Cancel · Save. Esc/backdrop close without saving.

### 4.8 Acceptance criteria

- All configured devices are rendered (201 for the reference set); no
  hard-coded sample.

- Clicking a light chip toggles the light; the chip updates within 1 s
  via the entity hub without re-rendering the page.

- Rename, remove, teach-in, details and open-in-HA work from the gear
  popup for every card.

- Typing in search keeps focus and filters within 100 ms for 500
  devices.

- The setup guide, detection card, gateways and newly discovered
  sections behave as in v2.2.4.

- Not controllable / Unavailable states match backend data; their
  controls are disabled with a reason.

- Collapsed DALI blocks open on “Show N” and on a search hit inside.

## 5 Add dialog and wizards

One **Add** dialog replaces the separate “Add device” and “set up
installation” entries; it routes to a wizard and never asks for an EEP
up front. The existing descriptor form (D11) stays reachable from every
wizard as “Enter manually (expert)”, so nothing that can be configured
today becomes unreachable.

Implementation: new module `frontend/lib/wizards/` with one file per
wizard and a shared `wizard_shell.js` (stepper, Back/Next, Esc,
`isEditing` true while open). Wizards render inside `renderModal` (width
1040 px, max-height 92 vh, scrolling body).

### 5.1 Add dialog

| Zone                 | Content                                                                                                                         | Action                                          |
|----------------------|---------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------|
| Search               | “Search product, e.g. FSR61, FT55, FAM14” + chips Push button · Window contact · Light · Cover · Heating · All sensors & EEPs › | catalog from `eltako/devices/form`              |
| A whole installation | Read FAM14 via USB (G1) · Import PCT14 / EODM / YAML (G3) · Restore a backup (G4)                                               | first on a fresh install                        |
| Single devices       | Push button or sensor (A) · Wireless actuator (B) · Series 14 actuator (C)                                                      |                                                 |
| Not sure             | “Press a button on the device” (A in listen mode)                                                                               |                                                 |
| Footer               | Another gateway… (G2) · Enter manually (expert)                                                                                 | G2 = existing gateway wizard; manual = D11 form |

Routing rules: product category `sender` → A; wireless actuator → B (tab
of that product); series 14 → C; gateway → G2; no gateway configured →
only G1/G3/G4/G2 enabled, others say “Connect a gateway first”. Listen
mode routes by RORG: F6 → A (rockers), D5 → A (contacts), A5 with LRN
bit 0 → A with EEP from FUNC/TYPE, known address → “Already set up as
…” + Details.

### 5.2 Wizard A – push button or sensor

1.  **Listen** (60 s countdown, live list of unknown senders from the
    telegram stream). 2. **Detected**: decoded meaning + candidates from
    `eltako/telegram_log/suggestions` (all candidates with verdict). 3.
    **Product**: radio list, link “All sensors & EEPs ›” (5.3). 4.
    **Finish** (5.8). Backend: `eltako/devices/add`.

### 5.3 Sensor picker

- Tabs **By product** / **By EEP**; lists only from the catalog
  (`eltako/devices/form`), never static.

- Right column: received telegrams, newest first; unkept rows fade after
  10 s and disappear after 15 s; **Keep this one** holds exactly one
  (holding another releases the first).

- For the held telegram and each list entry: decoded values via
  `eltako/telegram_log/decode` \[new\] and a verdict: fits · unlikely ·
  out of range · cannot decode · wrong type. “Only matching” hides
  non-fitting entries. Selecting a non-fitting entry is allowed: “Use
  anyway – it may come from another sensor”.

### 5.4 Wizard B – wireless actuator

One tab per product family, each with its own teach-in telegram, test
and expected feedback (section 18). Steps: product · gateway (only
transmitting gateways; sender = base ID + free offset, shown) · reset &
learn mode (device-specific text and picture) · send teach-in
(`eltako/devices/teach_in`) · test (“Did it switch?” Yes/No →
troubleshooting) · operating mode · Finish. Products without teach-in
support (FMZ61 today) are listed but marked “manual teach-in only”.

### 5.5 Wizard B2 – cover travel time

Drive fully down → Start (sends up) → user presses “Stop – it is at the
top” (stopwatch) → same downwards → store `time_opens`/`time_closes`
(`eltako/devices/update`). Alternative: run the cover test of the Tests
page with these covers preselected.

### 5.6 Wizard C – series 14 actuator

Tabs **Found on your bus** (unconfigured positions from
`eltako/bus/members`) and **All series 14 devices** (catalog). Steps:
pick · learn mode with PCT14 key function (expert) · optional
MemorySession plan (`eltako/bus/memory_plan` \[new\]) · write HA sender
(`eltako/bus/teach_in_senders`) · test · Finish.

### 5.7 Installation wizards G1–G4 and Review

| Wizard                | Steps                                                                                                                                         | Backend                                                                                                                                 |
|-----------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| G1 Read FAM14 via USB | Prepare (rotary switch 2, cable) → Connect (port found, base ID) → Scan (live per-bus rows, cancel keeps found) → Read memories → Review      | `eltako/potential_usb_ports`, `eltako/gateways/add`, `eltako/bus/members` (scan), `eltako/plug_and_play/run` with `dry_run` \[changed\] |
| G2 Another gateway    | existing gateway wizard (type, port/host, base ID, `bus_gateway_id` for a gateway on the same bus)                                            | `eltako/gateways/form`, `/add`                                                                                                          |
| G3 Import files       | Upload **one or more** .xml (PCT14), .eodm, .yaml → per-file preview (modules, devices, notes) → gateway per file (existing / new) → Review   | `eltako/config/import` `dry_run: true`, multiple `content`                                                                              |
| G4 Restore backup     | One or more backup files → mode Extend (default) / Delete first (checkbox “I understand”) → port check (“use /dev/ttyAMA10 instead”) → Review | `eltako/config/import`, `eltako/config/remove_all` only after confirm                                                                   |

**Review** (shared): summary counts; table Device · Becomes · Name
(editable, prefilled from PCT14 descriptions or device type) · Room;
state per row New / Changed / Unchanged / Conflict; notes (skipped
FGW14/FTD14, default travel times, unknown senders, already imported
bus); option “Teach in HA senders now”; primary button names the effect
(“Import 61 devices”). Nothing is written before this button.

### 5.8 Finish

Name (prefilled product + room), room, the card exactly as it will
appear in My devices, **Done** / **Add another**. No “Create
automation”.

### 5.9 Remove all & search again

Confirm dialog states count, what survives (YAML devices, actuator
memories), duration and bus lock; requires typing **REMOVE**; offers
“Export backup first”. Then the v2.2.4 sequence \[keep H18\]: remove,
wait for gateways (bounded), full search with `rescan_bus`.

### 5.10 Acceptance criteria

- Every prefill path of v2.2.4 (unknown address, bus channel,
  suggestion) opens the right wizard step with the same data.

- .eodm, .xml, .yaml, several files at once are accepted by G3.

- No configuration change happens before Review is confirmed.

- “Enter manually (expert)” opens the D11 form with whatever the wizard
  already knows.

## 6 Expert – Overview (`overview`)

Overview keeps every v2.2.4 section (O1–O6) and gets a status headline
and an attention list on top, so an expert sees in one screen whether
the installation works.

**Order**

1.  **Status headline** \[new\]: green/amber/red card – “Everything
    works” / “N things could be better” / “N problems”; second line:
    gateways connected `n/m`, device count, last telegram age, errors in
    24 h (from `eltako/logs/recent` level ≥ error). Button Open logs.

2.  **KPI tiles** \[new\]: gateways `n/m` · devices + entities ·
    telegrams/min (polling excluded) · addresses heard but not
    configured.

3.  **Needs your attention** \[new\]: one row per finding, each with
    exactly one action. Sources and actions:

| Finding                             | Source                                                      | Action                                   |
|-------------------------------------|-------------------------------------------------------------|------------------------------------------|
| Gateway not connected               | `integration_info.gateways[].connected`                     | Buses & radio (that bus)                 |
| Gateway configured but not set up   | `gateways_not_set_up`                                       | Set up again / Remove (O5)               |
| Actuators without HA sender         | `devices[].sender_taught_in === false`, grouped per gateway | Teach in (`eltako/bus/teach_in_senders`) |
| Covers with default travel time     | device config                                               | Measure (B2 / cover test)                |
| Unknown sender in a memory          | bus members `unknown`                                       | Identify (telegrams popup)               |
| Addresses heard, not configured     | `statistics.unknown_devices`                                | Review (Add dialog)                      |
| Weak wireless actuator (\< −80 dBm) | reception survey                                            | Measure reception                        |

4.  **Plug & play** flow \[keep O3\]: switch (stores `plug_and_play`), 3
    stage tiles (Gateway · Bus · Devices) with state colours, per-bus
    scan rows, candidates needing confirmation, Detect now / Detect +
    re-read all buses / Cancel detection, folded result blocks remember
    open state.

5.  **Gateways** \[keep O2\]: list with state, type, port/host, base ID,
    protocol, telegram rate; + Add gateway, edit, remove, repair; button
    “Buses & radio”.

6.  **Configured gateways without port / not set up** \[keep O5\].

7.  **Serial ports / USB scan** \[keep O4\]: Stable path (by-id), USB
    descriptor, chip ID, suggested device type, used by.

8.  **Home Assistant**, **Areas**, **Entities per platform** \[keep
    O1\].

Toolbar \[keep O6\]: Import… (.eodm .xml .yaml, multiple) · Export YAML
· **+ Add** \[new, opens Add dialog\].

**Acceptance:** every finding row disappears once its cause is fixed
(next 5 s refresh); every v2.2.4 overview control still exists.

## 7 Expert – Devices (`devices`)

The Devices page stays the complete configuration tool (D1–D12) with all
of today’s columns, actions and the hierarchy per bus. Changes are
limited to quick filters, the shared device popup and the Add dialog
entry.

**Kept exactly \[keep\]**

- Hierarchy like the EnOcean Device Manager: one section per bus gateway
  (positions, channels, gateway modules at their position, FTS14EM
  inputs, configured devices not seen on the bus) and one radio section
  (wireless gateways + devices with wireless address + sensors found in
  memories).

- Columns: Address, Name, EEP, Platform, Area, Gateway, Sender (picker
  “switched by”), Taught in, Source, Last seen / Last reported,
  Telegrams, Possible EEPs / devices for unknown; sortable
  (`${label}${arrow}`); newest-first default for activity columns.

- Per bus heading: details, scan bus & read memory (per-bus progress
  row, cancel), check & teach in configured senders, program another
  gateway (FAM14 only), “what is in the actuators” summary per gateway.

- Row: flash on telegram, click highlights teach-in relations (green),
  details popup, edit, edit type, program, memory side panel with delete
  memory line.

- Unknown block: candidates per EEP grid, + add, + keep as unknown, copy
  yaml, copy all as yaml.

- Add/edit popup from `eltako/devices/form` with device template
  prefill; Cancel/×/backdrop drop the typed values.

- Toolbar: filter, only never reported, Import… (.eodm .xml .yaml
  multiple), Export YAML, Remove all devices & gateways (confirm +
  optional backup).

**Added \[new\]**

- Quick filter chips above the table: All · Configured · Found, not
  configured · Never reported · Sender not taught in · From YAML
  (counts; combine with the text filter).

- “+ Add” opens the Add dialog; “Enter manually” inside it returns to
  this page’s popup.

- The row “details” button opens the same device popup as the simple
  view’s gear (4.7) with the Details section open; the house link stays
  inside.

- Deep link `#/devices?address=00-00-00-24&gateway=4` scrolls to and
  highlights the row (used from Buses & radio and the simple popup).

**Acceptance:** a diff of visible controls per row between v2.2.4 and
the new page shows no removal.

## 8 Expert – Buses & radio (`buses`) \[new\]

Buses & radio answers three questions on one page: which devices share a
bus, which are decentral by radio, and through which gateways Home
Assistant reaches each of them. Several gateways can sit on one bus
(FAM14 + FGW14 / FGW14-USB / FTD14); the page MUST show them together.
It adds a view, it does not take functions away from Devices or
Overview.

### 8.1 Layout

1.  **Tab bar**: one tab per bus (“Bus EG · 61”), one per radio-only
    gateway (“USB300 · 4 wireless actuators”), and **All devices as a
    list**. Search input (device, room, address). Legend of the sender
    dot.

2.  **KPI tiles**: buses · gateways connected `n/m` · bus modules +
    channels (+ skipped gateway modules) · wireless devices (sensors,
    buttons, actuators) · need attention.

3.  **Topology diagram** (SVG, generated): Home Assistant → each gateway
    (connection label `USB0`, `LAN`, “not connected” dashed red) → its
    bus box (name, module count, module summary) and a “Wireless” cloud
    with counts; dashed purple lines from every radio-capable gateway to
    the cloud.

4.  **Selected tab content** (8.2 or 8.3) + **side panel** (8.4).

### 8.2 Bus tab

- **Header**: “Bus \<label\>”, chip RS485 · series 14, connection state
  chip, source (“from Musterhaus_EG.xml” or “bus read 22:39”),
  module/device counts. Actions: Scan bus & read memories
  (`eltako/bus/members` scan, `data-busy-block="bus"`), Teach in HA
  senders (`eltako/bus/teach_in_senders`); when not connected: **Connect
  gateway…** (gateway wizard with this base ID prefilled).

- **Gateways on this bus**: card for the FAM14 (name, port, ESP2, base
  ID, rate, “bus master · receives radio”) and one card per further
  gateway on the bus: configured gateways with `bus_gateway_id` = this
  FAM14 and gateway modules found at a bus position (FGW14, FGW14-USB,
  FTD14). Unconfigured modules offer **Set up as gateway…** (FGW14 /
  FGW14-USB) or say “not a gateway for Home Assistant” (FTD14). When
  several configured gateways share the bus, a select “Commands go out
  through” sets the default sending gateway of this bus \[new setting
  per bus, see 16\].

- **Module rail** (sorted by bus address): one tile per module: address
  range (`36` or `4–19`), product, subtitle (channel names / “16 DALI
  groups” / “weather station” / “bus gateway module”), sender dot (green
  taught in · amber missing · grey unknown). Width 2 for modules with ≥
  16 channels.

- **Wireless around this bus**: two tables built from the memories of
  this bus’s actuators and the statistics: sensors (address, type + EEP,
  taught into rooms, heard by = chips per gateway with dBm for ESP3,
  “FAM14 ✓” for ESP2) and push buttons (address, type from key function,
  switches directly, heard by). A sender taught into several actuators
  gets a chip “controls N heating actuators”. Unknown senders in
  memories (address class not importable, e.g. `00-00-18-01`) appear as
  an amber row with **Identify**.

### 8.3 Radio gateway tab (USB300, FAM-USB, LAN)

Cards: gateway (name, port, ESP3), base ID + used offsets (“+01 … +04 of
128”), hears (transmitter count, dBm range), bus: none. Table
**Decentral actuators switched through this gateway**: device, product
(+ feedback EEP), actuator ID, HA sender (+ sender EEP), floor/room,
teach-in state (taught in / not taught in → Wizard B), signal. Note:
these actuators keep working while a FAM14 is offline. Actions: + Teach
in wireless actuator (Wizard B, this gateway preselected), Measure
reception.

### 8.4 Side panel

Module selected: bus + address range + software version; product +
description; note (what the import does with it); channel table: Ch ·
name + local address + taught-in senders (address – key function) · HA
sender. FD2G14 shows the first 4 groups and “+ 12 more”. Buttons: Teach
in HA sender, Read memory, Open in Devices (deep link). Gateway
selected: today’s gateway details (`gatewayDetails`). On the radio tab
the panel is hidden.

### 8.5 List tab

One table of all devices: Device, Module, Address, Connection (chip “Bus
EG · 36” / “wireless · USB300”), Platform · EEP, HA sender (✓ / missing
/ unknown). Sortable, filtered by the search.

### 8.6 Acceptance criteria

- With the three Musterhaus PCT14 files imported and a USB300
  configured, the page shows 3 bus tabs + 1 radio tab, 60 modules, 26
  wireless senders and 4 wireless actuators.

- FGW14 and FTD14 at addresses 1 and 3 appear under “Gateways on this
  bus”, not as devices.

- A gateway with `bus_gateway_id` set appears on the same bus as its
  FAM14.

- Scan, teach-in and connect actions respect `data-busy-block` and the
  activity banner.

- Every module tile and list row deep-links into Devices.

## 9 Expert – Live telegrams (`telegrams`) \[keep + extend\]

The page stays functionally identical to v2.2.4 (T1–T4). Layout, column
order, filters, colours and keyboard behaviour MUST NOT change unless
listed under 9.4.

### 9.1 Kept as is

| Item      | Behaviour (unchanged)                                                                                                                                                                                                                 |
|-----------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Stream    | `eltako/telegrams/subscribe`, shell buffer 500, newest on top, pause/resume, clear                                                                                                                                                    |
| Columns   | Time · Direction (rx/tx) · Gateway (full name “EnOcean Gateway - fam14 (Id: 0)”) · Message type (`RPSMessage`, `Regular4BSMessage`, …) · Address · Device · Data (dash separated) · Status (`0x30`) · dBm (ESP3 only, empty for ESP2) |
| Filters   | Gateway, direction, message type, address/device text, “only unknown senders”                                                                                                                                                         |
| Row click | Detail drawer: raw frame, decoded fields, EEP, device link; **Identify** for unknown senders                                                                                                                                          |
| Send form | Gateway, message type, sender, destination/data, status; Send                                                                                                                                                                         |
| Export    | CSV of the filtered buffer                                                                                                                                                                                                            |

### 9.2 Send form – live preview \[new\]

- Under the form, a **frame preview** recomputes on every input change:
  ESP2 frame for FAM14 / FGW14 (`A5 5A`, header `0B`, ORG, 4 data, 4 ID,
  status, checksum = low byte of sum of bytes 3–13) or ESP3 frame for
  USB300 / LAN (`55`, header, CRC8-H, data, optional data, CRC8-D; poly
  0x07).

- **Prefill from selected telegram**: when the user clicks a row and
  chooses “Use in send form”, the form takes over gateway, type, sender,
  data and status.

- **Values only in range**: each decoded field (e.g. temperature 0–40 °C
  for A5-10-06, dim 0–100 %) is shown next to its input only when the
  raw value maps into the EEP range; otherwise the field shows “out of
  range” and Send stays enabled but warns. Fields without an EEP mapping
  show raw hex only.

- Validation errors: wrong length, non-hex chars, sender not owned by
  the gateway (`00-00-B0-xx` on bus, base ID + offset on radio) → inline
  message, Send disabled.

### 9.3 Example frames (must round-trip in unit tests)

| Case                  | Frame                                                                     | Meaning                                             |
|-----------------------|---------------------------------------------------------------------------|-----------------------------------------------------|
| FAM14 RPS from bus    | `A5 5A 0B 05 30 00 00 00 FE F1 4A 2B 30 D4`                               | Button top pressed, sender FE-F1-4A-2B, status 0x30 |
| FWG14MS weather       | `A5 5A 0B 07 1E 5A 03 18 FF D0 10 02 00 86`                               | 4BS weather data from FF-D0-10-02                   |
| USB300 teach-in FSR61 | `55 00 0A 07 01 EB A5 E0 40 0D 80 FF 80 12 01 00 03 FF FF FF FF FF 00 18` | 4BS teach-in from HA sender FF-80-12-01             |
| USB300 FSR61 feedback | `55 00 07 07 01 7A F6 70 05 12 9A 10 30 03 FF FF FF FF 40 00 7F`          | RPS “on” from actuator 05-12-9A-10, −64 dBm         |

### 9.4 Acceptance criteria

- All columns and filters of v2.2.4 present with identical labels.

- Preview frame equals the frame actually sent (compare against tx row).

- Out-of-range values never render as a converted value.

- Buffer limit 500 and pause behaviour unchanged.

## 10 Expert – Radio reception (`radio`) and Reception (`reception`) \[keep\]

### 10.1 Radio reception (`radio`, nav label “Radio reception”, formerly “Radio coverage”)

Keep every v2.2.4 function (R1): per transmitter table with last seen,
telegram count, dBm min/avg/max per receiving gateway, repeater level,
trend sparkline; sort by worst signal; filter by gateway / room.
Changes:

- Rename the nav label only; route and storage keys stay.

- ESP2 gateways (FAM14) show “no dBm (ESP2)” instead of an empty cell.

- Thresholds stay: ≥ −70 good, −70…−85 fair, \< −85 poor; colours from
  the shared palette.

- New column “Heard by” with one chip per gateway, matching Buses &
  radio.

### 10.2 Reception (`reception`, site survey)

Keep the existing measurement flow: pick device → press button / trigger
→ collect N telegrams → show dBm per gateway + recommendation (“add
repeater”, “move gateway”). Additions: a “Measure reception” deep link
from Buses & radio and from the device details popup prefilling the
device.

### 10.3 Acceptance criteria

- No data or column lost compared to v2.2.4.

- FAM14 rows show the ESP2 hint, never 0 dBm.

- Deep links prefill the device.

## 11 Expert – Statistics & Grafana (`statistics`) \[keep + extend\]

### 11.1 Statistics table (kept)

Per device/sender: telegrams rx/tx, last seen, errors, rate per hour,
gateway. Same columns, sort and reset button as v2.2.4. Add filter
chips: bus (EG / 1.OG / 2.OG / radio), gateway, simulated yes/no.

### 11.2 Grafana section (extended)

Keep the existing link list (5 dashboards, opened via `grafana_url`,
token from settings). Add:

| Dashboard       | Panels                                                           | Source                             |
|-----------------|------------------------------------------------------------------|------------------------------------|
| Buses & radio   | telegrams per bus, per gateway, bus load %, unknown senders      | `eltako_telegrams`                 |
| Radio reception | dBm heatmap per transmitter × gateway, repeater share, loss rate | `eltako_telegrams`                 |
| Device tests    | pass/fail per test run, duration, last failure                   | `eltako_tests` \[new measurement\] |

New time-series tags written by the backend: `bus` (bus label or
`radio`), `link` (`bus` / `radio`), `gateway_type` (`fam14`,
`fgw14-usb`, `usb300`, `mgw-lan`), `simulated` (bool). Existing tags and
field names MUST stay so existing dashboards keep working. Dashboards
ship as JSON in `grafana/` and are listed only when
`timeseries.enabled`.

A simulated preview panel (embedded iframe when `grafana_url` set, else
static explanation) stays at the bottom.

### 11.3 Acceptance criteria

- Old dashboards unchanged and working.

- New tags present on every new point; no tag on old series rewritten.

- Test results written to `eltako_tests`.

## 12 Expert – Logs (`logs`) and Tests (`tests`) \[keep\]

### 12.1 Logs (L1)

Unchanged: live HA log lines filtered to `custom_components.eltako`,
level filter, text search, pause, copy, download. Log levels are still
changed in Settings → Log levels. Add a deep link “Change log level”
that opens that settings group.

### 12.2 Tests (TE1)

The page MUST mirror v2.2.4 `tests.js` exactly: visible only when
`enable_test_page` is on; list of test suites (gateway connection, bus
scan, teach-in, switching round trip, cover run, climate setpoint,
telegram decode); per test: Run, status (idle / running / passed /
failed / skipped), duration, log output; Run all; stop via the activity
banner (`eltako/bus/cancel`). Additions only:

- Results are written to time series measurement `eltako_tests` (tags:
  `suite`, `test`, `gateway`, `simulated`; fields: `passed`,
  `duration_ms`) when time series is enabled.

- A “Run against simulator” toggle selects a simulated gateway so tests
  can run without hardware.

### 12.3 Acceptance criteria

- Test page hidden when the setting is off, exactly as today.

- Every test and button of v2.2.4 present.

- Busy lock blocks parallel bus actions.

## 13 Expert – Simulation (`simulation`) \[keep + improve\]

Keep SI1: create simulated gateways (FAM14, FGW14-USB, USB300, MGW-LAN),
add simulated devices, inject telegrams, see them in Live telegrams
marked “simulated”. Improvements:

| \#   | Improvement            | Behaviour                                                                                                                             |
|------|------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| SI-a | Take over real devices | Button “Simulate the 24 devices of gateway X” copies device config into a simulated gateway (no change to the real config)            |
| SI-b | Typed fields           | Inject form uses the same EEP field editor as the send form (9.2) incl. range check and frame preview                                 |
| SI-c | Presets                | One-click telegrams per device: on/off, dim 50 %, cover up/down/stop, temperature 21 °C, window open, button A0/AI/B0/BI              |
| SI-d | Radio model            | Per simulated sender: dBm (−40…−95), repeater level 0/1/2, loss % → written into telegram meta so Radio reception shows them          |
| SI-e | Shared air             | Simulated radio telegrams reach all simulated radio gateways (and real ones are never sent to)                                        |
| SI-f | Bus answers            | Simulated FAM14 answers bus scan and memory read with configured modules, so Buses & radio and bus scan wizards work without hardware |
| SI-g | Scenarios              | Named sequences (e.g. “morning”: blinds up, lights off, heating 21 °C) with delays, start/stop, loop                                  |
| SI-h | Replay                 | Select rows in Live telegrams → “Replay in simulator” with original timing                                                            |

Safety: simulated gateways never write to a real serial port; their tx
telegrams carry `simulated=true` and an “SIM” chip everywhere.

Acceptance:

- All v2.2.4 simulation functions unchanged.

- Bus scan against a simulated FAM14 returns its module list.

- Replay keeps order and relative timing ± 50 ms.

## 14 Settings (`settings`) \[keep + extend\]

### 14.1 Kept (ST1)

All groups and fields of v2.2.4 with same keys, defaults and validation:
`general`, `plug_and_play`, `web_ui`, `telegram_log`, `timeseries`
(incl. `grafana_url`, token masked), `log_levels`. Save per group,
“Restore defaults” per group.

### 14.2 New fields

| Key                            | Group   | Type / default                       | Effect                                                                          |
|--------------------------------|---------|--------------------------------------|---------------------------------------------------------------------------------|
| `ui_menu_position`             | web_ui  | `top` \| `side`, default `top`       | Nav placement; overridden per browser by `localStorage["eltako-menu-position"]` |
| `default_send_gateway` per bus | general | gateway id, default FAM14 of the bus | Used by Buses & radio select (8.2)                                              |

### 14.3 Export settings

Button “Export settings” → modal: choose groups (default all), include
secrets (default off; tokens replaced by `"***"`), format JSON. File
name `eltako-settings-<host>-<YYYYMMDD>.json`. Content:
`{ "schema": 1, "version": "2.2.4", "exported_at": ISO, "groups": {…} }`.
Backend `eltako/settings/export`.

### 14.4 Import settings wizard \[new\]

1.  **File**: drop/select JSON (also accepts the settings part of a
    config export).

2.  **Check**: table per key: group, key, current value, new value,
    result chip: `change` · `same` · `invalid` (failed validation, with
    reason) · `locked` (e.g. secret not in file, read-only key) · `kept`
    (unticked by user) · `ignored` (unknown key / newer schema).
    Checkbox per row; group select all.

3.  **Apply**: `eltako/settings/import` with `dry_run=false`; summary +
    **Undo** (backend stores previous snapshot, `eltako/settings/import`
    with `undo=true` within the session).

Rules: never import secrets that are `***`; version newer than running →
warning, still allowed per row; log level changes take effect
immediately; settings needing a reload show “requires reload”.

### 14.5 Acceptance criteria

- Export → import on a fresh install yields identical settings (except
  secrets unless included).

- Invalid values never saved.

- Undo restores exactly the previous values.

## 15 Help, About and standalone pages \[keep\]

| Page                                                   | Rule                                                                                                                                                                                                   |
|--------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Help (`help`, HE1)                                     | Keep all existing content. Add sections: Simple vs Expert view, Buses & radio, Import settings, Simulation scenarios. Each wizard’s “?” links to the matching anchor.                                  |
| About (`about`, A1)                                    | Keep version, prerelease tag, links (GitHub, issues, docs), licence, credits, Eltako logo. Add frontend build hash and backend version side by side (they must match; mismatch → amber hint “reload”). |
| Control (`control`, C1, standalone only)               | Unchanged; only visible when the panel runs outside HA (standalone web UI).                                                                                                                            |
| Configurations (`configurations`, K1, standalone only) | Unchanged YAML/config editor; import/export buttons reuse the shared import dialog (5.x).                                                                                                              |

The frontend version poll (every 5 s → reload on change) stays in the
shell for all pages.

## 16 Backend API (websocket) \[keep + extend\]

All existing `eltako/*` commands keep name, parameters and response
shape. New fields are additive and optional; the frontend must work with
old responses (feature detection by field presence).

### 16.1 New commands

| Command                      | Request                                                     | Response                                                                             | Used by                                        |
|------------------------------|-------------------------------------------------------------|--------------------------------------------------------------------------------------|------------------------------------------------|
| `eltako/telegram_log/decode` | `{frame}` or `{gateway_id, msg_type, sender, data, status}` | `{esp: 2|3, frame, fields:[{name, raw, value?, unit?, in_range}], eep?}`             | Send form preview (9.2), Simulation (SI-b)     |
| `eltako/bus/memory_plan`     | `{gateway_id}`                                              | modules + channels + taught-in senders + HA sender state per channel                 | Buses & radio (8.2/8.4)                        |
| `eltako/settings/export`     | `{groups?, include_secrets?}`                               | settings JSON (14.3)                                                                 | Settings                                       |
| `eltako/settings/import`     | `{data, select?, dry_run, undo?}`                           | `{rows:[{group, key, current, new, result, reason?}], applied?}`                     | Settings wizard                                |
| `eltako/attention/list`      | –                                                           | `[{device_id, reason: sender_missing|offline|not_taught_in|unknown_sender, action}]` | Simple view filter “Needs attention”, Overview |

### 16.2 Extended commands

| Command                      | Change                                                                                                               |
|------------------------------|----------------------------------------------------------------------------------------------------------------------|
| `eltako/plug_and_play/run`   | `dry_run: true` returns planned actions without executing                                                            |
| `eltako/config/import`       | Multiple files; per-device diff `{new, changed, same, conflict}`; merge mode per file (`add`, `replace_bus`, `skip`) |
| `eltako/config/export`       | Optional `include_general_settings`                                                                                  |
| `eltako/devices/form`        | Returns `category` (light, cover, heat, sensor, button, weather, dali) and `teach_in` capability                     |
| `eltako/devices/suggestions` | Returns all candidates with score, not only the best                                                                 |
| `eltako/devices/teach_in`    | Returns the sent frame (hex) for display                                                                             |
| `eltako/bus/members`         | Adds `parent_bus_address`, `is_fam`, `scanned_at` (if missing)                                                       |
| `eltako/gateways/list`       | Adds `bus_gateway_id`, `connection` (`serial`, `lan`, `none`), `simulated`                                           |
| `eltako/simulator/*`         | dBm / repeater / loss per sender, shared air, bus scan answers, scenarios, replay                                    |

### 16.3 Error contract

Errors as `{code, message, details?}`; codes `busy` (activity lock
held), `not_connected`, `invalid`, `timeout`, `unsupported`. Frontend
shows `message` and maps `busy` to the activity banner.

## 17 Data model and derivation rules

### 17.1 Addresses

- PCT14 XML stores IDs **little endian**: `2B4AF1FE` → `FE-F1-4A-2B`.
  Importer MUST reverse byte order.

- Bus HA sender: `00-00-B0-xx` (xx = channel slot). Radio HA sender:
  gateway base ID + offset (`FF-80-12-00` + 1 → `FF-80-12-01`), offsets
  1…127.

- Unknown address classes (e.g. `00-00-18-01`) are kept as unknown
  senders, never dropped.

### 17.2 Key functions (PCT14) → sender type

| KeyFunction | Meaning                                               | Sender type in UI              |
|-------------|-------------------------------------------------------|--------------------------------|
| 2           | DIRECTION_PUSH_BUTTON_TOP_ON                          | Push button (rocker, top = on) |
| 30          | FOUR_FOLD_PUSH_BUTTON                                 | 4-fold push button             |
| 67          | HUMIDITY_TEMPERATURE_SENSOR_ACCORDING_TO_EEP_A5_04_02 | Temp/humidity sensor A5-04-02  |

Unknown key functions → “sender (KF n)”.

### 17.3 Product catalogue (import)

| Product      | Platform            | EEP      | Note                                            |
|--------------|---------------------|----------|-------------------------------------------------|
| FWG14MS      | sensor (weather)    | A5-13-01 |                                                 |
| FD2G14       | light (DALI groups) | A5-38-08 | 16 groups, collapsed in UI                      |
| FHK14        | climate             | A5-10-06 |                                                 |
| FSB14        | cover               | G5-3F-7F |                                                 |
| FSR14-2x     | light / switch      | M5-38-08 |                                                 |
| FGW14, FTD14 | –                   | –        | skipped as devices; shown as bus gateways (8.2) |

### 17.4 Grouping

- Floor/bus from import file name or bus label; room from channel name
  prefix when present.

- Simple view groups by floor → kind (heat, cover, light, dali, weather,
  sensor, button).

- Several gateways belong to one bus when `bus_gateway_id` points at the
  same FAM14 or the bus scan finds them on the same bus.

## 18 Telegram reference (for tests)

### 18.1 Frame formats

| Format                  | Structure                                                                                                                                  | Check                                    |
|-------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------|
| ESP2 (FAM14, FGW14-USB) | `A5 5A` · header (`0B` RRT rx, `6B` TRT tx, `AB` TCT command) · ORG (`05` RPS, `06` 1BS, `07` 4BS) · DB3…DB0 · ID3…ID0 · status · checksum | checksum = low byte of sum of bytes 3–13 |
| ESP3 (USB300, LAN)      | `55` · data len (2) · opt len · packet type · CRC8-H · data (RORG, payload, sender, status) · optional (subtel, dest, dBm, sec) · CRC8-D   | CRC8 poly 0x07                           |

### 18.2 Use cases with example telegrams

| Use case                  | Telegram                                                                  | Description                                                             |
|---------------------------|---------------------------------------------------------------------------|-------------------------------------------------------------------------|
| Push button on bus (RPS)  | `A5 5A 0B 05 30 00 00 00 FE F1 4A 2B 30 D4`                               | FAM14 receives rocker top press from FE-F1-4A-2B (status 0x30 = T21+NU) |
| Weather station (4BS)     | `A5 5A 0B 07 1E 5A 03 18 FF D0 10 02 00 86`                               | FWG14MS sends A5-13-01 data via bus                                     |
| Teach-in FSR61 via USB300 | `55 00 0A 07 01 EB A5 E0 40 0D 80 FF 80 12 01 00 03 FF FF FF FF FF 00 18` | 4BS teach-in telegram from HA sender FF-80-12-01                        |
| Switch FSR61 on           | `55 00 0A 07 01 EB A5 01 00 00 09 FF 80 12 01 00 03 FF FF FF FF FF 00 C2` | 4BS command “on” from FF-80-12-01                                       |
| FSR61 status feedback     | `55 00 07 07 01 7A F6 70 05 12 9A 10 30 03 FF FF FF FF 40 00 7F`          | RPS “on” from actuator 05-12-9A-10, dBm byte 0x40 = −64 dBm             |
| Teach-in FSB61 via USB300 | `55 00 0A 07 01 EB A5 FF F8 0D 80 FF 80 12 03 00 03 FF FF FF FF FF 00 C5` | Cover actuator teach-in from FF-80-12-03                                |

All six frames are golden tests for `eltako/telegram_log/decode` and the
JS frame builder (encode → decode → identical bytes).

## 19 Non-functional requirements

| Area           | Requirement                                                                                                                              |
|----------------|------------------------------------------------------------------------------------------------------------------------------------------|
| Scale          | Smooth with 500 devices, 10 gateways, 50 telegrams/s: first render \< 1 s, filter \< 100 ms; lists \> 200 rows virtualised or paged      |
| Tech           | Plain ES modules, no build step, no new runtime dependencies; reuse `lib/*` helpers                                                      |
| Themes         | HA light/dark via CSS variables only; no hard-coded colours except Eltako brand accents                                                  |
| Standalone     | Every page works in HA panel and standalone web UI; standalone-only pages stay hidden in HA                                              |
| Language       | English UI strings, collected in one dictionary object per page to allow later i18n                                                      |
| Accessibility  | Keyboard navigation for nav, tabs, tables, dialogs; focus trap in modals; ARIA labels for icon buttons (gear, HA icon); contrast ≥ 4.5:1 |
| Responsiveness | ≥ 360 px: simple view usable on phone; expert tables scroll horizontally                                                                 |
| Robustness     | Websocket reconnect keeps buffers; busy locks survive page switches                                                                      |
| Persistence    | Keep all existing localStorage keys (`eltako-panel-mode`, `eltako-simple-setup-open`, …); new keys prefixed `eltako-`                    |
| Safety         | No writes to real hardware from simulation; destructive actions (remove all, replace bus) need confirm dialog with count                 |

## 20 Implementation plan, tests and acceptance

### 20.1 PR order (each PR shippable on its own)

| PR  | Scope                                                                     | Depends on |
|-----|---------------------------------------------------------------------------|------------|
| 1   | Shell: nav groups, menu position, icons, shared runtime, `ctx.openAdd`    | –          |
| 2   | Backend additive fields (16.2) + `attention/list` + `telegram_log/decode` | –          |
| 3   | Simple view (4) incl. all devices, gear + HA icons, filter chips          | 1, 2       |
| 4   | Add dialog & wizards (5) incl. multi-file PCT14 import with diff          | 2          |
| 5   | Buses & radio page (8) + `bus/memory_plan`                                | 2          |
| 6   | Live telegrams send preview (9.2)                                         | 2          |
| 7   | Settings export/import (14)                                               | 2          |
| 8   | Simulation improvements (13)                                              | 2, 6       |
| 9   | Statistics tags + Grafana dashboards (11), `eltako_tests` (12)            | 2          |
| 10  | Overview, Devices refinements (6, 7), Help/About (15)                     | 3–9        |

### 20.2 Tests

- **Unit (Python)**: frame encode/decode golden tests (18.2), PCT14
  little-endian import, key function mapping, settings import result
  classes.

- **Unit (JS, node)**: frame builder, range check, grouping rules.

- **Integration**: simulator-based tests (FAM14 + USB300) for bus scan,
  teach-in, import, Buses & radio data.

- **Fixture set**: the three Musterhaus PCT14 files (EG 61 / 1.OG 70 /
  2.OG 66 devices) + USB300 with 4 actuators.

- **Regression**: feature parity matrix (3) executed manually per
  release; every row ticked.

### 20.3 Final acceptance checklist

- Every row of the parity matrix (H1–A1) works as in v2.2.4.

- Simple view shows all 201 fixture devices, none hidden.

- Buses & radio shows 3 buses + USB300 with correct counts.

- Send preview frames match tx frames.

- Settings export → import round-trip identical.

- Simulation runs all tests without hardware.

- No console errors in HA light/dark and standalone.

- Existing Grafana dashboards unchanged.
