# UI redesign open questions

These are decisions or dependencies identified during Phase 0. They are deliberately recorded
before implementation so a later UI change does not silently choose a behaviour.

| ID | Question / gap | Proposed handling |
|---|---|---|
| Q1 | The specification requires ten ordered implementation steps and says to wait after each step. | Start with PR 1 (shell) after approval; keep each step independently testable. |
| Q2 | The target version in screenshots is illustrative (`v2.2.3`) while the package baseline is v2.2.4. | Use the live manifest/version from the repository; never hard-code the screenshot number. |
| Q3 | `buses` is a new route/page, but no current page or backend command provides the full required memory plan. | Add the page only with additive `bus/memory_plan` support; retain Overview and Devices. |
| Q4 | Settings currently expose descriptor groups but no `ui_menu_position` field. | Add an additive backend descriptor and default `top`; browser override wins. |
| Q5 | Attention states need sender-missing/offline/never-reported/weak-signal data not consistently present in current responses. | Add `attention/list` and optional fields; keep feature detection for older responses. |
| Q6 | Add dialog and wizard flows need shared state while current add actions are page-local. | Introduce `ctx.openAdd(options)` in the shell; route existing entry points through it without removing old routes. |
| Q7 | Multi-file PCT14 import diff/merge semantics are not represented by current response shapes. | Extend import additively with per-device result classes and test add/replace/skip. |
| Q8 | Settings export/import and undo need new websocket commands. | Add `settings/export` and `settings/import`; preserve current `settings/get/set/reset`. |
| Q9 | Telegram decode and send-preview requirements depend on decoder coverage/range metadata. | Add `telegram_log/decode`; never display a converted value when `in_range` is false. |
| Q10 | MemorySession and `bus/memory_plan` depend on eltako14bus 2.0.3 APIs. | Detect library support and expose an explanatory unsupported state instead of guessing. |
| Q11 | Screenshots contain mock data and must not be copied into production tests. | Use only the anonymised fixtures under `tests/fixtures/ui-redesign`. |
| Q12 | Browser/standalone visual verification needs a runnable simulator and screenshot tool. | Run fixture-backed standalone/HA checks before declaring each implementation step complete. |
| Q13 | Existing local changes predate this redesign work. | Preserve them; do not include them in redesign commits unless explicitly requested. |
