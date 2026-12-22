"""Support for Eltako devices."""
import hashlib
import os

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ID, CONF_NAME
from homeassistant.helpers.typing import ConfigType
from homeassistant.components.frontend import DATA_PANELS, async_register_built_in_panel
from homeassistant.components import panel_custom
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er


from ..const import GatewayDeviceType
from .gateway import AddressExpression, DOMAIN, EnOceanGateway, GATEWAY_DEFAULT_NAME, LOGGER, b2s
from ..const import (BAUD_RATE_DEVICE_TYPE_MAPPING, CONF_BASE_ID, CONF_CORE_ENTRY, CONF_DEVICE_TYPE,
                     CONF_ENABLE_FRONTEND, CONF_ENABLE_TEACH_IN_BUTTONS, CONF_GATEWAY_ADDRESS,
                     CONF_GATEWAY_AUTO_RECONNECT, CONF_GATEWAY_BUS_ID, CONF_GATEWAY_DESCRIPTION, CONF_GATEWAY_MESSAGE_DELAY,
                     DEFAULT_GATEWAY_MESSAGE_DELAY, DEFAULT_SENDER_ADDRESS_OFFSET,
                     CONF_GATEWAY_PORT, CONF_GATEWAY_RECONNECT_TIMEOUT, CONF_GERNERAL_SETTINGS,
                     CONF_LOG_ENOCEAN_TELEGRAMS, CONF_SERIAL_PATH, CONF_SENDER_ADDRESS_OFFSET,
                     CORE_TITLE, DATA_ADDITIONAL_SENDERS, DATA_ELTAKO, DATA_ENTITIES, DATA_INITIAL_DETECTION,
                     DATA_MANUAL_GATEWAY_PATHS, DATA_PENDING_RELOADS, DATA_YAML_CONFIGURED, ELTAKO_CONFIG, INTEGRATION_DIR, OLD_CORE_TITLES,
                     OLD_GATEWAY_DEFAULT_NAME, PANEL_ICON, PANEL_JS_FILE, PANEL_STATIC_URL, PANEL_TITLE,
                     PANEL_URL_PATH, PANEL_WEBCOMPONENT, PLATFORMS)

from .virtual_network_gateway import VirtualNetworkGateway, VIRT_GW_PORT
from .websocket import register_websockets
from . import onboarding
# this is the wiring point of the integration - it is the one module which reaches into every
# subpackage, because async_setup() below has to start all of them
from ..config import config_helpers, config_import, device_config, gateway_config, general_settings
from ..config.schema import CONFIG_SCHEMA
from ..observation import bus_members, device_activity, integration_log, reception
from ..observation.enocean_logger import async_setup_telegram_logger, is_telegram_logging_enabled
from ..tools import device_tests, gateway_scan, plug_and_play, serial_bridge
from .. import simulation

LOG_PREFIX_INIT = "Eltako Integration Setup"


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate v1.x gateway names kept in Home Assistant config entries.

    Home Assistant calls migration handlers on the integration module, not on
    the config-flow handler. Older releases persisted ``gateway_description``
    with the base id inside the parentheses, for example ``(Id: 1, BaseId:
    FF-AA-80-00)``. Keep this migration permanently: existing installations can
    be upgraded from a v1.x backup at any time. The tolerant parser remains
    necessary for restored or manually edited entries even after migration.
    """
    description = config_entry.data.get(CONF_GATEWAY_DESCRIPTION)
    if not description:
        return True

    gateway_id = config_helpers.get_id_from_gateway_name(description)
    base_id = config_helpers.get_base_id_from_gateway_name(description)

    # A v2 entry already has the canonical description, but it may have passed
    # through the old migration which wrote external IDs for bus entities. Read
    # the configured base ID as well so the minor-version migration can repair
    # those IDs on an upgrade from 2.2.4.
    if base_id is None and hasattr(hass, "config"):
        try:
            gateway_config = await config_helpers.async_find_gateway_config_by_id(
                gateway_id, hass, CONFIG_SCHEMA)
            configured_base_id = (gateway_config or {}).get(CONF_BASE_ID)
            if configured_base_id:
                base_id = AddressExpression.parse(configured_base_id)
        except Exception as err:  # noqa: BLE001 - migration must not block setup
            LOGGER.debug("Cannot resolve the configured base id during migration: %s", err)

    canonical = config_helpers.canonical_gateway_name(description)
    if canonical != description or config_entry.title != canonical:
        data = dict(config_entry.data)
        data[CONF_GATEWAY_DESCRIPTION] = canonical
        # The legacy description was also used as the config-entry unique_id by the
        # old flow. Updating it prevents a later re-add from creating a duplicate
        # gateway after migration.
        hass.config_entries.async_update_entry(
            entry=config_entry, data=data, title=canonical, unique_id=canonical)

    _migrate_legacy_registry_ids(hass, gateway_id, base_id)
    return True


def _migrate_legacy_registry_ids(hass: HomeAssistant, gateway_id: int,
                                 base_id: AddressExpression | None) -> None:
    """Preserve v1.x entity IDs and devices when the v2 identifier scheme changed.

    v1.x generated identifiers such as ``eltako_gw1_00_00_00_01``. v2 uses
    ``eltako_gw_1_<external-address>`` for bus devices and omits the gateway
    prefix for wireless devices. Updating only the config entry would make HA
    create duplicate registry entries, so this one-time migration changes only
    the registry unique identifiers; the existing entity IDs, names, areas and
    automations remain untouched.
    """
    entity_registry = er.async_get(hass)
    old_prefix = f"eltako_gw{gateway_id}_"

    entities_by_unique_id = {entity.unique_id: entity
                             for entity in entity_registry.entities.values()
                             if entity.platform == DOMAIN}
    removed_entity_ids = set()
    for entity in list(entities_by_unique_id.values()):
        if entity.platform != DOMAIN or entity.entity_id in removed_entity_ids:
            continue
        new_unique_id = _v2_unique_id_from_v1(
            entity.unique_id, old_prefix, gateway_id, base_id,
            domain=entity.entity_id.split('.', 1)[0])
        if new_unique_id is None or new_unique_id == entity.unique_id:
            continue
        existing = entities_by_unique_id.get(new_unique_id)
        if existing is not None and existing.entity_id != entity.entity_id:
            # A previous release may have created the corrected runtime entity
            # beside the unavailable migrated entity. Keep the old entity_id so
            # automations and dashboards continue to work, and remove only the
            # duplicate registry entry.
            remove = getattr(entity_registry, "async_remove", None)
            if remove is None:
                LOGGER.warning("Cannot merge duplicate entity unique ID %s -> %s; registry does "
                               "not support removal.", entity.unique_id, new_unique_id)
                continue
            remove(existing.entity_id)
            removed_entity_ids.add(existing.entity_id)
            entities_by_unique_id.pop(new_unique_id, None)
        try:
            old_unique_id = entity.unique_id
            updated_entity = entity_registry.async_update_entity(
                entity.entity_id, new_unique_id=new_unique_id)
            # RegistryEntry is immutable in current Home Assistant versions. Use the
            # object returned by async_update_entity instead of assigning unique_id on
            # the old entry. Older test doubles/HA versions may return None, in which
            # case the old object is still the best bookkeeping placeholder.
            entities_by_unique_id.pop(old_unique_id, None)
            entities_by_unique_id[new_unique_id] = updated_entity or entity
        except ValueError:
            LOGGER.warning("Cannot migrate duplicate entity unique ID %s -> %s; keeping the "
                           "existing registry entry.", entity.unique_id, new_unique_id)

    device_registry = dr.async_get(hass)
    if base_id is None:
        return
    external_prefix = base_id[0][:3]
    for device in list(device_registry.devices.values()):
        old_identifiers = set(device.identifiers)
        new_identifiers = set(old_identifiers)
        changed = False
        for identifier in old_identifiers:
            if identifier[0] != DOMAIN:
                continue
            try:
                address = AddressExpression.parse(identifier[1])
            except (TypeError, ValueError):
                continue
            # An identifier that already starts with the configured base ID is an
            # external v2 address, not a local v1 address. When the base ID starts
            # with 00-00 (e.g. 00-00-B0-00) is_local_address() is true for both, and
            # expanding the external address again would add the base ID twice.
            if address.is_local_address() and address[0][:3] != external_prefix:
                new_identifiers.discard(identifier)
                new_identifiers.add((DOMAIN, b2s(address.add(base_id))))
                changed = True
        if changed:
            try:
                device_registry.async_update_device(device.id, new_identifiers=new_identifiers)
            except (ValueError, dr.DeviceIdentifierCollisionError):
                LOGGER.warning("Cannot migrate device registry identifiers for %s; keeping the "
                               "existing registry entry.", device.id)


_GATEWAY_SENSOR_ADDRESS = AddressExpression.parse('00-00-00-00')
# Only these descriptions are created by sensor.py for the gateway itself. The
# allow-list prevents a configured device whose address happens to equal the
# gateway base ID from being mistaken for a historical gateway sensor.
_GATEWAY_SENSOR_KEYS = frozenset({
    'id', 'base_id', 'address', 'serial_path', 'message_delay',
    'usb_protocol', 'auto_connect_enabled', 'last_message_received',
    'received_messages_per_session',
})


def _v2_unique_id_from_v1(unique_id: str, old_prefix: str, gateway_id: int,
                          base_id: AddressExpression | None,
                          domain: str | None = None) -> str | None:
    """Translate one v1 entity unique ID without changing its entity_id.

    Use the same helper as ``EltakoEntity`` uses at runtime.  In particular, a
    local bus address must stay local in the entity unique ID; the base ID is
    used for telegram correlation and device registry identity, not here.  The
    previous migration added the base ID and therefore created a second entity
    when Home Assistant loaded the gateway after the upgrade.
    """
    previous_v2_prefix = f"{DOMAIN}_gw_{gateway_id}_"
    previous_gateway_sensor_prefix = (
        f"{DOMAIN}_{b2s(base_id[0], '_').lower()}_" if base_id is not None else None)
    if domain == 'sensor' and previous_gateway_sensor_prefix:
        if unique_id.startswith(previous_gateway_sensor_prefix):
            suffix = unique_id[len(previous_gateway_sensor_prefix):]
            if suffix in _GATEWAY_SENSOR_KEYS:
                return config_helpers.get_device_id(
                    gateway_id, _GATEWAY_SENSOR_ADDRESS, suffix)
    if unique_id.startswith(old_prefix):
        remainder = unique_id[len(old_prefix):]
        previous_external_id = False
    elif unique_id.startswith(previous_v2_prefix):
        # 2.2.1-2.2.4 wrote a bus entity's external address into its unique ID.
        # It must be converted back to the local address used by EltakoEntity.
        remainder = unique_id[len(previous_v2_prefix):]
        previous_external_id = True
    else:
        return None
    parts = remainder.split('_')
    if len(parts) < 4 or any(len(part) != 2 for part in parts[:4]):
        return None
    try:
        address = AddressExpression.parse('-'.join(parts[:4]))
    except ValueError:
        return None
    suffix = '_'.join(parts[4:])
    # v1 used ``gateway_1Serial Reconnection`` as the description key.  The
    # current button uses the normalized ``gateway_1_serial_reconnection`` key.
    legacy_reconnect = f"gateway_{gateway_id}serial_reconnection"
    if suffix == legacy_reconnect:
        suffix = f"gateway_{gateway_id}_serial_reconnection"

    if previous_external_id and not address.is_local_address() and base_id is not None:
        # Gateway-level buttons use the gateway base ID itself and must not be
        # converted. Device IDs in the base range are converted by subtraction.
        if address != base_id:
            external = int.from_bytes(address[0], 'big')
            base = int.from_bytes(base_id[0], 'big')
            local = external - base
            if local < 0 or local > 0xFFFFFFFF:
                return None
            address = AddressExpression((local.to_bytes(4, 'big'), None))
            if not address.is_local_address():
                return None

    # v1 and early v2 releases used the gateway base ID for gateway sensors.
    # Current runtime entities use 00-00-00-00; only known gateway keys are
    # rewritten, so device entities remain untouched.
    if (domain == 'sensor' and not previous_external_id and base_id is not None
            and address[0] == base_id[0] and suffix in _GATEWAY_SENSOR_KEYS):
        address = _GATEWAY_SENSOR_ADDRESS

    # get_device_id is the single source of truth for entity unique IDs.  Do
    # not calculate an external address here: for local bus entities the
    # runtime entity uses the local address, while the device registry uses the
    # external address separately.
    return config_helpers.get_device_id(gateway_id, address, suffix or None)

async def async_setup(hass: HomeAssistant, config_type: ConfigType) -> bool:
    """Set up the Eltako component."""
    LOGGER.info(f"[{LOG_PREFIX_INIT}] Initialize Home Assistant Eltako Integration: https://github.com/grimmpp/home-assistant-eltako")

    if DATA_ELTAKO not in hass.data:
        hass.data[DATA_ELTAKO] = {}

    # Whether an `eltako:` section exists in 'configuration.yaml'. It decides who owns the web
    # ui: with a yaml the integration is configured by file and the panel belongs to that file,
    # without one it belongs to the config entries - and goes when the last of them goes.
    # (See async_remove_entry.)
    hass.data[DATA_ELTAKO][DATA_YAML_CONFIGURED] = DOMAIN in (config_type or {})

    # Migrage existing gateway configs / ESP2 was removed in the name
    migrate_old_gateway_descriptions(hass)

    # Gateways which were created in the web ui. Must be loaded before the configuration is
    # read, because they are merged into it.
    await gateway_config.async_load_ui_gateways(hass)
    # Unknown devices are configuration metadata only. Load them before the effective config
    # is assembled so imports/exports survive a restart without creating entities.
    await device_config.async_load_unknown_devices(hass)

    # Read the config
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] Load Config")
    config = await config_helpers.async_get_home_assistant_config(hass, CONFIG_SCHEMA)
    stored_unknown = device_config.get_unknown_devices(hass)
    if stored_unknown:
        config["unknown"] = list(config.get("unknown", []) or []) + stored_unknown
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] Config: {config}")
    hass.data[DATA_ELTAKO] = hass.data.setdefault(DATA_ELTAKO, {})
    hass.data[DATA_ELTAKO][ELTAKO_CONFIG] = config

    # Settings which were changed in the web ui. Must be loaded before the settings are read.
    await general_settings.async_load_overrides(hass)

    general_settings_values = config_helpers.get_general_settings_from_configuration(hass)
    config_helpers.log_deprecated_general_settings(general_settings_values)
    # the radio is a virtual bus with several gateways: a wireless device taught into more
    # than one gateway gets one entity, but its commands are repeated through all of them
    hass.data[DATA_ELTAKO][DATA_ADDITIONAL_SENDERS] = config_helpers.collect_additional_senders(config)
    config_helpers.remove_duplicate_devices(config)

    LOGGER.info("f[{LOG_PREFIX_INIT}] Register websocket extension.")
    await register_websockets(hass, config_type)
    device_config.register_websocket_commands(hass)
    general_settings.register_websocket_commands(hass)
    gateway_scan.register_websocket_commands(hass)
    gateway_config.register_websocket_commands(hass)
    config_import.register_websocket_commands(hass)
    # functional device tests (burst, cover travel times) - they run against the gateways
    # of this runtime, so they work in Home Assistant as well as standalone
    device_tests.register_websocket_commands(hass)
    reception.register_websocket_commands(hass)
    integration_log.register_websocket_commands(hass)
    # bridge a serial port of another machine in as a pty - the way a usb gateway reaches a
    # container on macOS/windows without losing the automatic detection (docs/hardware-bridge)
    serial_bridge.register_websocket_commands(hass)
    simulation.register_websocket_commands(hass)

    # Virtual gateways and devices (no hardware). Loaded after the configuration was read: the
    # gateways marked `simulated` there decide which devices belong to which simulation. Devices
    # which carry an interval start sending on their own right away.
    await simulation.async_setup_simulation(hass)

    # Devices on the RS485 bus, detected passively from the traffic. Restores the memory
    # images of the last scan, so the taught-in senders are known without locking the bus.
    await bus_members.async_setup_registry(hass)

    # Long term activity of all EnOcean addresses (independent of the telegram logging)
    await device_activity.async_setup_activity_tracker(hass)

    # The log of the integration itself, kept in memory so the 'Logs' page can show it
    # without any file access - and the configured log level of the 'eltako' logger.
    integration_log.async_setup_integration_log(hass, general_settings_values)

    # Recording, statistics and live view of all EnOcean telegrams
    await async_setup_telegram_logger(hass, general_settings_values)

    # Plug & play: detects gateways which are plugged in, reads their bus and adds the devices
    # which can be identified without any doubt. Off by default (general setting 'plug_and_play').
    await plug_and_play.async_setup_detection(hass, general_settings_values)

    # Web ui of the integration incl. all its sub pages (overview, telegram log, about, ...)
    await async_register_frontend(hass, general_settings_values)

    LOGGER.info(f"[{LOG_PREFIX_INIT}] Eltako Integration initiallized. ... loading device configuration")

    return True

class EltakoFrontendView(HomeAssistantView):
    """Serves custom_components/eltako/frontend with an explicit no-cache header.

    The folder contains frontend code only (plain javascript modules, no build step), so it can
    be served completely. Requests are contained inside it - a path which escapes the folder
    (../) is rejected instead of read.
    """

    url = PANEL_STATIC_URL + "/{path:.*}"
    name = "eltako:frontend"
    requires_auth = False       # the browser loads the modules without the auth header

    def __init__(self, root: str):
        self._root = os.path.realpath(root)

    async def get(self, request, path: str):
        return self._serve(path)

    async def head(self, request, path: str):
        return self._serve(path)

    def _serve(self, path: str):
        from aiohttp import web

        target = os.path.realpath(os.path.join(self._root, path))
        if target != self._root and not target.startswith(self._root + os.sep):
            return web.Response(status=404)
        if not os.path.isfile(target):
            return web.Response(status=404)

        # ES modules are cached by URL inside the browser. `no-cache` still allows a browser
        # to reuse a module during development; no-store makes the live-mounted dev frontend
        # observe a changed file after a reload as well.
        return web.FileResponse(target, headers={
            'Cache-Control': 'no-store, no-cache, must-revalidate',
            'Pragma': 'no-cache',
        })


async def async_register_frontend(hass: HomeAssistant, general_settings: dict) -> None:
    """Register the web ui of this integration.

    The frontend is part of the integration (folder 'frontend', plain javascript modules,
    no build step and no additional package). It contains all sub pages: overview,
    EnOcean telegram log, device statistics, unknown devices and about.
    """
    if not config_helpers.is_frontend_enabled(general_settings):
        LOGGER.info(f"[{LOG_PREFIX_INIT}] Web ui is switched off by the configuration. "
                    f"(Remove '{CONF_ENABLE_FRONTEND}: False' from '{CONF_GERNERAL_SETTINGS}' "
                    f"to get it back - it is on by default.)")
        return

    try:
        # The folder contains frontend code only, therefore it can be served completely.
        static_path = os.path.join(INTEGRATION_DIR, "frontend")

        # Serve it through our own view instead of async_register_static_paths:
        # cache_headers=False only means "do not add long lived cache headers", the response
        # then carries ETag/Last-Modified only. Browsers cache ES modules heuristically from
        # Last-Modified and do NOT revalidate, so an edited page of the web ui stays invisible
        # until a hard reload. The view sends an explicit no-cache instead.
        hass.http.register_view(EltakoFrontendView(static_path))

        await async_register_panel(hass, general_settings)

        if not is_telegram_logging_enabled(general_settings):
            LOGGER.info(f"[{LOG_PREFIX_INIT}] Telegram recording is disabled. The telegram pages of the "
                        f"web ui stay empty until '{CONF_LOG_ENOCEAN_TELEGRAMS}: True' is configured.")

    except Exception as e:   # noqa: BLE001 - the web ui is optional - the integration must still start
        LOGGER.error(f"[{LOG_PREFIX_INIT}] Cannot register web ui: {e}", exc_info=True)


def async_panel_exists(hass: HomeAssistant) -> bool:
    """True if the web ui is registered as a panel of Home Assistant."""
    return PANEL_URL_PATH in (hass.data.get(DATA_PANELS) or {})


def _frontend_module_url() -> str:
    """Return the panel entry point with a cache key derived from its file contents.

    The frontend is served without a build step. A changed JavaScript module has to get a new URL
    after Home Assistant restarts; otherwise the browser can keep the old ES module in its module
    cache. A content hash is intentional here: deployment tools may preserve file timestamps, so
    an mtime-only cache key can leave an old panel active even though the source was replaced.
    """
    digest = hashlib.sha256()
    frontend = os.path.join(INTEGRATION_DIR, "frontend")
    for root, _directories, files in os.walk(frontend):
        for filename in sorted(files):
            path = os.path.join(root, filename)
            relative = os.path.relpath(path, frontend).replace(os.sep, "/")
            try:
                digest.update(relative.encode("utf-8"))
                with open(path, "rb") as source:
                    while chunk := source.read(1024 * 1024):
                        digest.update(chunk)
            except OSError:
                continue
    return f"{PANEL_STATIC_URL}/{PANEL_JS_FILE}?v={digest.hexdigest()[:16]}"


async def async_register_panel(hass: HomeAssistant, general_settings: dict) -> None:
    """Put the web ui into Home Assistant. Does nothing when it is already there.

    Called while the component starts and again for every config entry which is set up: the
    panel is removed together with the last entry (`async_remove_entry`), and adding one has to
    bring it back without a restart.
    """
    if not config_helpers.is_frontend_enabled(general_settings):
        # without the frontend there is no static route serving the panel module - a panel
        # registered anyway would sit in the sidebar as a dead link ("Unable to load custom
        # panel"). async_setup_entry calls this directly, so the check has to live here.
        return
    if async_panel_exists(hass):
        # The panel can already exist when Home Assistant restores its panel registry. Refresh
        # the module URL anyway so the development cache key reflects changed source files.
        await async_apply_panel_visibility(hass, general_settings)
        return

    await panel_custom.async_register_panel(
        hass=hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_WEBCOMPONENT,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=await hass.async_add_executor_job(_frontend_module_url),
        embed_iframe=False,
        require_admin=True,
    )

    # ... and take it out of the sidebar again if that is how it is configured. Registering it
    # in any case keeps the url reachable, which is what the setting promises.
    await async_apply_panel_visibility(hass, general_settings)

    LOGGER.info(f"[{LOG_PREFIX_INIT}] Registered web ui under '/{PANEL_URL_PATH}' "
                f"({'in' if config_helpers.is_panel_in_sidebar(general_settings) else 'not in'} "
                f"the sidebar).")


def async_remove_panel(hass: HomeAssistant) -> None:
    """Take the web ui out of Home Assistant again."""
    if not async_panel_exists(hass):
        return

    from homeassistant.components.frontend import async_remove_panel as remove

    try:
        remove(hass, PANEL_URL_PATH, warn_if_unknown=False)
    except TypeError:       # Home Assistant older than 'warn_if_unknown'
        remove(hass, PANEL_URL_PATH)

    LOGGER.info(f"[{LOG_PREFIX_INIT}] Removed the web ui from the sidebar - the integration has "
                f"no entry left. It comes back when the integration is added again.")


def _custom_panel_config(module_url: str) -> dict:
    """The panel config `panel_custom.async_register_panel` builds for the web ui.

    It has to be repeated here because showing/hiding the sidebar entry means registering the
    panel again with `show_in_sidebar` - a parameter `panel_custom` does not pass through.
    Keeping the values identical is what makes the re-registration an update of the same panel
    instead of a different one.
    """
    return {
        '_panel_custom': {
            'name': PANEL_WEBCOMPONENT,
            'embed_iframe': False,
            'trust_external': False,
            'module_url': module_url,
        },
    }


async def async_apply_panel_visibility(hass: HomeAssistant, general_settings: dict) -> None:
    """Show or hide the web ui in the sidebar, without a restart.

    The panel itself stays registered either way: hiding it removes the navigation entry, not
    the page. Home Assistant tells the open browsers about the change through its panel update
    event, so the sidebar follows immediately.
    """
    if not config_helpers.is_frontend_enabled(general_settings):
        return          # there is no panel to show or hide
    if not async_panel_exists(hass):
        return          # not registered (yet) - async_register_panel applies the setting

    show_in_sidebar = config_helpers.is_panel_in_sidebar(general_settings)
    module_url = await hass.async_add_executor_job(_frontend_module_url)
    arguments = dict(component_name='custom', frontend_url_path=PANEL_URL_PATH,
                     config=_custom_panel_config(module_url), require_admin=True, update=True)
    try:
        async_register_built_in_panel(hass, sidebar_title=PANEL_TITLE, sidebar_icon=PANEL_ICON,
                                      show_in_sidebar=show_in_sidebar, **arguments)
    except TypeError:
        # Home Assistant older than 'show_in_sidebar': a panel without a title is not drawn in
        # the sidebar either, and the url keeps working just the same.
        async_register_built_in_panel(hass,
                                      sidebar_title=PANEL_TITLE if show_in_sidebar else None,
                                      sidebar_icon=PANEL_ICON if show_in_sidebar else None,
                                      **arguments)


def print_subfolders(folder: str):
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] print subfolders of '{folder}':  \n  {os.listdir(folder)}")

def print_config_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    LOGGER.debug("ConfigEntry")
    LOGGER.debug("- tilte: %s", config_entry.title)
    LOGGER.debug("- domain: %s", config_entry.domain)
    LOGGER.debug("- unique_id: %s", config_entry.unique_id)
    LOGGER.debug("- version: %s", config_entry.version)
    LOGGER.debug("- entry_id: %s", config_entry.entry_id)
    LOGGER.debug("- state: %s", config_entry.state)
    for k in config_entry.data.keys():
        LOGGER.debug("- data %s - %s", k, config_entry.data.get(k, ''))

    if DATA_ELTAKO in hass.data:
        LOGGER.debug("Available Eltako Objects")
        for g in hass.data[DATA_ELTAKO]:
            LOGGER.debug(g)

# relevant for higher than v.1.3.4: removed 'ESP2' from GATEWAY_DEFAULT_NAME which is still in OLD_GATEWAY_DEFAULT_NAME
def migrate_old_gateway_descriptions(hass: HomeAssistant):
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] Provide new and old gateway descriptions/id for smooth version upgrades.")
    migration_dict:dict = {}
    if DATA_ELTAKO in hass.data:
        for key in hass.data[DATA_ELTAKO].keys():
            # LOGGER.debug(f"[{LOG_PREFIX}] Check description: {key}")
            if GATEWAY_DEFAULT_NAME in key:
                old_key = key.replace(GATEWAY_DEFAULT_NAME, OLD_GATEWAY_DEFAULT_NAME)
                LOGGER.info(f"[{LOG_PREFIX_INIT}] Support downwards compatibility => from new gateway description '{key}' to old description '{old_key}'")
                migration_dict[old_key] = hass.data[DATA_ELTAKO][key]
                # del hass.data[DATA_ELTAKO][key]
            if OLD_GATEWAY_DEFAULT_NAME in key:
                new_key = key.replace(OLD_GATEWAY_DEFAULT_NAME, GATEWAY_DEFAULT_NAME)
                LOGGER.info(f"[{LOG_PREFIX_INIT}] Migrate gateway from old description '{key}' to new description '{new_key}'")
                migration_dict[new_key] = hass.data[DATA_ELTAKO][key]
        # prvide either new or old key in parallel
        for key in migration_dict:
            hass.data[DATA_ELTAKO][key] = migration_dict[key]

    LOGGER.debug(f"[{LOG_PREFIX_INIT}] Migration routine completed.")


def get_gateway_from_hass(hass: HomeAssistant, config_entry: ConfigEntry) -> EnOceanGateway:
    """The gateway of a config entry, or None if that entry has none.

    The entry of the integration itself carries no gateway description at all, so asking for its
    gateway is a legitimate question with the answer 'none' - it must not raise.
    """
    description = config_entry.data.get(CONF_GATEWAY_DESCRIPTION)
    if not description:
        return None

    try:
        g_id = "gateway_" + str(config_helpers.get_id_from_gateway_name(description))
    except Exception:   # noqa: BLE001 - a description without an id in it
        return None
    return hass.data.get(DATA_ELTAKO, {}).get(g_id)


def set_gateway_to_hass(hass: HomeAssistant, gateway: EnOceanGateway) -> None:

    g_id = "gateway_"+str(gateway.dev_id)
    hass.data[DATA_ELTAKO][g_id] = gateway

def unload_gateway(hass: HomeAssistant, config_entry: ConfigEntry) -> None:

    gateway:EnOceanGateway = get_gateway_from_hass(hass, config_entry)
    if gateway is not None:

        LOGGER.info(f"[{LOG_PREFIX_INIT}] Unload {gateway.dev_name} and all its supported devices!")
        gateway.unload()

        gw_id = "gateway_"+str(gateway.dev_id)
        if gw_id in hass.data[DATA_ELTAKO]:
            del hass.data[DATA_ELTAKO][gw_id]
        # because of legacy
        if gateway.dev_name in hass.data[DATA_ELTAKO]:
            del hass.data[DATA_ELTAKO][gateway.dev_name]


def get_device_config_for_gateway(hass: HomeAssistant, config_entry: ConfigEntry, gateway: EnOceanGateway) -> ConfigType:
    """Devices of this gateway from 'configuration.yaml' and from the web ui.

    All platforms use this function, so both sources are always treated equally.
    """
    yaml_devices = config_helpers.get_device_config(hass.data[DATA_ELTAKO][ELTAKO_CONFIG], gateway.dev_id)
    return device_config.get_merged_device_config(hass, config_entry, yaml_devices)


def async_rename_legacy_core_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Give the core entry its name on installations which were set up before it had one.

    It used to be titled like the integration itself, which read as if it were a device. A
    title the user picked is never touched - only the two defaults this integration ever gave
    it are replaced.
    """
    if config_entry.title not in OLD_CORE_TITLES:
        return

    try:
        hass.config_entries.async_update_entry(config_entry, title=CORE_TITLE)
        LOGGER.info(f"[{LOG_PREFIX_INIT}] Renamed the entry of the integration itself from "
                    f"'{config_entry.title}' to '{CORE_TITLE}'.")
    except Exception as e:  # noqa: BLE001 - a name is never worth a failing setup
        LOGGER.debug(f"[{LOG_PREFIX_INIT}] Cannot rename the core entry: {e}")


async def async_setup_core_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up the core entry - the integration itself, without any gateway.

    'Add integration' creates this one without asking for anything. It is the base component
    everything else needs: it makes Home Assistant load the integration at all, which is what
    brings the web ui into the sidebar, the websocket api behind it and the automatic
    detection. Gateways are hardware and get an entry each, next to this one; they are
    configured in the web ui, or in `configuration.yaml` for whoever prefers files.

    Right after it was added the detection runs once, so a gateway which is plugged in shows up
    on its own. The flag is set by the config flow and consumed here: repeating this on every
    restart would lock the RS485 bus for minutes every time. Afterwards the detection is
    controlled by the general setting `plug_and_play` and by the button on the overview page.

    The very first start additionally opens the web ui, so nobody has to look for it first.
    (See onboarding.py - it happens once per installation.)
    """
    LOGGER.info(f"[{LOG_PREFIX_INIT}] Integration set up. The web ui is in the sidebar, "
                f"gateways and devices are configured there.")

    async_rename_legacy_core_entry(hass, config_entry)
    await onboarding.async_setup_onboarding(hass, config_entry)

    if hass.data.setdefault(DATA_ELTAKO, {}).pop(DATA_INITIAL_DETECTION, False):
        LOGGER.info(f"[{LOG_PREFIX_INIT}] Looking for gateways which are connected.")
        hass.async_create_task(plug_and_play.async_run(hass))

    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up an Eltako gateway for the given entry."""
    LOGGER.info(f"[{LOG_PREFIX_INIT}] Start gateway setup.")
    print_config_entry(hass, config_entry)

    # Check domain
    if config_entry.domain != DOMAIN:
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Ooops, received configuration entry of wrong domain "
                       f"'{config_entry.domain}' (expected: '{DOMAIN}')!")
        return False

    # The panel goes away with the last entry (async_remove_entry) - an entry brings it back.
    # Home Assistant does not run async_setup() again while the component stays loaded, so
    # this is the only place which can.
    try:
        await async_register_panel(hass, config_helpers.get_general_settings_from_configuration(hass))
    except Exception as e:  # noqa: BLE001 - a gateway must come up even without the web ui
        LOGGER.debug(f"[{LOG_PREFIX_INIT}] Cannot register the web ui here: {e}")

    # The entry of the integration itself: it carries no gateway. Everything it provides - the
    # web ui, the websocket api, the detection - was already set up in async_setup(), so there
    # is nothing to do here. Gateways get their own entries.
    if config_entry.data.get(CONF_CORE_ENTRY):
        return await async_setup_core_entry(hass, config_entry)


    # Read the config
    config = await config_helpers.async_get_home_assistant_config(hass, CONFIG_SCHEMA)

    # Check if gateway ids are unique
    if not config_helpers.config_check_gateway(config):
        raise Exception(f"[{LOG_PREFIX_INIT}] Gateway Ids are not unique.")


    # devices which are declared for more than one gateway would result in entities with
    # duplicated unique ids. (Already reported during async_setup, therefore no logging here.)
    config_helpers.remove_duplicate_devices(config, log=False)

    # set config for global access
    eltako_data = hass.data.setdefault(DATA_ELTAKO, {})
    eltako_data[ELTAKO_CONFIG] = config
    # print whole eltako configuration
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] config: {config}\n")


    general_settings_values = config_helpers.get_general_settings_from_configuration(hass)
    # Initialise the gateway
    # get base_id from user input
    if CONF_GATEWAY_DESCRIPTION not in config_entry.data.keys():
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Ooops, device information for gateway is not available. Try to delete and recreate the gateway.")
        return False
    gateway_description = config_entry.data[CONF_GATEWAY_DESCRIPTION]    # from user input

    if not ('(' in gateway_description and ')' in gateway_description):
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Ooops, no base id of gateway available. Try to delete and recreate the gateway.")
        return False

    gateway_id = config_helpers.get_id_from_gateway_name(gateway_description)

    # get home assistant configuration section matching base_id
    gateway_conf = await config_helpers.async_find_gateway_config_by_id(gateway_id, hass, CONFIG_SCHEMA)
    if not gateway_conf:
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Ooops, no gateway configuration found in '/homeassistant/configuration.yaml'.")
        return False

    # get serial path info
    if CONF_SERIAL_PATH not in config_entry.data.keys():
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Ooops, no information about serial path available for gateway.")
        return False
    gateway_serial_path = config_entry.data[CONF_SERIAL_PATH]

    # only transceiver can send teach-in telegrams
    gateway_device_type = GatewayDeviceType.find(gateway_conf[CONF_DEVICE_TYPE])    # from configuration
    if gateway_device_type is None:
        LOGGER.error(f"[{LOG_PREFIX_INIT}] USB device {gateway_conf[CONF_DEVICE_TYPE]} is not supported!!!")
        return False
    # a gateway whose hardware is simulated needs neither an address nor a real port
    is_simulated = simulation.is_simulated_config(gateway_conf)

    if GatewayDeviceType.is_lan_gateway(gateway_device_type) and not is_simulated:
        if gateway_conf.get(CONF_GATEWAY_ADDRESS, None) is None:
            raise Exception(f"[{LOG_PREFIX_INIT}] Missing field '{CONF_GATEWAY_ADDRESS}' for LAN Gateway (id: {gateway_id})")

    general_settings_values[CONF_ENABLE_TEACH_IN_BUTTONS] = True # GatewayDeviceType.is_transceiver(gateway_device_type) # should only be disabled for decentral gateways

    # The kernel renumbers /dev/ttyUSB* when sticks are re-plugged. If the configured port is
    # gone, follow the stick by its usb serial number so that reception does not silently die.
    manual_paths = hass.data.setdefault(DATA_ELTAKO, {}).setdefault(DATA_MANUAL_GATEWAY_PATHS, {})
    manual_path = manual_paths.pop(int(gateway_id), None)
    if (not GatewayDeviceType.is_lan_gateway(gateway_device_type) and not is_simulated
            and manual_path != gateway_serial_path):
        gateway_serial_path = await gateway_scan.async_resolve_serial_path(
            hass, gateway_id, gateway_device_type, gateway_serial_path)
    elif manual_path == gateway_serial_path:
        LOGGER.info("[%s] Gateway %s uses the manually selected serial port %s without USB "
                    "identity probing.", LOG_PREFIX_INIT, gateway_id, gateway_serial_path)

    LOGGER.info(f"[{LOG_PREFIX_INIT}] Initializes Gateway Device '{gateway_description}'")
    gateway_name = gateway_conf.get(CONF_NAME, None)  # from configuration
    baud_rate= BAUD_RATE_DEVICE_TYPE_MAPPING[gateway_device_type]
    port = gateway_conf.get(CONF_GATEWAY_PORT, VIRT_GW_PORT if gateway_device_type == GatewayDeviceType.VirtualNetworkAdapter else 5100)
    auto_reconnect = gateway_conf.get(CONF_GATEWAY_AUTO_RECONNECT, True)
    gateway_base_id = AddressExpression.parse(gateway_conf[CONF_BASE_ID])
    message_delay = gateway_conf.get(CONF_GATEWAY_MESSAGE_DELAY)
    if message_delay is None:
        message_delay = DEFAULT_GATEWAY_MESSAGE_DELAY
    reconnect_timeout = gateway_conf.get(CONF_GATEWAY_RECONNECT_TIMEOUT, 10.0)
    bus_gateway_id = gateway_conf.get(CONF_GATEWAY_BUS_ID)
    sender_address_offset = gateway_conf.get(CONF_SENDER_ADDRESS_OFFSET,
                                             DEFAULT_SENDER_ADDRESS_OFFSET)
    if bus_gateway_id is not None:
        # YAML and older UI stores may not have received the propagated value yet. Resolve the
        # selected bus source at runtime so all transports on a bus use the same local sender range.
        for configured_gateway in (hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {})
                                   .get('gateway', []) or []):
            try:
                if int(configured_gateway.get(CONF_ID, -1)) == int(bus_gateway_id):
                    sender_address_offset = configured_gateway.get(
                        CONF_SENDER_ADDRESS_OFFSET, DEFAULT_SENDER_ADDRESS_OFFSET)
                    break
            except (TypeError, ValueError):
                continue
    LOGGER.debug(f"[{LOG_PREFIX_INIT}] id: {gateway_id}, device type: {gateway_device_type}, serial path: {gateway_serial_path}, baud rate: {baud_rate}, base id: {gateway_base_id}")

    if is_simulated:
        # no port and no socket is opened: the devices behind this gateway are simulated in
        # this process (see simulation/). Everything else about the gateway stays as it is.
        gateway = simulation.create_gateway(general_settings_values, hass, gateway_id,
                                            gateway_device_type, gateway_base_id, gateway_name,
                                            port, config_entry)
    elif gateway_device_type == GatewayDeviceType.VirtualNetworkAdapter:
        gateway = VirtualNetworkGateway(general_settings_values, hass, gateway_id, port, config_entry)
    else:
        gateway = EnOceanGateway(
            general_settings_values, hass, gateway_id, gateway_device_type,
            gateway_serial_path, baud_rate, port, gateway_base_id, gateway_name,
            auto_reconnect, message_delay, config_entry,
            reconnect_timeout=reconnect_timeout,
            bus_gateway_id=bus_gateway_id,
            sender_address_offset=AddressExpression.parse(sender_address_offset),
        )

    # Virtual and simulated gateways use different constructors, but they still expose the
    # same sender-offset contract to the sender-selection code.
    if not hasattr(gateway, '_attr_sender_address_offset'):
        gateway._attr_sender_address_offset = AddressExpression.parse(sender_address_offset)


    # gateways query their base id from the hardware after the connection is up - persist
    # the answer for gateways created in the web ui, so nobody has to know the base id upfront
    async def _persist_reported_base_id(base_id):
        try:
            await gateway_config.async_update_gateway_base_id(hass, gateway.dev_id, b2s(base_id[0]))
        except Exception as e:  # noqa: BLE001 - persisting is a convenience, never break reception
            LOGGER.warning(f"[{LOG_PREFIX_INIT}] Cannot store the reported base id: {e}")
        try:
            # the base id also identifies the hardware behind the port, so it is what lets the
            # gateway find its stick again after the usb ports came up in another order
            await gateway_scan.async_remember_base_id(hass, gateway.dev_id, b2s(base_id[0]),
                                                      gateway.serial_path)
        except Exception as e:  # noqa: BLE001
            LOGGER.warning(f"[{LOG_PREFIX_INIT}] Cannot remember the identity of the stick: {e}")
    gateway.add_base_id_change_handler(_persist_reported_base_id)

    await gateway.async_setup()
    set_gateway_to_hass(hass, gateway)

    hass.data[DATA_ELTAKO][DATA_ENTITIES] = {}
    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)

    # Devices created in the web ui are stored in the options of this entry. Reloading on
    # change makes them appear (or disappear) without restarting Home Assistant.
    config_entry.async_on_unload(config_entry.add_update_listener(async_reload_entry))

    # A bus gateway (FAM14, FGW14-USB) keeps what is on its bus to itself until the device
    # memories were read. If that never happened for this gateway, it happens now - once, in
    # the background, so the setup is not blocked by a scan which takes minutes. Everything
    # which makes this safe to do unasked (already read, not connected, detection running,
    # remembered across restarts) is decided in async_auto_scan_bus.
    hass.async_create_task(plug_and_play.async_auto_scan_bus(hass, gateway))

    return True


async def async_reload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Reload the gateway when its options (e.g. devices created in the web ui) changed.

    Not while its bus is being read. A reload unloads the gateway and closes its serial port,
    and the running scan would talk into a port which is not there anymore. That matters since
    the detection adds every device it identifies **right away** instead of at the end of the
    scan (see plug_and_play.async_run): the configuration is written while the bus is still
    being read, so the web ui lists the devices as they are found - the entities follow with
    one single reload as soon as the bus is free (async_flush_pending_reloads).
    """
    gateway = get_gateway_from_hass(hass, config_entry)
    if gateway is not None and getattr(gateway, 'is_bus_busy', False):
        hass.data.setdefault(DATA_ELTAKO, {}).setdefault(DATA_PENDING_RELOADS, set()) \
            .add(config_entry.entry_id)
        LOGGER.info(f"[{LOG_PREFIX_INIT}] Options of {config_entry.title} changed while its bus "
                    f"is busy with '{gateway.bus_busy_reason}' - the reload waits until that is "
                    f"done. The new devices are stored already.")
        return

    LOGGER.debug(f"[{LOG_PREFIX_INIT}] Options of {config_entry.title} changed. Reload gateway.")
    await hass.config_entries.async_reload(config_entry.entry_id)


async def async_flush_pending_reloads(hass: HomeAssistant) -> list[str]:
    """Carry out the reloads which were postponed while a bus was being read.

    Called when a bus operation is over (see observation/bus_members and tools/plug_and_play).
    A gateway whose bus is busy again in the meantime keeps its entry in the list, so no reload
    is lost and none happens at the wrong moment. Returns the entry ids which were reloaded.

    Never raises: this runs at the end of a bus operation, and a gateway which cannot be
    reloaded (removed, broken configuration) must not turn a finished scan into a failed one.
    """
    pending = (hass.data.get(DATA_ELTAKO) or {}).get(DATA_PENDING_RELOADS)
    if not pending:
        return []

    reloaded = []
    for entry_id in list(pending):
        config_entry = hass.config_entries.async_get_entry(entry_id)
        if config_entry is None:                      # gateway removed meanwhile
            pending.discard(entry_id)
            continue
        gateway = get_gateway_from_hass(hass, config_entry)
        if gateway is not None and getattr(gateway, 'is_bus_busy', False):
            continue                                  # still busy - try again next time
        pending.discard(entry_id)
        LOGGER.info(f"[{LOG_PREFIX_INIT}] The bus of {config_entry.title} is free again - "
                    f"reloading it now so its new devices become entities.")
        try:
            await hass.config_entries.async_reload(entry_id)
            reloaded.append(entry_id)
        except Exception as e:  # noqa: BLE001
            LOGGER.error(f"[{LOG_PREFIX_INIT}] Cannot reload {config_entry.title} after the bus "
                         f"operation: {e}", exc_info=True)
    return reloaded


async def async_remove_config_entry_device(hass: HomeAssistant, config_entry: ConfigEntry,
                                           device_entry: dr.DeviceEntry) -> bool:
    """Allow deleting a device in the Home Assistant ui.

    Devices which were created in the web ui are removed from the configuration as well.
    Devices of 'configuration.yaml' cannot be deleted here - they would come back with the
    next reload, so the user is pointed to the yaml instead. Left over devices (their
    configuration is already gone) can always be removed.
    """
    addresses = {identifier for domain, identifier in device_entry.identifiers if domain == DOMAIN}

    # the entry of the integration itself owns no device - nothing here can belong to it
    if config_entry.data.get(CONF_CORE_ENTRY):
        return True

    yaml_devices = config_helpers.get_device_config(
        hass.data[DATA_ELTAKO][ELTAKO_CONFIG], config_helpers.get_id_from_gateway_name(
            config_entry.data[CONF_GATEWAY_DESCRIPTION]))
    for platform, devices in (yaml_devices or {}).items():
        for device in devices or []:
            if str(device.get(CONF_ID, '')).upper() in {a.upper() for a in addresses}:
                LOGGER.warning(f"[{LOG_PREFIX_INIT}] Device {addresses} is declared in configuration.yaml "
                               f"as {platform} and cannot be deleted here. Please remove it from the yaml.")
                return False

    ui_devices = device_config.get_ui_devices(config_entry)
    for platform, devices in ui_devices.items():
        for device in list(devices):
            if str(device.get(CONF_ID, '')).upper() in {a.upper() for a in addresses}:
                await device_config.async_remove_ui_device(hass, config_entry, platform, device[CONF_ID])
                LOGGER.info(f"[{LOG_PREFIX_INIT}] Removed device {addresses} from the web ui configuration.")
                return True

    LOGGER.info(f"[{LOG_PREFIX_INIT}] Removed left over device {addresses}.")
    return True


async def async_remove_gateway_of_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Remove the web ui gateway which belonged to a deleted config entry.

    A gateway of the web ui lives in two places: the gateway store (its configuration) and a
    config entry (what makes Home Assistant set it up). `ws_gateway_remove` deletes both, but
    deleting the entry on the Home Assistant integration page only removes the second half -
    and the first one is then stuck: the web ui lists the *running* gateways, so a gateway
    without an entry is in no list, cannot be deleted and still occupies its id and its serial
    port. Removing it here keeps both halves together, whichever way the user deletes.

    Gateways of `configuration.yaml` are not touched - they are not in this store, and the
    yaml is the only place they can be removed.
    """
    description = config_entry.data.get(CONF_GATEWAY_DESCRIPTION)
    if not description:
        return          # the entry of the integration itself carries no gateway

    try:
        gateway_id = config_helpers.get_id_from_gateway_name(description)
        if await gateway_config.async_remove_gateway(hass, gateway_id):
            LOGGER.info(f"[{LOG_PREFIX_INIT}] Removed gateway {gateway_id} from the web ui "
                        f"configuration - its Home Assistant entry was deleted.")
    except Exception as e:  # noqa: BLE001 - a removed entry must never fail to be removed
        LOGGER.warning(f"[{LOG_PREFIX_INIT}] Cannot remove the gateway of '{description}' "
                       f"from the web ui configuration: {e}")


async def async_remove_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """The integration lost an entry - clean up what belonged to it.

    Two things: the gateway of that entry (see async_remove_gateway_of_entry) and, if it was
    the last entry, the web ui itself.

    An integration without a single entry is not configured anymore: Home Assistant shows no
    entry on its page, and a panel which stays in the sidebar until the next restart is a dead
    link into nothing. Adding the integration again brings it back right away
    (`async_setup_entry`), so this is not a one way door.

    A configuration in `configuration.yaml` keeps the web ui: there `eltako:` is what loads the
    integration and what the panel belongs to, entries or not.
    """
    await async_remove_gateway_of_entry(hass, config_entry)

    if (hass.data.get(DATA_ELTAKO) or {}).get(DATA_YAML_CONFIGURED):
        return

    remaining = [entry for entry in hass.config_entries.async_entries(DOMAIN)
                 if entry.entry_id != config_entry.entry_id]
    if remaining:
        return

    async_remove_panel(hass)


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload Eltako config entry."""

    # the entry of the integration itself has no gateway and no platforms
    if config_entry.data.get(CONF_CORE_ENTRY):
        return True

    # The platforms need to be unloaded as well, otherwise a reload would add all entities
    # a second time.
    unload_ok = await hass.config_entries.async_unload_platforms(config_entry, PLATFORMS)

    unload_gateway(hass, config_entry)

    return unload_ok
