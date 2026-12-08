/**
 * Frame of every wizard of the Add flow (spec §5): a dialog of 1040 px (max-height 92 vh,
 * scrolling body) with a back arrow, title, ×, an optional stepper, the step body and a footer
 * with a note on the left and the buttons on the right.
 *
 * The frame is plain markup. Interaction is wired by the controller (add_wizard.js) through
 * event delegation on the outlet, using these attributes:
 *   data-wz-action="<name>"   click → action of the current view
 *   data-wz-field="<name>"    input/change → value stored in the view state (no re-render)
 */
import { escapeHtml } from "../utils.js";

export const WIZARD_STYLES = `
  .wz-overlay { position: fixed; inset: 0; z-index: 45; display: flex; align-items: center;
                justify-content: center; padding: 16px; box-sizing: border-box;
                background: color-mix(in srgb, #0b1624 55%, transparent); }
  .wz-card { background: var(--eltako-card); color: var(--primary-text-color, #212121);
             border: 1px solid var(--eltako-border); border-radius: 14px;
             width: min(1040px, 100%); max-height: 92vh; display: flex; flex-direction: column;
             box-shadow: 0 18px 50px rgba(0,0,0,.32); overflow: hidden; }
  .wz-head { display: flex; align-items: flex-start; gap: 12px; padding: 20px 24px 12px; }
  .wz-head h2 { margin: 0; font-size: 1.2rem; font-weight: 500; }
  .wz-head .wz-sub { color: var(--eltako-muted); font-size: .82rem; margin-top: 3px; }
  .wz-head .wz-titles { flex: 1 1 auto; min-width: 0; }
  .wz-icon-btn { background: none; border: none; cursor: pointer; font-size: 1.15rem; line-height: 1;
                 padding: 6px 8px; border-radius: 8px; color: var(--primary-text-color, #212121); }
  .wz-icon-btn:hover { background: var(--eltako-hover); }
  .wz-steps { display: flex; gap: 8px; padding: 0 24px 12px; border-bottom: 1px solid var(--eltako-border); }
  .wz-step { flex: 1 1 0; min-width: 0; border-top: 3px solid var(--eltako-border); padding-top: 6px;
             font-size: .76rem; color: var(--eltako-muted); white-space: nowrap; overflow: hidden;
             text-overflow: ellipsis; }
  .wz-step.done { border-top-color: var(--success-color, #2e7d32); color: var(--success-color, #2e7d32); }
  .wz-step.active { border-top-color: var(--eltako-accent); color: var(--eltako-accent); font-weight: 600; }
  .wz-body { padding: 18px 24px; overflow: auto; flex: 1 1 auto; display: flex; flex-direction: column;
             gap: 14px; }
  .wz-foot { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 14px 24px;
             border-top: 1px solid var(--eltako-border); background: var(--eltako-tint); }
  .wz-foot .wz-note { flex: 1 1 240px; color: var(--eltako-muted); font-size: .8rem; }
  .wz-section-label { font-size: .7rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
                      color: var(--eltako-muted); }
  .wz-section-label span { text-transform: none; letter-spacing: 0; font-weight: 400; margin-left: 8px; }
  .wz-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }
  .wz-tile { display: flex; gap: 12px; align-items: flex-start; text-align: left; font: inherit;
             background: var(--eltako-card); color: inherit; border: 1px solid var(--eltako-border);
             border-radius: 12px; padding: 14px; cursor: pointer; }
  .wz-tile:hover:not(:disabled) { border-color: var(--eltako-accent); background: var(--eltako-tint); }
  .wz-tile:disabled { cursor: not-allowed; opacity: .55; }
  .wz-tile.wz-dashed { border-style: dashed; background: var(--eltako-tint); }
  .wz-tile .wz-tile-icon { flex: 0 0 36px; height: 36px; border-radius: 9px; display: flex;
                           align-items: center; justify-content: center; color: var(--eltako-accent);
                           background: var(--eltako-tint-strong); --mdc-icon-size: 20px; }
  .wz-tile b { display: block; font-weight: 500; margin-bottom: 2px; }
  .wz-tile small { color: var(--eltako-muted); font-size: .8rem; display: block; }
  .wz-search { width: 100%; box-sizing: border-box; font: inherit; padding: 10px 12px; border-radius: 10px;
               border: 1px solid var(--eltako-border); background: var(--eltako-card); color: inherit; }
  .wz-chips { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .wz-chip { font: inherit; font-size: .8rem; padding: 4px 12px; border-radius: 999px; cursor: pointer;
             border: 1px solid var(--eltako-border); background: var(--eltako-card); color: inherit; }
  .wz-chip.active { border-color: var(--eltako-accent); color: var(--eltako-accent);
                    background: var(--eltako-tint-strong); font-weight: 600; }
  .wz-results { display: flex; flex-direction: column; border: 1px solid var(--eltako-border);
                border-radius: 10px; max-height: 260px; overflow: auto; }
  .wz-result { display: flex; gap: 10px; align-items: baseline; text-align: left; font: inherit;
               background: none; color: inherit; border: none; border-bottom: 1px solid var(--eltako-border);
               padding: 8px 12px; cursor: pointer; }
  .wz-result:last-child { border-bottom: none; }
  .wz-result:hover { background: var(--eltako-hover); }
  .wz-result .mono { font-size: .75rem; color: var(--eltako-muted); margin-left: auto; white-space: nowrap; }
  .wz-result .wz-route { font-size: .72rem; color: var(--eltako-accent); white-space: nowrap; }
  .wz-drop { border: 2px dashed var(--eltako-border); border-radius: 12px; padding: 28px 18px;
             text-align: center; background: var(--eltako-tint); }
  .wz-drop.over { border-color: var(--eltako-accent); }
  .wz-drop h3 { margin: 6px 0; font-weight: 500; }
  .wz-drop p { color: var(--eltako-muted); margin: 4px 0 12px; font-size: .85rem; }
  .wz-panel { border: 1px solid var(--eltako-border); border-radius: 12px; padding: 12px 14px; }
  .wz-panel.ok { border-color: color-mix(in srgb, var(--success-color, #2e7d32) 50%, transparent);
                 background: color-mix(in srgb, var(--success-color, #2e7d32) 9%, transparent); }
  .wz-panel.warn { border-color: color-mix(in srgb, var(--eltako-warn) 60%, transparent);
                   background: color-mix(in srgb, var(--eltako-warn) 10%, transparent); }
  .wz-panel.error { border-color: color-mix(in srgb, var(--error-color, #c62828) 55%, transparent);
                    background: color-mix(in srgb, var(--error-color, #c62828) 9%, transparent); }
  .wz-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
  .wz-table th, .wz-table td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--eltako-border); }
  .wz-table th { color: var(--eltako-muted); font-weight: 500; font-size: .75rem; }
  .wz-grid { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 18px; }
  .wz-side { border-right: 1px solid var(--eltako-border); padding-right: 14px; font-size: .85rem;
             display: flex; flex-direction: column; gap: 10px; }
  .wz-side .done { color: var(--success-color, #2e7d32); }
  .wz-side .active { color: var(--eltako-accent); font-weight: 600; }
  .wz-side .todo { color: var(--eltako-muted); }
  .wz-field { display: flex; flex-direction: column; gap: 4px; }
  .wz-field label { font-size: .82rem; font-weight: 500; }
  .wz-field input, .wz-field select { font: inherit; padding: 8px 10px; border-radius: 8px;
                                      border: 1px solid var(--eltako-border); background: var(--eltako-card);
                                      color: inherit; }
  .wz-field .hint { color: var(--eltako-muted); font-size: .76rem; }
  .wz-two { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 18px; align-items: start; }
  .wz-preview { border: 1px solid var(--eltako-border); border-radius: 12px; padding: 12px 14px; }
  .wz-preview .wz-preview-title { display: flex; justify-content: space-between; gap: 8px; font-weight: 500; }
  .wz-preview small { color: var(--eltako-muted); }
  .wz-big { font-size: 2rem; font-variant-numeric: tabular-nums; }
  .wz-link { background: none; border: none; padding: 0; font: inherit; color: var(--eltako-accent);
             text-decoration: underline; cursor: pointer; }
  @media (max-width: 760px) {
    .wz-grid, .wz-two { grid-template-columns: minmax(0, 1fr); }
    .wz-side { border-right: none; border-bottom: 1px solid var(--eltako-border); padding: 0 0 10px; }
    .wz-head, .wz-body, .wz-foot { padding-left: 14px; padding-right: 14px; }
    .wz-steps { padding-left: 14px; padding-right: 14px; }
  }
`;

/**
 * @param {object} frame
 * @param {string} frame.title
 * @param {string} [frame.subtitle]
 * @param {string[]} [frame.steps] stepper labels
 * @param {number} [frame.current] index of the active step
 * @param {boolean} [frame.back] show the back arrow (action "back")
 * @param {string} frame.body markup of the step
 * @param {string} [frame.note] footer text on the left
 * @param {string} [frame.actions] footer buttons (markup)
 */
export function renderWizardFrame({ title, subtitle = "", steps = [], current = 0, back = false,
                                    body, note = "", actions = "" }) {
  const stepper = steps.length ? `
    <div class="wz-steps">
      ${steps.map((label, index) => `
        <div class="wz-step ${index < current ? "done" : index === current ? "active" : ""}">
          ${index < current ? "✓ " : `${index + 1} · `}${escapeHtml(label)}</div>`).join("")}
    </div>` : "";
  return `
    <aside class="wz-overlay" data-wz-backdrop>
      <div class="wz-card" role="dialog" aria-modal="true" aria-label="${escapeHtml(title)}">
        <div class="wz-head">
          ${back ? `<button class="wz-icon-btn" data-wz-action="back" aria-label="Back">&larr;</button>` : ""}
          <div class="wz-titles">
            <h2>${escapeHtml(title)}</h2>
            ${subtitle ? `<div class="wz-sub">${escapeHtml(subtitle)}</div>` : ""}
          </div>
          <button class="wz-icon-btn" data-wz-action="close" aria-label="Close">&times;</button>
        </div>
        ${stepper}
        <div class="wz-body">${body}</div>
        <div class="wz-foot">
          <span class="wz-note">${note}</span>
          ${actions}
        </div>
      </div>
    </aside>`;
}
