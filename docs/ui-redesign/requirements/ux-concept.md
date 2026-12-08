# Eltako HA integration – UX concept (simple view, wizards, expert mode)

2026-12-03 · Philipp Grimm ·
basis: home-assistant-eltako v2.2.2, eltako14bus 2.0.3 · click dummy:
https://claude.ai/artifact/FWNfGibXC59vCSJBpQudnj

## Summary and principles

The integration already has almost every backend capability a good setup
experience needs; the gap is the UI. This concept keeps the existing
structure (simple view + expert view, same backend descriptors) and
changes how users reach those capabilities: one entry point (“Add”),
guided wizards per device kind, one review screen for whole
installations, and expert detail that is always one click away instead
of always visible.

**Two user types, one UI**

|       | Beginner (end user, first-time installer)                  | Expert (electrician, integrator, developer)                              |
|-------|------------------------------------------------------------|--------------------------------------------------------------------------|
| Knows | product names, rooms                                       | EEPs, bus positions, base IDs, PCT14                                     |
| Wants | “my light works in HA”                                     | full control, raw telegrams, diagnostics                                 |
| Gets  | simple view, Add dialog, wizards with plain-language steps | expert view, “Details for experts” in every wizard, all diagnostic pages |

**Design principles**

1.  **Product first, profile second.** Users pick “FSR61NP”, the catalog
    derives EEP, sender EEP and teach-in method. Picking an EEP directly
    stays possible.

2.  **Listen before asking.** Where a telegram can answer a question
    (address, profile, which button), the wizard listens instead of
    asking.

3.  **One question at a time, defaults that are safe.** Destructive or
    bus-locking actions always show what happens and need explicit
    confirmation.

4.  **Progressive disclosure.** Every wizard has a collapsed “Details
    for experts” block with telegrams, EEPs and addresses; nothing
    expert-only is hidden for good.

5.  **Nothing is written without a preview.** Bus scans read only;
    memory writes, imports and replacements show a plan first.

6.  **The backend stays the source of truth.** Lists (devices, EEPs,
    settings, help) come from the existing descriptors
    (`eltako/devices/form`, `eltako/settings/get`,
    `eltako/help/catalog`); the UI keeps no product knowledge of its
    own.

7.  **Honest about EnOcean limits.** ESP2 gateways report no signal
    strength, RPS telegrams carry no profile, F6-02-01 has no teach-in
    telegram – the UI says so instead of guessing.

UI language is English (as decided); this document uses the UI strings
verbatim.

## Current state (checked 3 Dec 2026)

The proposal is based on v2.2.1; v2.2.2 (released 3 Dec 2026) changes no
frontend code but adds capabilities the UI must cover. The live
installation on the Raspberry Pi already runs v2.2.2.

| Area        | Current state                                                                                                                                                                     | Consequence for the UI                                                                                     |
|-------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------|
| Integration | v2.2.2: native D2-01 VLD actuators (D2-01-0D/0E/0F/12, e.g. NodOn Micro Smart Plug) as `switch`, addressed ESP3 status and measurement queries, power/energy sensors for D2-01-0E | Wizard B gets a D2-01 path: ESP3 gateway required, no ELTAKO teach-in telegram                             |
| Integration | v2.2.2: migration of v1.x gateway entries, legacy button event names kept                                                                                                         | No UI change; About can mention the migration in the change log link                                       |
| Integration | v2.2.x: one shared base-ID address space per bus; FAM14, FGW14 and TCP transports on one bus resolve to one device                                                                | Gateway pages show the inherited base ID on secondary bus transports (as Overview already does)            |
| Integration | v2.2.x: several import files at once (`.eodm`, PCT14 `.xml`, YAML) with one combined confirmation; export of the effective configuration from simple, overview and devices views  | Restore wizard accepts several files; Export stays in all three places                                     |
| Library     | eltako14bus 2.0.3 adds `UTETeachInSession`, `UTEAuthorizationPolicy` and a UTE device registry (generic EnOcean UTE, RORG D4)                                                     | Teach-in of VLD devices (D2-14 multisensors, D2-01 actuators) can use it – not yet used by the integration |
| Library     | eltako14bus 2.0.3 adds `MemorySession`: plan → confirmation token → write → verify for series 14 memories                                                                         | Wizard C can show the exact write plan and verification result                                             |
| Frontend    | unchanged since v2.2.1: 15 pages, simple/expert switch, all English, “Add device” = the expert form in both views                                                                 | All findings of the first analysis still apply                                                             |
| Live system | 4 gateways, 5 devices, 48 entities (About page, 3 Dec 2026)                                                                                                                       | Mock data in the click dummy (2 gateways, 21 devices) is illustrative                                      |

**Findings of the first analysis that still hold**

1.  The simple view’s “Add device” is the expert form (platform,
    address, EEP, device class).

2.  Senders found in actuator memories are only listed in the expert
    view, one “+ add” per row.

3.  “Remove all & search again” sits next to “Add device” without
    confirmation.

4.  “Sender not taught in” is only visible as an expert column.

5.  13 expert pages in two unstructured rows; “Radio reception” and
    “Reception” are hard to tell apart.

6.  Key bus actions are small pills; the device table has 11 columns.

7.  Settings explanations are paragraphs next to checkboxes.

## Information architecture

Two views stay: **Simple** (3 pages, top tabs) and **Expert** (12 pages
in 4 groups). The view switch stays in the header; a link to a page of
the other view switches the view (existing behaviour of
`eltako-panel.js`). Wizards are dialogs over either view and can be
opened from both.

**Navigation**

- Simple view: tabs *My devices · Help · About*, always at the top.

- Expert view: grouped navigation, position set by the new setting
  **Menu position** (*Side* default / *Top*). Side = 230 px column with
  group labels; Top = one row of group tabs, each opening its pages as a
  second row. Below 768 px width the side menu collapses into a menu
  button (existing mobile behaviour).

- Badges in the navigation: *Devices* shows the number of
  found-but-unconfigured addresses, *Logs* the number of errors since
  the last visit.

**Page map**

| Group    | Page           | Purpose                                                                     | Replaces / based on                                  |
|----------|----------------|-----------------------------------------------------------------------------|------------------------------------------------------|
| Simple   | My devices     | Operate devices by room, see what needs attention, add                      | `home.js`                                            |
| Simple   | Help           | Guides, supported devices, links                                            | `help.js`                                            |
| Simple   | About          | Version, features, platforms                                                | `about.js`                                           |
| Operate  | Overview       | Health in one sentence, attention list, gateways, Plug & Play               | `overview.js`                                        |
| Operate  | Devices        | All devices per gateway, bus hierarchy, found senders, details drawer       | `devices_config.js`                                  |
| Operate  | Gateways       | Per gateway: port, protocol, base ID, traffic, sending role                 | new page (content from `overview.js` + `details.js`) |
| Diagnose | Live telegrams | Stream with filters, decoding, send form                                    | `telegrams.js`                                       |
| Diagnose | Radio coverage | Signal and repeater share per link; one telegram across gateways; walk test | `reception.js` + `radio.js` merged                   |
| Diagnose | Statistics     | Telegrams per address, never-reported devices                               | `statistics.js`                                      |
| Diagnose | Logs           | Ring buffer of the `eltako` logger, levels per category                     | `logs.js`                                            |
| Tools    | Device tests   | Link reliability, cover travel times                                        | `tests.js` (visible when `enable_test_page`)         |
| Tools    | Simulation     | Virtual gateways and devices                                                | `simulation.js`                                      |
| System   | Settings       | General settings, overrides of yaml                                         | `settings.js`                                        |
| System   | Help           | Generated documentation and catalog                                         | `help.js`                                            |
| System   | About          | Installation profile and features                                           | `about.js`                                           |

`control.js` (HA entities) and `configurations.js` stay standalone-only,
unchanged.

**Wizards (dialogs)**

| Wizard                                 | Opened from                                       | Result                              |
|----------------------------------------|---------------------------------------------------|-------------------------------------|
| Add (entry)                            | “Add” in both views, empty state, attention items | routes to one of the wizards below  |
| G1 Read FAM14 via USB                  | Add, Overview, Gateways, Devices                  | bus read → Review                   |
| G3 Import PCT14 export                 | Add, More menu                                    | preview → Review (PCT14 names)      |
| G4 Restore backup                      | Add, More menu, Expert header                     | extend or replace the configuration |
| Review                                 | G1, G3, Devices (“Add the 13 certain ones”)       | devices created, HA senders written |
| A Push button / sensor + Sensor picker | Add, unknown address anywhere                     | device created                      |
| B Wireless actuator (+ B2 shutter)     | Add, “Not taught in” card                         | actuator taught in, tested          |
| C Series 14 actuators                  | Add, Devices, Gateways                            | HA senders written into memories    |
| G2 Another gateway                     | Add, Gateways                                     | gateway added, senders programmed   |
| Finish (name, icon, room)              | end of A, B, B2                                   | device named and placed             |

## Simple view: My devices

The page answers three questions in this order: does everything work,
what needs me, and how do I operate my devices. It has two states.

**State 1 – fresh installation (no devices yet)**

- A setup card replaces the old 4-step text guide: status chip (“✓ FAM14
  found on /dev/ttyAMA10” from plug & play probing), one sentence, one
  primary button **Add devices** (opens the Add dialog), and a 4-line
  checklist (Gateway connected · Read devices · Check names and rooms ·
  Done).

- Empty state below: “No devices yet. They appear here after the setup.”

- No KPI tiles, no device grid, no “Remove all” visible.

**State 2 – devices set up**

- KPI row (4 tiles): devices set up · **need your attention** (link to
  Review/attention list, amber) · reported today · gateways connected
  (green when all connected, red with the name of the disconnected
  gateway otherwise).

- Rooms in HA area order, then “Without room”. Each room: heading +
  device count, grid of cards (3 columns ≥ 1100 px, 2 ≥ 700 px, 1
  below).

- Search filters by device name, product and room as you type.

**Device card** (one per entity group, not per entity)

| Element             | Content                                         | Rule                                                             |
|---------------------|-------------------------------------------------|------------------------------------------------------------------|
| Name + product line | “Kitchen ceiling”, “FSR14-4x · channel 1”       | product from catalog, channel only when \> 1                     |
| State chip          | On / Off / 60 % open / Closed / Top left        | live via the entity hub, no page reload                          |
| Main control        | Turn on/off, Up/Stop/Down, dim slider (dimmers) | only for switchable domains (light, switch, cover, fan, climate) |
| ⋯ menu              | Rename, Move to room, Details, Remove           | Details = the existing `details.js` popup                        |
| Footer line         | Last reported … / Switches directly: …          | “Switches directly” from the memory scan (sender → actuator)     |
| Attention variant   | amber border + chip, one sentence, one action   | see below                                                        |

**Attention states on cards** (each with exactly one action)

| Condition (backend source)                                                                   | Card text                                     | Action                                     |
|----------------------------------------------------------------------------------------------|-----------------------------------------------|--------------------------------------------|
| Actuator has a sender, but it is not in the actuator memory (`sender_gateway` / bus members) | “Home Assistant cannot switch this lamp yet.” | Teach in now → Wizard B or C               |
| Cover uses default times 25 s (`time_closes`/`time_opens` from import defaults)              | “Travel time not measured yet”                | Measure → Wizard B2                        |
| Configured, never reported (statistics)                                                      | “Never reported since setup”                  | Check → Live telegrams filtered by address |
| Gateway of the device disconnected                                                           | “Gateway FAM14 not connected”                 | Gateway details                            |

**Header actions**

- Primary: **Add** (the only primary button on the page).

- **More** menu: Import PCT14 project … · Export configuration (backup)
  · Restore a backup … · separator · Remove all & start over … (red).

- *Export configuration* opens a dialog listing what the backup contains
  (gateways, devices with names, rooms, profiles and senders,
  unconfigured addresses, general settings) and the file name
  `eltako-backup-YYYY-MM-DD.yaml`; Download calls
  `eltako/config/export`.

- *Remove all & start over* opens a confirmation: what is removed
  (devices and gateways created in the web UI), what stays (yaml
  devices, actuator memories), the hint to export first, and a text
  field that must contain **REMOVE** before the red button is enabled.
  Then `eltako/config/remove_all`.

**Acceptance criteria**

- A fresh installation shows exactly one primary action.

- Every attention item has one action that leads to the place where it
  is fixed.

- Switching a light updates its card within 1 s without reloading the
  page (entity hub).

- “Remove all” cannot be triggered with one click.

- No EEP, address or base ID is visible in the simple view outside
  “Details”.

## Add dialog (one entry for everything)

“Teach in device” and “Set up installation” are merged into a single
**Add** dialog. It opens from the simple view, the expert Devices page
and every attention item that leads to a wizard. The dialog is a router:
it asks one question (“What do you want to add?”) and starts the right
wizard. It never asks for an EEP.

**Layout (top to bottom)**

| Zone                 | Content                                                                                                                           | Behaviour                                                                                                                                          |
|----------------------|-----------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------|
| Search               | “Search product, e.g. FSR61, FT55, FAM14” + chips (Push button · Window contact · Light · Cover · Heating · All sensors & EEPs ›) | live filter over the integration catalog (`eltako/devices/form`); a product hit jumps straight to the matching wizard with the product preselected |
| A whole installation | Read FAM14 via USB · Import PCT14 export · Restore a backup                                                                       | G1 / G3 / G4. Shown first on a fresh installation, collapsed to one line once devices exist                                                        |
| Single devices       | Push button or sensor · Wireless actuator · New series 14 actuator                                                                | Wizard A / B / C                                                                                                                                   |
| Not sure             | “Press any button on the device – we’ll tell you what it is”                                                                      | Wizard A in listen mode; decision by the first received telegram (see below)                                                                       |
| Footer               | Another gateway …                                                                                                                 | G2 (FGW14-USB, FTD14, wireless gateway)                                                                                                            |

**Routing rules**

| Input                                                                 | Target                                                                    | Why                                                  |
|-----------------------------------------------------------------------|---------------------------------------------------------------------------|------------------------------------------------------|
| No gateway configured                                                 | G1 is the only enabled tile; others greyed with “Connect a gateway first” | nothing can be received or sent without a gateway    |
| Catalog product is a sender (rocker, sensor, contact)                 | Wizard A with product preselected                                         | the integration only needs the sender ID and EEP     |
| Catalog product is a wireless actuator (FSR61, FUD61, FSB61, FMZ61 …) | Wizard B, profile tab of that product                                     | each actuator family needs its own teach-in telegram |
| Catalog product is series 14                                          | Wizard C                                                                  | teach-in into the bus actuator memory via the FAM14  |
| Catalog product is a gateway                                          | G2                                                                        |                                                      |
| Listen mode receives RPS (F6)                                         | Wizard A, product list filtered to rockers                                |                                                      |
| Listen mode receives 4BS with LRN bit = 0 (teach-in telegram)         | Wizard A with EEP from the teach-in telegram (FUNC/TYPE)                  | the telegram carries its own profile                 |
| Listen mode receives 1BS (D5)                                         | Wizard A, filtered to contacts                                            |                                                      |
| Listen mode receives actuator feedback from a known bus address       | “This is already set up as …” → Details                                   | avoids duplicates                                    |

Example telegrams the listen mode classifies:

| Telegram (ESP2)                             | Meaning                                                                                                              | Route                                |
|---------------------------------------------|----------------------------------------------------------------------------------------------------------------------|--------------------------------------|
| `A5 5A 0B 05 30 00 00 00 FE F0 12 34 30 A4` | RPS, rocker A0 (top left) pressed by sender FE-F0-12-34, status 0x30 (T21+NU)                                        | Wizard A → rockers                   |
| `A5 5A 0B 05 00 00 00 00 FE F0 12 34 20 64` | RPS release of the same rocker (data 00, status 20)                                                                  | ignored for routing, used to confirm |
| `A5 5A 0B 06 09 00 00 00 01 81 B7 44 00 97` | 1BS, window contact closed (bit 0 = 1 closed, bit 3 = 1 data telegram)                                               | Wizard A → contacts                  |
| `A5 5A 0B 07 08 28 0D 80 05 12 34 56 00 70` | 4BS teach-in (DB0 = 0x80 → LRN bit 3 = 0, bit 7 = 1 = with EEP): FUNC 0x02, TYPE 0x05 → A5-02-05, manufacturer 0x00D | Wizard A with EEP set                |

Checksums are shown in expert mode only; the simple view never shows raw
bytes.

**Acceptance criteria**

- A first-time user reaches the right wizard with at most two clicks or
  one button press on the device.

- Typing a product name that exists in the catalog opens the wizard with
  that product selected.

- Products the integration cannot teach in (e.g. FMZ61 today) are listed
  but marked “manual teach-in only” with a link to the instructions.

- No EEP appears in the dialog outside the “All sensors & EEPs” picker.

## Installation paths: FAM14, PCT14, backup → Review

The three “whole installation” paths differ only in **where the device
list comes from**. All three end in the same Review step, so the user
learns one confirmation screen, and the backend has one import code path
(`eltako/config/import` with `dry_run: true` for the preview,
`dry_run: false` for the commit).

<figure data-embed="node/af09a7e1-04e2">

<figcaption>installation paths · 3 sources, 1 review</figcaption>
</figure>

Whichever source the user picks, nothing is written until the Review
step is confirmed.

### G1 – Read FAM14 via USB

| Step            | Screen                                                                                                                                                | Backend                                                       | Notes                                                    |
|-----------------|-------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------|----------------------------------------------------------|
| 1 Prepare       | Photo of the FAM14 with the **upper rotary switch on 2** (normal mode) and the mini-USB socket; checklist: bus powered, USB cable to the Raspberry Pi | `eltako/plug_and_play/run` lists serial ports and probes them | port preselected when exactly one FAM14 answers          |
| 2 Connect       | “FAM14 found on /dev/ttyUSB0” + base ID (e.g. `FF-AA-80-00`)                                                                                          | gateway entry created (dry run)                               | if no answer: hints for rotary switch, cable, other port |
| 3 Scan          | progress bar over bus addresses 1 … 126, list fills live (“9 of 16 found”)                                                                            | ESP2 bus polling via TCT telegrams (header `AB`)              | can be cancelled; result kept up to the last address     |
| 4 Read memories | per actuator: channels, taught-in senders, HA sender present?                                                                                         | memory read per device                                        | this is where “switches directly” comes from             |
| 5 Review        | shared Review screen                                                                                                                                  | `eltako/config/import` `dry_run: true`                        |                                                          |

Example telegram the scan uses (bus control, ESP2):

| Telegram                      | Meaning                                                                                                            |
|-------------------------------|--------------------------------------------------------------------------------------------------------------------|
| `A5 5A AB …`                  | header `AB` = TCT, a bus control telegram from the gateway to the FAM14 (poll / memory read); it never goes on air |
| `A5 5A 0B 07 … 00 00 00 03 …` | header `0B` = RRT, answer from bus address 3 (sender ID `00-00-00-03`)                                             |

### G3 – Import PCT14 export

| Step      | Screen                                                                                               | Backend                                                  |
|-----------|------------------------------------------------------------------------------------------------------|----------------------------------------------------------|
| 1 Upload  | drop zone “PCT14 export (.xml)” + 3-line hint how to export in PCT14                                 | file read in the browser, sent as `content`              |
| 2 Preview | devices found, grouped by bus address; senders per channel with PCT14 key function (e.g. FSR14 2/51) | PCT14 XML mapping in `config_import.py`, `dry_run: true` |
| 3 Gateway | “Which gateway is this bus connected to?” (existing FAM14 or new)                                    |                                                          |
| 4 Review  | shared Review screen                                                                                 |                                                          |

No hardware is needed for G3; the user can prepare the installation at
the desk and connect the FAM14 later.

### G4 – Restore a backup

| Step         | Screen                                                                                                                                                                         | Rule                                                                                        |
|--------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|
| 1 File       | one or more `eltako-backup-*.yaml` files                                                                                                                                       | several files are merged in order; duplicates by address are shown once                     |
| 2 Mode       | **Extend (recommended)** – keep what is there, add what is new · **Delete first** – remove all web-UI devices and gateways, then import (requires the “I understand” checkbox) | Delete first calls `eltako/config/remove_all` only after Review is confirmed, never earlier |
| 3 Port check | backup says `/dev/ttyUSB0`, system has `/dev/ttyAMA10` → “Use /dev/ttyAMA10 instead”                                                                                           | prevents a restored but disconnected gateway                                                |
| 4 Review     | shared Review screen                                                                                                                                                           | general settings are restored too (needs the export extension, see backlog)                 |

### Shared Review screen

| Section       | Content                                                                                                                | User action                                                                           |
|---------------|------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| Summary       | “16 devices · 2 gateways · 3 need attention”                                                                           |                                                                                       |
| Devices       | table: name (editable), room (dropdown of HA areas), product, address, state chip New / Changed / Unchanged / Conflict | rename, assign room, untick to skip                                                   |
| Senders       | per actuator: is a Home Assistant sender in the memory?                                                                | “Teach in HA senders now” (optional, runs `eltako/bus/teach_in_senders` after commit) |
| Conflicts     | same address with different product/EEP                                                                                | keep existing · use imported                                                          |
| Expert toggle | EEP, sender ID, base ID offset, raw YAML diff                                                                          | read-only diff                                                                        |

The primary button says what will happen: “Add 16 devices”, “Replace
with 16 devices” (delete first) – never just “OK”.

**Acceptance criteria**

- All three paths end in the same Review screen.

- Nothing is written before the Review button is pressed (dry run until
  then).

- Delete first is impossible without the checkbox and an export offer.

- A cancelled FAM14 scan keeps the devices found so far.

## Device wizards

All device wizards follow the MiniSafe2/GFA5 pattern: one task per
screen, device-specific text and pictures, reset before teach-in, the
user confirms what the device did (“Did the lamp turn on?”), naming at
the end. A stepper at the top shows where the user is; Back never loses
input.

### Wizard A – Push button or sensor

| Step       | Screen                                                                                                | Backend                                   |
|------------|-------------------------------------------------------------------------------------------------------|-------------------------------------------|
| 1 Listen   | “Press a button on the device now”, animated device, countdown 60 s                                   | telegram stream (filter: unknown senders) |
| 2 Detected | “We received a signal from FE-F0-12-34” + decoded meaning (“top left pressed”)                        | `eltako/telegram_log/suggestions`         |
| 3 Product  | suggested products as radio list (most plausible first), link “Not in the list? All sensors & EEPs ›” | catalog from `eltako/devices/form`        |
| 4 Finish   | name, room, “press again to test” with live feedback                                                  | device created                            |

The expert toggle in step 2 shows the raw telegram, sender ID, RORG and
the EEP candidates with their plausibility.

### Sensor picker (“All sensors & EEPs”)

The picker answers “which EEP is behind this product?” and the reverse.
Its lists come only from the integration catalog (live snapshot: 97
products, 57 EEPs), never from a static list in the frontend.

| Part           | Behaviour                                                                                                                                                            |
|----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Tabs           | **By product** (grouped: push buttons, window/door, temperature & climate, light & presence, meters, other) · **By EEP** (grouped by RORG F6 / D5 / A5 / D2)         |
| Filter         | search + “Only matching” (hides entries the held telegram cannot decode)                                                                                             |
| Row            | product name, EEP, one-line description; badge **fits** / **unlikely** / **out of range** / **cannot decode** / **wrong type** for the held telegram                 |
| Telegram feed  | right column, newest on top; every unkept telegram fades after 10 s and vanishes after 15 s; **Keep this one** holds exactly one, holding another releases the first |
| Decoded values | for the held telegram and the selected entry, e.g. “Temperature 21.0 °C”, using the same decoder as the integration                                                  |
| Selection      | always possible; for an unfitting choice the button reads “Use anyway – it may come from another sensor”                                                             |

Verdict rules (from `telegram_suggestions._plausibility`): RORG must
match (else *wrong type*); the decoder must succeed (else *cannot
decode*); each value is checked against the field’s `value_range` from
the EEP metadata (else *out of range*); profile-specific heuristics give
*unlikely* (e.g. a temperature exactly at the scale end).

Example – the same 4BS telegram against three EEPs:

| Telegram                                    | as A5-02-05 (0 … 40 °C)                           | as A5-04-02 (temp + humidity) | as F6-02-01 (rocker)   |
|---------------------------------------------|---------------------------------------------------|-------------------------------|------------------------|
| `A5 5A 0B 07 00 00 7F 08 05 12 34 56 00 3A` | DB1 = 0x7F → 40 − 127·40/255 = **20.1 °C** → fits | humidity DB2 = 0 % → unlikely | 4BS ≠ RPS → wrong type |

DB0 = 0x08 means LRN bit 3 = 1, i.e. a data telegram, not a teach-in.

### Wizard B – Wireless actuator (one tab per profile)

Each actuator family needs **its own teach-in telegram**, its own test
command and gives its own feedback. The wizard therefore asks for the
product first and shows only what applies to it.

| Product       | Actuator profile used by HA | Teach-in telegram (sender FF-AA-80-01)          | Test command                                         | Feedback                              |
|---------------|-----------------------------|-------------------------------------------------|------------------------------------------------------|---------------------------------------|
| FSR61NP-230V  | A5-38-08 switching          | `A5 5A 6B 07 E0 40 0D 80 FF AA 80 01 80 C9`     | on: `A5 5A 6B 07 01 00 00 09 FF AA 80 01 00 A6`      | RPS `70` = on, `50` = off             |
| FUD61NPN-230V | A5-38-08 dimming            | `A5 5A 6B 07 E0 40 0D 80 FF AA 80 01 80 C9`     | 60 %: `A5 5A 6B 07 02 3C 00 09 FF AA 80 01 00 E3`    | 4BS dim value                         |
| FSB61NP-230V  | H5-3F-7F cover              | `A5 5A 6B 07 FF F8 0D 80 FF AA 80 02 80 A1`     | up 30 s: `A5 5A 6B 07 00 1E 01 08 FF AA 80 02 00 C4` | RPS `70` = top end, `50` = bottom end |
| FMZ61-230V    | (F6-02-01 sender)           | *not supported* – manual teach-in with a rocker | –                                                    | –                                     |

Telegram anatomy (ESP2, 14 bytes): `A5 5A` sync · `6B` = TRT, transmit
via gateway · `07` = ORG 4BS · 4 data bytes DB3…DB0 · 4 bytes sender ID
(base ID + offset) · status · checksum (sum of bytes 3–13, low byte). In
the teach-in telegram DB0 = `80` (LRN bit = 0 → teach-in); in the
command DB0 = `09`/`08` (LRN bit = 1 → data; bit 0 = on for switching).

Screens: 1 product · 2 reset & learn mode (device-specific: “turn the
upper rotary switch to LRN”, picture) · 3 “Send teach-in telegram”
button with a 3-2-1 animation · 4 test (“Did the lamp turn on?” Yes / No
→ troubleshooting) · 5 rotary switch back to operating mode · Finish.

### Wizard B2 – Cover travel time

After teach-in of a FSB61 the wizard measures the travel time: “Drive
down completely” → “Start” sends up, user presses “Stop – it’s at the
top” (stopwatch), same downwards. Values go to `time_opens` /
`time_closes`; until then the card shows “Travel time not measured yet”.
A reference run uses a 100 ms time base (DB0 bit 1 = 1), e.g. up for
48.5 s = DB3/DB2 `01 E5`.

### Wizard C – New series 14 actuator

| Tab                   | Content                                                           |
|-----------------------|-------------------------------------------------------------------|
| Found on your bus     | actuators the FAM14 scan found that are not configured yet        |
| All series 14 devices | the full catalog list (38 devices), each with its teach-in method |

Steps: 1 pick device · 2 “Set the actuator to LRN, channel x” with PCT14
key function (expert) · 3 write the HA sender into the actuator memory
(`eltako/bus/teach_in_senders`) · 4 test · Finish. HA senders on the bus
use the local range `00-00-B0-xx` (xx = position), e.g. test switch-on
for position 3: `A5 5A 6B 07 01 00 00 09 00 00 B0 03 00 2F`.

Optional with eltako14bus 2.0.3: show the **MemorySession** write plan
(which memory lines change, confirmation token, verify after write)
before step 3.

### Finish screen (all wizards)

Name (prefilled from product + room), room, a summary card identical to
the later device card, buttons **Done** and **Add another**. No “Create
automation” – this is not part of adding an EnOcean device.

**Acceptance criteria**

- Each actuator product shows its own teach-in telegram, test and
  feedback; no generic “teach in” button.

- Products without teach-in support are marked before the user starts.

- The sensor picker never offers an EEP that is not in the integration
  catalog.

- At most one telegram can be held; unheld telegrams disappear after 15
  s.

## Gateway wizard G2 – another gateway

G2 is used after the first gateway exists: a second bus line, a bus
gateway next to the FAM14, or a USB/LAN radio stick for wireless devices
out of the FAM14’s range.

**Step 1 – What kind of gateway?**

| Choice                       | Typical products              | Protocol        | RSSI                   | Use                                                     |
|------------------------------|-------------------------------|-----------------|------------------------|---------------------------------------------------------|
| Bus gateway (USB on the bus) | FGW14-USB                     | ESP2 on the bus | no                     | read/write the bus where the FAM14 stays the bus master |
| Bus gateway (additional bus) | FTD14                         | ESP2            | no                     | telegram duplication between buses                      |
| Wireless stick / LAN gateway | USB300, FAM-USB, LAN gateways | ESP3            | yes (dBm per telegram) | extra radio coverage, wireless actuators                |

The FAM14 always stays on the bus; G2 never offers to replace or remove
it.

**Step 2 – Connect and detect** – port list from plug & play; the wizard
sends a read request and shows the answer (base ID, firmware where
available). For ESP3 devices it shows a live RSSI bar from the next
received telegram.

Example ESP3 frame as a wireless gateway receives it:

| Bytes                           | Meaning                                                                                |
|---------------------------------|----------------------------------------------------------------------------------------|
| `55`                            | sync                                                                                   |
| `00 0A` `07` `01`               | data length 10 · optional length 7 · packet type 1 = RADIO_ERP1                        |
| `EB`                            | CRC8 of the header (polynomial 0x07)                                                   |
| `A5 01 00 00 09 FF 80 12 03 00` | RORG A5 (4BS) · DB3…DB0 `01 00 00 09` · sender FF-80-12-03 · status 00                 |
| `03 FF FF FF FF FF 00`          | sub-telegram count 3 · destination broadcast FF-FF-FF-FF · dBm byte · security level 0 |
| `30`                            | CRC8 of data + optional data                                                           |

**Step 3 – Base ID and senders** – shows the base ID range (128
addresses, +00 … +7F) and how HA senders are assigned: wireless gateway
= base ID + last byte of the actuator address; bus = `00-00-B0-xx`.
Conflicts with existing gateways are flagged (two gateways with
overlapping sender ranges).

**Step 4 – Assign devices** – optional: “Move these 5 wireless devices
to the new gateway” (list by RSSI, strongest gateway suggested). Moving
a wireless actuator means teaching in the new sender, so the wizard
links to Wizard B per device.

**Step 5 – Done** – gateway card in Gateways; the KPI “gateways
connected” now shows 2/2.

**Acceptance criteria**

- RSSI is only shown for ESP3 gateways.

- Overlapping sender ranges are detected before saving.

- The FAM14 cannot be removed from G2.

## Expert mode – pages in detail

Expert mode keeps every existing function; the change is order, grouping
and consistent page anatomy. Every page has the same frame: title +
one-line purpose · toolbar (filter, search, page actions on the right) ·
content · a collapsible “How does this work?” box that links to the
matching Help chapter.

**Navigation groups** (side menu or top menu, see Settings › UI)

| Group    | Pages                                               |
|----------|-----------------------------------------------------|
| OPERATE  | Overview · Devices · Gateways                       |
| DIAGNOSE | Live telegrams · Radio coverage · Statistics · Logs |
| TOOLS    | Tests · Simulation · Import / export                |
| SYSTEM   | Settings · Help · About                             |

**Page details**

| Page            | Content                                                                                                                                                                             | Key actions                                                                                     | Data source                         |
|-----------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|-------------------------------------|
| Overview        | gateway health, telegrams/min sparkline, devices by state, last 5 warnings                                                                                                          | jump to the source of each warning                                                              | statistics, gateway status          |
| Devices         | table with name, room, product, EEP, address, gateway, sender, last seen, state; column chooser; group by room/gateway/EEP                                                          | Add, edit (full form incl. EEP fields), teach in again, duplicate, remove, bulk move to gateway | `eltako/devices/form`, device store |
| Gateways        | card per gateway: type, port, protocol ESP2/ESP3, base ID, sender range used x/128, connected since, telegram rate                                                                  | reconnect, edit, add (G2), remove (with dependency list)                                        | gateway store                       |
| Live telegrams  | stream with time, gateway, direction (RX/TX), sender, RORG, raw bytes, decoded value, RSSI (ESP3 only), “known as”                                                                  | pause, filter, keep, “Create device from this”, export CSV                                      | telegram log                        |
| Radio coverage  | per wireless device: RSSI per ESP3 gateway, best gateway, trend; bus devices listed as “wired”                                                                                      | suggest gateway move                                                                            | statistics                          |
| Statistics      | telegrams per device/day, never-seen devices, unknown senders top 10                                                                                                                | add unknown sender (→ Wizard A)                                                                 | statistics                          |
| Logs            | integration log filtered to `custom_components.eltako`, level selector                                                                                                              | copy, download                                                                                  | HA log                              |
| Tests           | send a test command to a device, read actuator memory, compare memory vs configuration                                                                                              | run, show diff                                                                                  | bus / send                          |
| Simulation      | virtual gateway, inject telegrams, simulator teach-in                                                                                                                               | inject, record                                                                                  | `eltako/simulator/teach_in`         |
| Import / export | export backup (incl. general settings), restore (G4), PCT14 (G3), remove all (confirm with REMOVE)                                                                                  |                                                                                                 | `eltako/config/*`                   |
| Settings        | groups from the settings descriptor with inline help per group; UI group incl. **Menu position: Side / Top** with preview; note “These values are live – changes apply immediately” | reset group to defaults                                                                         | `eltako/settings/get`               |
| Help            | chapters from the help catalog, search, links from each page’s “How does this work?” box                                                                                            |                                                                                                 | `eltako/help/catalog`               |
| About           | versions (integration 2.2.2, eltako14bus 2.0.3, HA), gateways with firmware, links to repo, issues, changelog, licence, “Copy diagnostics”                                          | copy diagnostics                                                                                | manifest, library                   |

**Menu position Top** – the four groups become top-level tabs with
drop-downs; the active page is underlined; below 700 px both variants
collapse into the HA hamburger. The setting is stored per user in the
browser and as a default in the general settings.

**Simple ↔ expert** – the switch stays in the header. Simple view shows
Help and About in a reduced form (SHelp, SAbout); every expert page is
reachable by URL, so links from Help work in both modes.

**Acceptance criteria**

- Every function of v2.2.2 is reachable in expert mode (checked against
  the existing page list).

- Every page has the same anatomy and a link to Help.

- RSSI columns are empty, not 0, for ESP2 gateways.

- Menu position changes apply without reload.

## Telegram reference

All ESP2 checksums below were recomputed (sum of header byte through
status, low byte); the ESP3 CRC8 values were recomputed with polynomial
0x07. Sender IDs are examples.

**ESP2 frame layout (14 bytes)**

| Byte | Field                           | Values used here                                              |
|------|---------------------------------|---------------------------------------------------------------|
| 1–2  | sync                            | `A5 5A`                                                       |
| 3    | header (3 bit) + length (5 bit) | `0B` RRT receive · `6B` TRT transmit · `AB` TCT bus control   |
| 4    | ORG                             | `05` RPS · `06` 1BS · `07` 4BS                                |
| 5–8  | DB3 … DB0                       | RPS/1BS use DB3 only                                          |
| 9–12 | sender ID                       | e.g. `FF AA 80 01` (base ID + 01) or `00 00 B0 03` (bus)      |
| 13   | status                          | RPS `30` pressed (T21+NU) / `20` released · 4BS teach-in `80` |
| 14   | checksum                        | low byte of the sum of bytes 3–13                             |

**Senders (received, RX)**

| Use case              | Telegram                                    | Description                                                                                 |
|-----------------------|---------------------------------------------|---------------------------------------------------------------------------------------------|
| Rocker A0 pressed     | `A5 5A 0B 05 30 00 00 00 FE F0 12 34 30 A4` | RPS, DB3 `30` = button A0 (top left), status `30` = T21 + NU                                |
| Rocker released       | `A5 5A 0B 05 00 00 00 00 FE F0 12 34 20 64` | RPS, no button, status `20` = T21, released                                                 |
| Window contact closed | `A5 5A 0B 06 09 00 00 00 01 81 B7 44 00 97` | 1BS D5-00-01, bit 0 = closed, bit 3 = data telegram                                         |
| Temperature 20.1 °C   | `A5 5A 0B 07 00 00 7F 08 05 12 34 56 00 3A` | 4BS A5-02-05, DB1 `7F`, DB0 `08` = data                                                     |
| Sensor teach-in       | `A5 5A 0B 07 08 28 0D 80 05 12 34 56 00 70` | 4BS, DB0 `80` = LRN with EEP; FUNC 02, TYPE 05 → A5-02-05; manufacturer 0x00D (Eltako)      |
| Actuator feedback on  | `A5 5A 0B 05 70 00 00 00 05 1A 2B 3C 30 36` | RPS from the actuator, `70` = on (`50` = off); for covers `70` = top end, `50` = bottom end |

**Actuators (transmitted by HA, TX)**

| Use case                           | Telegram                                    | Description                                               |
|------------------------------------|---------------------------------------------|-----------------------------------------------------------|
| Teach-in switch/dimmer             | `A5 5A 6B 07 E0 40 0D 80 FF AA 80 01 80 C9` | A5-38-08 teach-in payload `E0 40 0D 80`, status `80`      |
| Teach-in cover                     | `A5 5A 6B 07 FF F8 0D 80 FF AA 80 02 80 A1` | H5-3F-7F teach-in payload `FF F8 0D 80`                   |
| Teach-in heating (A5-10-06 sender) | payload `40 30 0D 85`                       | room operating panel profile used for heating actuators   |
| Teach-in A5-10-12                  | payload `40 90 0D 80`                       | temperature + humidity panel profile                      |
| Switch on                          | `A5 5A 6B 07 01 00 00 09 FF AA 80 01 00 A6` | A5-38-08 command 1 (switching), DB0 `09` = data + on      |
| Dim to 60 %                        | `A5 5A 6B 07 02 3C 00 09 FF AA 80 01 00 E3` | command 2 (dimming), DB2 `3C` = 60 %, DB1 ramp 0          |
| Cover up 30 s                      | `A5 5A 6B 07 00 1E 01 08 FF AA 80 02 00 C4` | DB2 `1E` = 30 s, DB1 `01` = up, DB0 `08` = data, 1 s base |
| Bus switch on, position 3          | `A5 5A 6B 07 01 00 00 09 00 00 B0 03 00 2F` | same command with bus sender `00-00-B0-03`                |

**Bus control (TCT, header `AB`)** – used by the FAM14 scan and memory
read/write; never on air. The UI shows these only in the expert log.

**ESP3 example** – see Gateway wizard G2:
`55 00 0A 07 01 EB A5 01 00 00 09 FF 80 12 03 00 03 FF FF FF FF FF 00 30`.

**FMZ61 (extension proposal)** – the FMZ61 learns RPS rocker telegrams.
A teach-in could send a press + release of rocker A0 from the HA sender,
`A5 5A 6B 05 30 00 00 00 FF AA 80 03 30 FC` followed by
`A5 5A 6B 05 00 00 00 00 FF AA 80 03 20 BC`, while the FMZ61 is in LRN
mode. This needs a library extension (`supports_teach_in` for F6-02-01)
and a field test before it is offered in the UI.

## Backend backlog

Most of the UI runs on endpoints that exist in v2.2.2. The table lists
what each screen needs and what is missing.

**Existing websocket endpoints used by the concept**

| Endpoint                                      | Used by                                        | Change needed                                                          |
|-----------------------------------------------|------------------------------------------------|------------------------------------------------------------------------|
| `eltako/devices/form`                         | Add dialog search, sensor picker, Wizard A/B/C | add `category` and `teach_in` (method + supported) per product         |
| `eltako/devices/teach_in`                     | Wizard B                                       | return the sent frame (hex) so the expert toggle can show it           |
| `eltako/bus/teach_in_senders`                 | Wizard C, Review                               | per-device result list instead of one boolean                          |
| `eltako/config/import` (`content`, `dry_run`) | G3, G4, Review                                 | accept several files; return New/Changed/Unchanged/Conflict per device |
| `eltako/config/export`                        | Export dialog                                  | **include general settings** (`eltako_general_settings` store)         |
| `eltako/config/remove_all`                    | Remove all, G4 delete first                    | none (already leaves YAML and actuator memories alone)                 |
| `eltako/telegram_log/suggestions`             | Wizard A, sensor picker                        | return all candidates with verdict, not only plausible ones            |
| `eltako/plug_and_play/run`                    | G1, G2                                         | none                                                                   |
| `eltako/settings/get`                         | Settings                                       | add UI group with `menu_position` (side/top)                           |
| `eltako/help/catalog`                         | Help, “How does this work?” boxes              | chapter ids per page                                                   |
| `eltako/simulator/teach_in`                   | Simulation                                     | none                                                                   |

**New endpoints**

| Endpoint                            | Purpose                                                                                                      |
|-------------------------------------|--------------------------------------------------------------------------------------------------------------|
| `eltako/telegram_log/decode`        | decode one held telegram against a chosen product/EEP for the sensor picker (value + verdict per field)      |
| `eltako/bus/scan` (progress events) | G1 scan with live progress and cancel                                                                        |
| `eltako/bus/memory_plan`            | MemorySession plan → confirmation token → write → verify (eltako14bus 2.0.3)                                 |
| `eltako/attention/list`             | attention items for the simple view (sender missing, travel time not measured, never reported, gateway down) |

**Catalog fixes** (`catalog/device_catalog.py`)

| Issue                                                                            | Fix                                                                       |
|----------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| push buttons described as “Temperature sensor” in `PDF_DEVICE_CATALOG_ADDITIONS` | correct descriptions; add a test that descriptions match the EEP family   |
| FMZ61: library says F6-02-01, addition `FMZ61-230V` says A5-38-08                | one source of truth; mark teach-in “manual” until the RPS teach-in exists |
| no category per product                                                          | add category for the Add dialog chips and picker groups                   |

**Library (eltako14bus)**

| Item                                        | Status                                                              |
|---------------------------------------------|---------------------------------------------------------------------|
| `UTETeachInSession`, UTE registry (RORG D4) | in 2.0.3, not used by the integration → needed for VLD (D2) devices |
| `MemorySession`                             | in 2.0.3, not used → Wizard C write plan                            |
| RPS teach-in for F6-02-01 (FMZ14/FMZ61)     | missing → proposal in the telegram reference                        |

## Roadmap, acceptance and open questions

**Roadmap (each release usable on its own)**

| Release                       | Scope                                                                                                                          | Depends on                                          |
|-------------------------------|--------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------|
| R1 – Simple view              | My devices with cards, attention items (frontend rules), More menu, export incl. settings, remove all with REMOVE confirmation | export extension                                    |
| R2 – Add dialog + Wizard A/B  | unified Add, listen mode routing, per-profile teach-in tabs, B2 travel time, finish screen                                     | `teach_in` field in catalog, teach-in returns frame |
| R3 – Installation paths       | G1 with scan progress, G3, G4 (multi-file, extend/delete first), shared Review                                                 | `bus/scan`, import diff per device                  |
| R4 – Sensor picker + Wizard C | picker with decode + verdicts + keep-one feed; series 14 list from catalog; MemorySession plan                                 | `telegram_log/decode`, `bus/memory_plan`            |
| R5 – Expert polish            | page anatomy, nav groups, menu position Top, coverage, About diagnostics                                                       | settings UI group                                   |
| R6 – Extensions               | FMZ61 RPS teach-in, UTE for VLD devices, gateway move assistant                                                                | library 2.0.4+                                      |

**Test plan**

| Test                 | How                                                                         | Pass when                                          |
|----------------------|-----------------------------------------------------------------------------|----------------------------------------------------|
| First-time user      | 5 users without EnOcean knowledge, fresh HA, FAM14 + 2 actuators + 1 rocker | ≥ 4 of 5 finish setup without help in \< 15 min    |
| Expert parity        | checklist of all v2.2.2 functions                                           | 100 % reachable in expert mode                     |
| Teach-in per profile | FSR61, FUD61, FSB61, FSR14, FUD14, FSB14 on a test bench                    | each switches with the frame shown in the wizard   |
| Restore              | export → remove all → restore (extend and delete first)                     | identical device list and settings                 |
| Picker               | inject telegrams with the simulator                                         | verdicts match the decoder; only one telegram held |

**Open questions**

| \#  | Question                                                                              | Proposal                                                                  |
|-----|---------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| 1   | Should Wizard C write HA senders into bus actuators automatically or only on request? | on request, with the MemorySession plan shown first                       |
| 2   | Where are FMZ61 users sent until RPS teach-in exists?                                 | manual instructions in the wizard, product marked                         |
| 3   | Do we support D2-01 devices (e.g. NodOn plugs) in Wizard B?                           | yes, as own tab: ESP3 gateway required, addressed telegrams, UTE teach-in |
| 4   | Menu position: per user (browser) or global?                                          | per user, global default in settings                                      |
| 5   | Export format: one YAML or ZIP with YAML + settings JSON?                             | one YAML with a `general_settings` section, readable and diffable         |
