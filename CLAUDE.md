# CLAUDE.md – home-assistant-eltako

## Project
Eltako EnOcean integration for Home Assistant. Backend: Python in `custom_components/eltako/`. Web UI: plain ES modules in `custom_components/eltako/frontend/` (no build step, no bundler).

## UI redesign – sources of truth
- `docs/ui-redesign/AGENT-INSTRUCTIONS.md` – how to work (phases, PR order, tests, definition of done)
- `docs/ui-redesign/requirements/spec.md` – behaviour
- `docs/ui-redesign/screenshots/` – target layout
- `docs/ui-redesign/parity-checklist.md` – must stay green
- Test data: `tests/fixtures/ui-redesign/` (3 PCT14 XML = 201 devices, USB300 with 4 actuators)

## Rules
- Never remove or weaken an existing v2.2.4 function (parity matrix, spec §3).
- WS API, settings keys, localStorage keys, routes, time-series tags: additive changes only.
- Reuse `frontend/lib/*`; no new runtime dependencies.
- Every bus action uses the activity lock (`data-busy-block`, `applyBusyLocks`, `eltako/bus/cancel`).
- Simulation never writes to real serial ports. Never test against real hardware.
- UI text in English, one string dictionary per page. Theme via HA CSS variables (light + dark).
- One branch per step (`ui/<nn>-<topic>`), commit locally; no push, PR or release without explicit OK.
- Stop after each step and report; wait for OK.
- Data protection: test data are anonymised (`Musterhaus_*`). Never commit real customer installation data (PCT14 exports, EnOcean/base IDs, room or customer names).

## EnOcean facts (do not guess)
- ESP2: `A5 5A`, header `0B` rx / `6B` tx / `AB` cmd, ORG `05` RPS / `06` 1BS / `07` 4BS, checksum = low byte of sum of bytes 3–13.
- ESP3: `55`, CRC8 poly 0x07 over header and over data+optional.
- PCT14 XML IDs are little endian (`2B4AF1FE` → `FE-F1-4A-2B`).
- HA sender: bus `00-00-B0-xx`; radio = gateway base ID + offset 1…127.
- FAM14 (ESP2) has no dBm.
- KeyFunction 2 = rocker top on, 30 = four-fold push button, 67 = A5-04-02 temp/humidity sensor.
- FGW14 / FTD14 are bus gateway modules, not devices.

## Commands (adjust if the repo differs)
- Python tests: `pytest -q`
- JS unit tests: `node --test 'custom_components/eltako/frontend/tests/*.test.mjs'` (Node ≥ 22 no longer accepts a directory)
- UI check: standalone web UI or HA dev instance with a simulated gateway; Playwright screenshots to `docs/ui-redesign/verify/`.
