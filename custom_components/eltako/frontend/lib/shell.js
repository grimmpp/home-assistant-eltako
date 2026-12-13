/**
 * Pure helpers of the panel shell (eltako-panel.js) - no DOM, so they run under `node --test`.
 */

/**
 * Expert navigation groups (spec §2.3). A group is only shown when at least one of its pages
 * is visible; ids of pages which do not exist (yet, e.g. "buses") or are hidden are skipped.
 */
export const NAV_GROUPS = [
  { id: "operate", label: "Operate", pages: ["overview", "devices", "buses", "control", "configurations"] },
  { id: "diagnose", label: "Diagnose", pages: ["telegrams", "radio", "reception", "statistics", "logs"] },
  { id: "tools", label: "Tools", pages: ["tests", "simulation"] },
  { id: "system", label: "System", pages: ["settings", "help", "about"] },
];

export const MENU_POSITIONS = ["top", "side"];

/**
 * The visible expert pages sorted into NAV_GROUPS. Groups without a visible page are dropped.
 * A page which no group lists is never lost: it lands in a trailing "More" group, so adding a
 * page without touching NAV_GROUPS cannot make it unreachable.
 *
 * @param {{id: string}[]} pages visible pages of the expert mode
 */
export function navGroupsFor(pages) {
  const grouped = new Set(NAV_GROUPS.flatMap((group) => group.pages));
  const groups = NAV_GROUPS.map((group) => ({
    id: group.id, label: group.label,
    pages: group.pages.map((id) => pages.find((page) => page.id === id)).filter(Boolean),
  }));
  const rest = pages.filter((page) => !grouped.has(page.id));
  if (rest.length) groups.push({ id: "more", label: "More", pages: rest });
  return groups.filter((group) => group.pages.length);
}

/**
 * Menu position (spec §2.4): the per-browser value wins over the backend setting
 * `ui_menu_position`; anything else than "top" / "side" counts as not set. Default "top".
 *
 * @param {string|null} local value of localStorage["eltako-menu-position"]
 * @param {Record<string, any>} generalSettings integration_info.general_settings
 */
export function resolveMenuPosition(local, generalSettings) {
  if (MENU_POSITIONS.includes(local)) return local;
  const configured = (generalSettings || {}).ui_menu_position;
  return MENU_POSITIONS.includes(configured) ? configured : "top";
}

/**
 * ctx.openAdd options (spec §2.6) with every field present:
 * { product, address, gatewayId (number|null), suggestion: { eep, platform, name }, wizard }.
 */
export function normalizeAddOptions(options = {}) {
  const suggestion = options.suggestion || {};
  const raw = options.gatewayId;
  const gatewayId = raw === undefined || raw === null || raw === "" ? null : Number(raw);
  return {
    product: options.product || null,
    address: options.address || "",
    gatewayId: Number.isNaN(gatewayId) ? null : gatewayId,
    suggestion: { eep: suggestion.eep || "", platform: suggestion.platform || "", name: suggestion.name || "" },
    wizard: options.wizard || null,
    gatewayType: options.gatewayType || "",
  };
}

/**
 * Where ctx.openAdd goes (spec §2.6 / §5.10): the Add dialog for a plain "+ Add", the v2.2.4
 * form for a prefilled hand-over (unknown address with suggestion, bus channel) - the wizards
 * of those paths (A, C) come with part 2 of the Add flow, and the prefill must not get lost.
 * @returns {"dialog"|"form"}
 */
export function routeAdd(normalized) {
  const suggestion = normalized.suggestion || {};
  const prefilled = normalized.address || suggestion.eep || suggestion.platform || suggestion.name
    || normalized.wizard === "series14";
  return prefilled ? "form" : "dialog";
}
