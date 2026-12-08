# Parity additions not represented by the matrix

The matrix in the specification covers the visible page features. The following existing runtime
contracts are also part of the baseline and must not regress during the redesign.

| ID | Existing capability | Verification target |
|---|---|---|
| X1 | Frontend source-version polling and automatic reload | `eltako/frontend/version` continues polling every 5 s |
| X2 | Telegram subscription and 500-entry shell buffer | all pages still receive `onTelegram`; oldest entries are discarded |
| X3 | Recording-disabled notice | pages that require telegram recording explain how to enable it |
| X4 | Activity banner and per-bus cancellation | all long-running bus actions expose progress, reason and cancel |
| X5 | Busy-lock propagation | matching `data-busy-block` controls are disabled and explain why |
| X6 | Standalone-only page filtering | Control and Configurations are not offered in HA, but remain available standalone |
| X7 | HA navigation integration | HA menu button and `hass-toggle-menu` fallback remain functional |
| X8 | HA entity state patching | simple cards update without destroying an open form, popup or text input |
| X9 | Eltako static frontend route | all ES modules, icons and image fallbacks remain served in HA and standalone |
| X10 | Configuration import/export formats | YAML, EODM/PCT14 and telegram import paths remain available where currently supported |
| X11 | CSV/JSONL downloads | filenames and existing export contents remain compatible |
| X12 | Error contract and visible API errors | websocket errors remain visible and do not silently look like success |
| X13 | Existing local storage | mode, setup-guide and reception-spot keys remain readable |
| X14 | Existing hash links | old routes, especially `#/overview`, remain valid |
| X15 | Simulation safety | simulated gateways never open or write a real serial port |
| X16 | Theme compatibility | light, dark and custom HA CSS variables remain usable |
