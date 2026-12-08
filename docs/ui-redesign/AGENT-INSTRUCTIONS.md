# Agent instructions – Eltako HA integration: web UI redesign

You are implementing the redesigned web UI of the Eltako EnOcean Home Assistant integration in the repository `grimmpp/home-assistant-eltako`.
This folder (`eltako-ui-requirements/`) is the **requirements package**. Everything you need to know about the target UI is in here.

- Frontend: `custom_components/eltako/frontend/`. Plain ES modules, no build step.
- Backend websocket API: `custom_components/eltako/`. Python.
- Baseline: **v2.2.4**.

## 1. Requirements package – what is where

| Path in this package | Content | Authority |
|---|---|---|
| `requirements/spec.md` | Implementation spec, §0–§20 (also as `.pdf` / `.docx`) | **Single source of truth for behaviour** |
| `requirements/ux-concept.md` | UX concept: reasoning, simple vs expert, wizard flows | Background / tie-breaker |
| `screenshots/NN *.png` | Target look of all 34 screens (`screenshots/index.html` = gallery) | **Source of truth for layout** |
| `mockups/*.dc.html`, `canvas.json` | Mockup sources of the screens (need a design-canvas runtime; read them as HTML/CSS/JS reference, do not ship them) | Reference only |
| `fixtures/pct14/Musterhaus_*.xml` | Three PCT14 project exports (EG / 1.OG / 2.OG), 61 / 70 / 66 devices. **Anonymised**: structure is real, IDs, base IDs and room names are fictitious | Test data |
| `fixtures/usb300-decentral-actuators.json` | USB300 radio gateway with 4 decentral actuators (spec §8.3) | Test data |
| `reference/generators/*.py` | Scripts that produced the mockups from the fixtures. Contains working parsing / frame / CRC helpers (`pct_data.py`, `usb300.py`, `sim_send.py`) | Reference only, not production code |
| `CLAUDE.md` | Standing rules for every session | Copy to repo root |

### Screenshot → spec section map

| Screenshot | Spec § |
|---|---|
| 01, 03, 04 | §4 Simple view (+ §15 Help/About) |
| 02 | §7 Devices |
| 05–21 | §5 Add dialog & wizards (16 = superseded variant, do **not** implement) |
| 22 | §2 Shell / expert navigation |
| 23 | §6 Overview |
| 24 | §8 Buses & radio |
| 25 | §9 Live telegrams |
| 26, 27 | §10 Radio reception, Reception |
| 28 | §11 Statistics & Grafana |
| 29, 30 | §12 Logs, Tests |
| 31 | §13 Simulation |
| 32 | §14 Settings |
| 33, 34 | §15 Help, About |

Screenshots show mock data and a version string "v2.2.3". Take the layout from them, not the numbers.

## 2. Setup (do this first)

Run from the repo root:

```bash
bash <path-to>/eltako-ui-requirements/setup.sh .
```

The script copies:
- the package to `docs/ui-redesign/`;
- the fixtures to `tests/fixtures/ui-redesign/`;
- `CLAUDE.md` to the repo root. If one exists already, it writes `CLAUDE.ui-redesign.md` instead; then merge it into `CLAUDE.md` by hand and keep the existing content.

From then on, refer to `docs/ui-redesign/…` paths only.

## 3. Non-negotiable rules

1. **No feature loss and no regression.** Every row of the feature parity matrix (spec §3: H1–H18, O1–O6, D1–D12, C1, K1, T1–T4, R1, S1, ST1, L1, TE1, SI1, SE1, HE1, A1) must work afterwards exactly as in v2.2.4, or better. The same holds for every function you find in v2.2.4 that the matrix misses (see Phase 0).
2. **Existing contracts stay.** The following change additively only:
   - `eltako/*` websocket commands: same names, parameters and response shapes, plus new optional fields;
   - settings keys and `localStorage` keys;
   - hash routes and `page.modes`;
   - time-series tags and fields, so existing Grafana dashboards keep working.
3. **Tech constraints.** No bundler, no new runtime dependencies. Reuse `frontend/lib/*`: `activity`, `api`, `details`, `entity_hub`, `form`, `styles`, `telegram_form`, `utils`. Use HA CSS variables for light and dark theme.
4. **Busy locks.** Every bus action uses `data-busy-block`, `applyBusyLocks` and `eltako/bus/cancel`, together with the activity banner.
5. **Simulation never touches real hardware.** Simulated gateways never write to a real serial port.
6. **English UI strings.** Collect them in one dictionary object per page.
7. **No real installations.** Run against the simulator and fixtures only.
8. **Data protection.** Use only the anonymised fixtures in this package. Never add real customer installation data (PCT14 exports, EnOcean IDs, base IDs, room names, customer names) to the repo, tests, docs, commits or screenshots. If you come across such data, stop and ask.
9. **Git.** One branch per step. Commit locally. **No push, no PR, no release** unless I ask.

## 4. How to work

### Phase 0 – Understand (no production code changes)

1. Read `docs/ui-redesign/requirements/spec.md` completely, then skim `ux-concept.md` and look at every screenshot.
2. Inventory v2.2.4, per page and `lib` module:
   - ws commands;
   - buttons and actions;
   - columns and filters;
   - `localStorage` keys;
   - settings keys.

   Write the result to `docs/ui-redesign/inventory-v2.2.4.md`.
3. Map the inventory to the parity matrix. Put every function the matrix misses into `docs/ui-redesign/parity-additions.md`; these are must-keep too. Create `docs/ui-redesign/parity-checklist.md` with one row per parity ID and per addition.
4. Collect conflicts and gaps in `docs/ui-redesign/open-questions.md`.
5. Report the plan for PR 1 and the open questions. **Wait for my OK.**

### Phase 1–10 – Implement in the PR order of spec §20.1

| PR | Scope (spec §) |
|---|---|
| 1 | Shell: nav groups, menu position, header icon, shared runtime, `ctx.openAdd` (§2) |
| 2 | Backend additive fields + `attention/list` + `telegram_log/decode` (§16, §17) |
| 3 | Simple view: all devices, gear icon and HA icon per card, filter chips (§4) |
| 4 | Add dialog & wizards, multi-file PCT14 import with diff (§5) |
| 5 | Buses & radio + `bus/memory_plan` (§8) |
| 6 | Live telegrams: send-form live preview, values only in range (§9) |
| 7 | Settings export/import wizard with undo (§14) |
| 8 | Simulation improvements SI-a … SI-h (§13) |
| 9 | Statistics tags, Grafana dashboards, `eltako_tests` (§11, §12) |
| 10 | Overview and Devices refinements, Help/About (§6, §7, §15) |

For **each** PR:

1. Create branch `ui/<nn>-<topic>` from the previous step.
2. Implement only that scope. Keep diffs focused and don't reformat unrelated code.
3. Add tests (section 5) and run all tests.
4. Tick the touched parity rows in `parity-checklist.md`, each with a one-line note on how you verified it.
5. Run the standalone web UI or an HA dev instance with a simulated gateway loaded with the fixtures. Take Playwright screenshots in light and dark theme to `docs/ui-redesign/verify/<nn>-<page>-{light,dark}.png`, compare them with the target screenshot and fix layout deviations.
6. Commit with a clear message.
7. Report:
   - what changed;
   - parity rows verified;
   - test results;
   - screenshots;
   - open questions.

   **Wait for my OK** before the next PR.

## 5. Tests (required)

- **Python unit tests**:
  - Golden frames, spec §18.2: encode → decode → identical bytes. The FWG14MS frame is `A5 5A 0B 07 1E 5A 03 18 FF D0 10 02 00 86` (checksum `86`).
  - PCT14 little-endian address import (`2B4AF1FE` → `FE-F1-4A-2B`).
  - KeyFunction mapping 2 / 30 / 67.
  - Settings import result classes `change / same / invalid / locked / kept / ignored`, plus undo.
  - All `dry_run` paths.
- **JS unit tests (`node --test`, no framework)**:
  - ESP2 checksum (low byte of the sum of bytes 3–13);
  - ESP3 CRC8 (polynomial 0x07);
  - range check: out-of-range values are never shown converted;
  - grouping rules (§17.4).
- **Integration tests with the simulator and fixtures**:
  - Import of the three PCT14 files gives EG 61 / 1.OG 70 / 2.OG 66 = **201** devices. The Simple view shows all of them, none hidden.
  - FGW14 and FTD14 appear as bus gateways, not as devices.
  - The USB300 fixture shows 4 actuators (1 not taught in) on Buses & radio.
  - Simulated FAM14 bus scan returns modules.
  - Teach-in returns the sent frame.

## 6. Definition of done

Spec §20.3 is fully ticked:

- [ ] All parity rows and all `parity-additions.md` rows work as in v2.2.4 or better.
- [ ] Simple view shows all 201 fixture devices.
- [ ] Buses & radio shows 3 buses + USB300 with correct counts.
- [ ] Send-preview frames equal the tx frames.
- [ ] Settings export → import round trip is identical, and undo works.
- [ ] All tests pass without hardware.
- [ ] No console errors in HA light, HA dark and the standalone web UI.
- [ ] Existing Grafana dashboards are unchanged.
- [ ] 500 devices: first render < 1 s, filter < 100 ms (§19).

## 7. When in doubt

- Spec vs existing v2.2.4 behaviour → existing behaviour wins. Log it in `open-questions.md` and ask.
- Spec is silent → make the smallest change consistent with the screenshots and the UX concept, and log the decision.
- Spec vs screenshot → spec wins for behaviour, screenshot wins for layout.
- EnOcean protocol details → never guess. Use spec §17/§18, the existing decoder code and `reference/generators/`. If all of them are silent, ask.
