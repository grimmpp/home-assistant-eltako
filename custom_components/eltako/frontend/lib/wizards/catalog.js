/**
 * The product catalog of the Add dialog, read from `eltako/devices/form` (spec §5.1: "catalog
 * from eltako/devices/form", never a static list). Pure functions - no DOM, node-testable.
 */

/** platforms whose devices are switched by Home Assistant (they need a sender address) */
export const ACTUATOR_PLATFORMS = ["light", "switch", "cover", "climate", "fan"];
export const SENSOR_PLATFORMS = ["binary_sensor", "sensor"];

/**
 * Series 14 modules carry "14" right after a letter in their type name (FSR14_2x, FD2G14,
 * F2L14, FHK14, FTS14EM, DSZ14DRS); wireless devices carry 61/62/70/71/... instead.
 * Interim rule until `eltako/devices/form` returns a `category` (spec §16.2, PR 2); when a
 * template already has `category`, that wins.
 */
export function isSeries14(template) {
  if (template && template.category) return template.category === "series14";
  return /[A-Z]14(?!\d)/i.test(String((template || {}).hw_type || ""));
}

/**
 * One flat list of every template of every platform.
 * @returns {{platform: string, platformLabel: string, value: string, hw_type: string,
 *            description: string, eep: string, sender_eep?: string, gfvs_eep?: string}[]}
 */
export function flattenCatalog(form) {
  const entries = [];
  for (const platform of (form || {}).platforms || []) {
    for (const template of platform.device_types || []) {
      entries.push({ ...template, platform: platform.platform, platformLabel: platform.label || platform.platform });
    }
  }
  return entries;
}

/**
 * Which wizard a catalog entry belongs to (spec §5.1 routing rules). Part 1 of the Add flow
 * implements B (wireless actuator); A (sensor/push button) and C (series 14) open the
 * existing descriptor form with the template preselected until they exist.
 * @returns {"wireless_actuator"|"series14"|"sensor"|"other"}
 */
export function routeOf(entry) {
  if (isSeries14(entry)) return "series14";
  if (ACTUATOR_PLATFORMS.includes(entry.platform) && entry.sender_eep) return "wireless_actuator";
  if (SENSOR_PLATFORMS.includes(entry.platform)) return "sensor";
  return "other";
}

/** Case-insensitive substring search over type, description, EEP and platform. */
export function searchCatalog(entries, query, { platforms = null, limit = 40 } = {}) {
  const words = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
  const hits = entries.filter((entry) => {
    if (platforms && !platforms.includes(entry.platform)) return false;
    const haystack = `${entry.hw_type} ${entry.description} ${entry.eep} ${entry.sender_eep || ""} `
      + `${entry.platformLabel}`;
    const lower = haystack.toLowerCase();
    return words.every((word) => lower.includes(word));
  });
  // a type name that starts with the query first (typing "FSR61" lists FSR61 before FSR61NP-230V's cousins)
  const first = words[0] || "";
  hits.sort((a, b) => {
    const aStarts = a.hw_type.toLowerCase().startsWith(first) ? 0 : 1;
    const bStarts = b.hw_type.toLowerCase().startsWith(first) ? 0 : 1;
    return aStarts - bStarts || a.hw_type.localeCompare(b.hw_type) || a.platform.localeCompare(b.platform);
  });
  return hits.slice(0, limit);
}

/** The wireless actuators of the catalog (Wizard B), one entry per type + platform. */
export function wirelessActuators(entries) {
  return entries.filter((entry) => routeOf(entry) === "wireless_actuator")
    .sort((a, b) => a.hw_type.localeCompare(b.hw_type) || a.platform.localeCompare(b.platform));
}

/* ------------------------------------------------------------------ addresses */

export function parseAddress(text) {
  const match = /^([0-9A-F]{2})-([0-9A-F]{2})-([0-9A-F]{2})-([0-9A-F]{2})$/i.exec(String(text || "").trim());
  return match ? parseInt(match.slice(1).join(""), 16) >>> 0 : null;
}

export function formatAddress(value) {
  const hex = (value >>> 0).toString(16).toUpperCase().padStart(8, "0");
  return hex.match(/../g).join("-");
}

/**
 * Sender address of Home Assistant for a new actuator - the same convention as the add popup
 * of My devices (pages/home.js _fillSenderId) and the automatic detection: a bus position xx
 * gets 00-00-B0-xx (or the next free one), a wireless actuator the next free address of the
 * 128 ids of the gateway's base id (offset 1…127).
 *
 * @param {string} address actuator address
 * @param {string|null} baseId base id of the sending gateway
 * @param {{address?: string, external_address?: string, sender?: {id?: string}}[]} devices configured devices
 */
export function suggestSenderId(address, baseId, devices = []) {
  const used = new Set();
  for (const device of devices) {
    if (device.address) used.add(String(device.address).toUpperCase());
    if (device.external_address) used.add(String(device.external_address).toUpperCase());
    if ((device.sender || {}).id) used.add(String(device.sender.id).toUpperCase());
  }
  const normalized = String(address || "").toUpperCase();
  if (/^00-00-00-[0-9A-F]{2}$/.test(normalized)) {
    const position = parseInt(normalized.slice(-2), 16);
    for (const value of [0xB000 + position, ...Array.from({ length: 255 }, (_, i) => 0xB001 + i)]) {
      const candidate = formatAddress(value);
      if (!used.has(candidate)) return candidate;
    }
    return "";
  }
  const base = parseAddress(baseId);
  if (base === null) return "";
  for (let offset = 1; offset < 128; offset++) {
    const candidate = formatAddress(base + offset);
    if (!used.has(candidate)) return candidate;
  }
  return "";
}

/** Files the import wizards accept - the same list as the v2.2.4 import buttons. */
export const IMPORT_ACCEPT = ".eodm,.xml,.yaml,.yml,.txt";
