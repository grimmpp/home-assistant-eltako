"""Gateways which are created in the user interface instead of `configuration.yaml`.

Until now a gateway had to be declared in `configuration.yaml` *and* be created as a config
entry in Home Assistant - the config flow only offered gateways which were already in the yaml.
This module removes that requirement: a gateway can be created completely in the user
interface, either in the panel of the integration or in the normal Home Assistant dialog
"Add integration".

Gateways created here are stored in the Home Assistant storage and are merged into the
configuration by `config_helpers.async_get_home_assistant_config()`, so every consumer
(config flow, gateway setup, device lookup, web ui) sees one single, complete picture.
A gateway declared in the yaml always wins - same rule as for devices.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.const import CONF_DEVICES, CONF_ID, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store
from eltakobus.util import b2s

from ..const import (CONF_BASE_ID, CONF_DEVICE_TYPE, CONF_GATEWAY, CONF_GATEWAY_ADDRESS,
                     CONF_GATEWAY_AUTO_RECONNECT, CONF_GATEWAY_DESCRIPTION, CONF_GATEWAY_MESSAGE_DELAY,
                     CONF_GATEWAY_BUS_ID, CONF_GATEWAY_PORT, CONF_GATEWAY_RECONNECT_TIMEOUT, CONF_SERIAL_PATH, CONF_SIMULATED,
                     CONF_SENDER_ADDRESS_OFFSET, DEFAULT_SENDER_ADDRESS_OFFSET,
                     DATA_ELTAKO, DATA_GATEWAY_STORE, DATA_MANUAL_GATEWAY_PATHS,
                     DATA_UI_GATEWAYS, DOMAIN, ELTAKO_CONFIG, GatewayDeviceType, LOGGER, SOURCE_UI_GATEWAY,
                     WS_GATEWAY_ADD, WS_GATEWAY_BUS_BASE_ID, WS_GATEWAY_FORM, WS_GATEWAY_READ_BASE_ID, WS_GATEWAY_REMOVE,
                     WS_GATEWAY_REPAIR, WS_GATEWAY_UPDATE)
from . import config_helpers

LOG_PREFIX_GATEWAY_CONFIG = "Gateway Config"

STORAGE_KEY = f"{DOMAIN}_gateways"
STORAGE_VERSION = 1

# fields which are relevant for the different gateway families
FIELDS_SERIAL = [CONF_SERIAL_PATH]
FIELDS_LAN = [CONF_GATEWAY_ADDRESS, CONF_GATEWAY_PORT]


def _store(hass: HomeAssistant) -> Store:
    domain_data = hass.data.setdefault(DATA_ELTAKO, {})
    store = domain_data.get(DATA_GATEWAY_STORE)
    if store is None:
        store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        domain_data[DATA_GATEWAY_STORE] = store
    return store


def get_ui_gateways(hass: HomeAssistant) -> list[dict]:
    """Gateways which were created in the user interface."""
    data = getattr(hass, 'data', None)
    if not isinstance(data, dict):
        return []
    return list(data.get(DATA_ELTAKO, {}).get(DATA_UI_GATEWAYS, []) or [])


def get_bus_base_id(hass: HomeAssistant, bus_gateway_id: int | None) -> tuple[str | None, int | None]:
    """Return the canonical Base-ID and source gateway for a selected bus.

    A wired transport such as an FGW14-USB never owns a separate radio address space. Its
    Base-ID must therefore always follow the selected FAM14 (or other bus gateway). The
    running gateway value is preferred when available; the stored configuration is the
    fallback used while a gateway is offline.
    """
    if bus_gateway_id is None:
        return None, None
    source_id = int(bus_gateway_id)
    runtime = next((value for value in (hass.data.get(DATA_ELTAKO, {}) or {}).values()
                    if getattr(value, 'dev_id', None) == source_id), None)
    if runtime is not None:
        try:
            address = runtime.base_id
            if address and address[0] and int.from_bytes(address[0], 'big') != 0:
                return b2s(address[0]).upper(), source_id
        except (AttributeError, TypeError, ValueError):
            pass

    configured = get_ui_gateways(hass)
    config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
    configured += [gateway for gateway in config.get(CONF_GATEWAY, []) or []
                   if int(gateway.get(CONF_ID, -1)) == source_id]
    source = next((gateway for gateway in configured
                   if int(gateway.get(CONF_ID, -1)) == source_id), None)
    return (str(source.get(CONF_BASE_ID)).upper(), source_id) if source and source.get(CONF_BASE_ID) else (None, source_id)


def get_bus_sender_address_offset(hass: HomeAssistant,
                                  bus_gateway_id: int | None) -> tuple[str | None, int | None]:
    """Return the local sender offset and source gateway for a selected bus.

    The offset is intentionally independent from the official FAM14 Base-ID. It is the local
    sender range used by Home Assistant when it addresses a wired actuator.
    """
    if bus_gateway_id is None:
        return None, None
    source_id = int(bus_gateway_id)
    runtime = next((value for value in (hass.data.get(DATA_ELTAKO, {}) or {}).values()
                    if getattr(value, 'dev_id', None) == source_id), None)
    if runtime is not None:
        try:
            address = runtime.sender_address_offset
            if address and address[0]:
                return b2s(address[0]).upper(), source_id
        except (AttributeError, TypeError, ValueError):
            pass

    configured = get_ui_gateways(hass)
    config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
    configured += [gateway for gateway in config.get(CONF_GATEWAY, []) or []
                   if int(gateway.get(CONF_ID, -1)) == source_id]
    source = next((gateway for gateway in configured
                   if int(gateway.get(CONF_ID, -1)) == source_id), None)
    return ((str(source.get(CONF_SENDER_ADDRESS_OFFSET, DEFAULT_SENDER_ADDRESS_OFFSET)).upper(), source_id)
            if source else (DEFAULT_SENDER_ADDRESS_OFFSET, source_id))


async def async_load_ui_gateways(hass: HomeAssistant) -> list[dict]:
    """Load the gateways of the user interface. Must run before the configuration is read."""
    stored = await _store(hass).async_load()
    gateways = []
    if stored and isinstance(stored.get('gateways'), list):
        for gateway in stored['gateways']:
            try:
                gateways.append(validate_gateway(gateway))
            except vol.Invalid as e:
                LOGGER.warning(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Ignoring stored gateway {gateway}: {e}")

    hass.data.setdefault(DATA_ELTAKO, {})[DATA_UI_GATEWAYS] = gateways
    if gateways:
        LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] {len(gateways)} gateway(s) from the user interface: "
                    f"{', '.join(str(gateway[CONF_ID]) for gateway in gateways)}")
    return gateways


async def _async_save(hass: HomeAssistant, gateways: list[dict]) -> None:
    hass.data.setdefault(DATA_ELTAKO, {})[DATA_UI_GATEWAYS] = gateways
    await _store(hass).async_save({'gateways': gateways})
    await async_refresh_config(hass)


async def async_refresh_config(hass: HomeAssistant) -> dict:
    """Re-read the configuration so that the cached one matches the ui gateways again.

    The configuration in hass.data already contains the merged ui gateways, so it cannot be
    patched incrementally - reading it again is the only way to stay consistent.
    """
    from .schema import CONFIG_SCHEMA

    try:
        config = await config_helpers.async_get_home_assistant_config(hass, CONFIG_SCHEMA)
    except Exception as e:  # noqa: BLE001
        LOGGER.warning(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Cannot re-read the configuration: {e}")
        return hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {})

    config_helpers.remove_duplicate_devices(config, log=False)
    hass.data.setdefault(DATA_ELTAKO, {})[ELTAKO_CONFIG] = config
    return config


def validate_gateway(gateway: dict) -> dict:
    """Validate a gateway with the same schema as the yaml. Raises vol.Invalid."""
    from .schema import GatewaySchema

    cleaned = {key: value for key, value in (gateway or {}).items()
               if value is not None and value != ""}
    cleaned.pop(CONF_DEVICES, None)     # devices are managed separately (device_config.py)

    validated = dict(GatewaySchema.get_schema()(cleaned))

    device_type = GatewayDeviceType.find(str(validated[CONF_DEVICE_TYPE]))
    if device_type is None:
        raise vol.Invalid(f"'{validated[CONF_DEVICE_TYPE]}' is not a supported gateway type.")
    if (validated.get(CONF_GATEWAY_BUS_ID) is not None
            and not (GatewayDeviceType.is_bus_gateway(device_type)
                     or GatewayDeviceType.is_lan_gateway(device_type))):
        raise vol.Invalid("Only RS485 or LAN gateways can inherit a bus gateway's base id; "
                          "wireless USB gateways must keep their own base id.")

    # A simulated gateway has no hardware to point at (see simulation/). It still needs a
    # stable connection string - it identifies the gateway in its config entry and in the
    # device registry - so it gets the synthetic one of the simulation.
    if validated.get(CONF_SIMULATED):
        path = config_helpers.simulator_serial_path(validated[CONF_ID])
        validated[CONF_SERIAL_PATH] = path
        if GatewayDeviceType.is_lan_gateway(device_type):
            validated[CONF_GATEWAY_ADDRESS] = path
        return validated

    if GatewayDeviceType.is_lan_gateway(device_type) and device_type != GatewayDeviceType.VirtualNetworkAdapter:
        if not validated.get(CONF_GATEWAY_ADDRESS):
            raise vol.Invalid(f"A LAN gateway needs the field '{CONF_GATEWAY_ADDRESS}' (host name or ip address).")
    elif not validated.get(CONF_SERIAL_PATH):
        raise vol.Invalid(f"A serial gateway needs the field '{CONF_SERIAL_PATH}' (e.g. /dev/ttyUSB0).")

    return validated


def get_serial_path(gateway: dict) -> str:
    """The 'serial path' a config entry is created with. LAN gateways use their address."""
    if gateway.get(CONF_SERIAL_PATH):
        return str(gateway[CONF_SERIAL_PATH])
    return str(gateway.get(CONF_GATEWAY_ADDRESS) or "")


def get_description(gateway: dict) -> str:
    """The description a config entry is identified by, e.g. 'FAM14 - fam14 (Id: 1)'."""
    return config_helpers.get_gateway_name(gateway.get(CONF_NAME), str(gateway[CONF_DEVICE_TYPE]),
                                           gateway[CONF_ID])


def get_next_free_id(hass: HomeAssistant, config: dict = None) -> int:
    """Smallest gateway id which is not used yet."""
    used = set()
    for gateway in (config or {}).get(CONF_GATEWAY, []) or []:
        try:
            used.add(int(gateway[CONF_ID]))
        except (KeyError, TypeError, ValueError):
            continue
    for gateway in get_ui_gateways(hass):
        used.add(int(gateway[CONF_ID]))

    candidate = 0
    while candidate in used:
        candidate += 1
    return candidate


def merge_gateways(yaml_gateways: list[dict], ui_gateways: list[dict]) -> list[dict]:
    """Merge both sources. A gateway of the yaml wins over one with the same id."""
    merged = list(yaml_gateways or [])
    declared = {str(gateway.get(CONF_ID)) for gateway in merged}

    for gateway in ui_gateways or []:
        if str(gateway.get(CONF_ID)) in declared:
            LOGGER.warning(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Gateway id {gateway.get(CONF_ID)} exists in "
                           f"configuration.yaml and in the user interface. The yaml declaration is used.")
            continue
        merged.append(gateway)
        declared.add(str(gateway.get(CONF_ID)))

    return merged


async def async_add_gateway(hass: HomeAssistant, gateway: dict) -> dict:
    """Validate and store a new gateway. Returns the validated gateway."""
    validated = validate_gateway(gateway)

    config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
    for existing in (config.get(CONF_GATEWAY, []) or []):
        if str(existing.get(CONF_ID)) == str(validated[CONF_ID]):
            raise vol.Invalid(f"Gateway id {validated[CONF_ID]} is already used. "
                              f"Please choose a different id.")

    gateways = get_ui_gateways(hass)
    gateways.append(validated)
    await _async_save(hass, gateways)

    LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Added gateway '{get_description(validated)}' "
                f"({get_serial_path(validated)}) via user interface.")
    return validated


async def async_update_gateway_base_id(hass: HomeAssistant, gateway_id: int, base_id: str) -> bool:
    """Persist the base id a gateway reported about itself.

    Gateways query their base id from the hardware right after the connection is
    established (gateway.query_for_base_id_and_version). For gateways created in the user
    interface that value is written back into the store, so nobody has to know the base id
    upfront when adding a gateway.
    """
    if not base_id or base_id.upper() in ('00-00-00-00', 'FF-FF-FF-FF'):
        return False        # nothing was reported (yet)

    gateways = get_ui_gateways(hass)
    changed = False
    for gateway in gateways:
        if int(gateway.get(CONF_ID, -1)) != int(gateway_id):
            continue
        normalized = base_id.upper()
        if str(gateway.get(CONF_BASE_ID) or '').upper() != normalized:
            gateway[CONF_BASE_ID] = normalized
            changed = True
        break
    else:
        return False

    # The base id belongs to the physical bus. Keep UI gateway records in sync so the
    # inherited value is visible even before the next gateway reload.
    for gateway in gateways:
        try:
            belongs_to = int(gateway.get(CONF_GATEWAY_BUS_ID))
        except (TypeError, ValueError):
            continue
        if belongs_to == int(gateway_id) and str(gateway.get(CONF_BASE_ID) or '').upper() != normalized:
            gateway[CONF_BASE_ID] = normalized
            changed = True

    if changed:
        await _async_save(hass, gateways)
        LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Gateway {gateway_id} reported base id {base_id} - "
                    "stored for the gateway and its bus transports.")
        await async_reload_bus_transports(hass, gateway_id)
    return changed


async def async_reload_bus_transports(hass: HomeAssistant, gateway_id: int) -> list[str]:
    """Reload gateways which inherit the base id of ``gateway_id``.

    Their runtime gateway already resolves the inherited value dynamically, but reloading is
    needed so entities created before a FAM14 scan rebuild their Home Assistant device
    identifiers with the newly known base id.
    """
    config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
    reload_entry = getattr(getattr(hass, 'config_entries', None), 'async_reload', None)
    if reload_entry is None:
        return []

    reloaded = []
    for gateway in config.get(CONF_GATEWAY, []) or []:
        try:
            if int(gateway.get(CONF_GATEWAY_BUS_ID)) != int(gateway_id):
                continue
        except (TypeError, ValueError):
            continue
        entry = find_config_entry(hass, int(gateway.get(CONF_ID, -1)))
        if entry is None:
            continue
        await reload_entry(entry.entry_id)
        reloaded.append(entry.entry_id)
    return reloaded


### fields a gateway of the user interface can be edited with. The id is missing on purpose:
### it is part of the description a config entry is identified by and of every entity id of
### the gateway, so changing it would orphan all devices and entities of that gateway.
EDITABLE_FIELDS = [CONF_NAME, CONF_DEVICE_TYPE, CONF_BASE_ID, CONF_SERIAL_PATH,
                   CONF_GATEWAY_ADDRESS, CONF_GATEWAY_PORT, CONF_GATEWAY_AUTO_RECONNECT,
                   CONF_GATEWAY_MESSAGE_DELAY, CONF_GATEWAY_RECONNECT_TIMEOUT, CONF_GATEWAY_BUS_ID,
                   CONF_SENDER_ADDRESS_OFFSET]


async def async_update_gateway(hass: HomeAssistant, gateway_id: int, changes: dict) -> dict:
    """Change the attributes of a gateway which was created in the user interface.

    Only the fields of EDITABLE_FIELDS are taken over, everything else keeps its stored
    value. A gateway declared in `configuration.yaml` is not editable here - it wins over the
    ui anyway, so an override would silently do nothing.

    Returns the validated gateway. The caller (`ws_gateway_update`) keeps the config entry in
    sync and reloads it, so the change is live without a restart.
    """
    gateways = get_ui_gateways(hass)
    index = next((i for i, gateway in enumerate(gateways)
                  if int(gateway.get(CONF_ID, -1)) == int(gateway_id)), None)
    if index is None:
        config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
        if any(str(gateway.get(CONF_ID)) == str(gateway_id) for gateway in (config.get(CONF_GATEWAY) or [])):
            raise vol.Invalid(f"Gateway {gateway_id} is declared in your configuration.yaml. "
                              f"Please edit it there.")
        raise vol.Invalid(f"No gateway with id {gateway_id} was created in the user interface.")

    updated = dict(gateways[index])
    for field in EDITABLE_FIELDS:
        if field in changes:
            updated[field] = changes[field]

    # a serial gateway has no address and a LAN gateway no serial port - the fields of the
    # other family are dropped so that a type change cannot leave a stale connection behind
    device_type = GatewayDeviceType.find(str(updated.get(CONF_DEVICE_TYPE, '')))
    if device_type is not None and GatewayDeviceType.is_lan_gateway(device_type):
        updated.pop(CONF_SERIAL_PATH, None)
    else:
        updated.pop(CONF_GATEWAY_ADDRESS, None)

    # A transport on a bus inherits the Base-ID of the selected bus gateway. Do this on the
    # backend as well as in the editor preview, so a stale or hand-crafted UI value cannot be
    # persisted after changing the bus assignment.
    if updated.get(CONF_GATEWAY_BUS_ID) is not None:
        bus_base_id, _source_id = get_bus_base_id(hass, int(updated[CONF_GATEWAY_BUS_ID]))
        if bus_base_id:
            updated[CONF_BASE_ID] = bus_base_id
        sender_offset, _source_id = get_bus_sender_address_offset(
            hass, int(updated[CONF_GATEWAY_BUS_ID])
        )
        if sender_offset:
            updated[CONF_SENDER_ADDRESS_OFFSET] = sender_offset

    updated[CONF_ID] = int(gateway_id)
    validated = validate_gateway(updated)

    gateways[index] = validated
    # A FAM14 is the source of truth for the bus base id. Propagate a manual change to
    # every configured transport which points at this gateway, including LAN gateways.
    for dependent_index, dependent in enumerate(gateways):
        if dependent_index == index:
            continue
        try:
            belongs_to = int(dependent.get(CONF_GATEWAY_BUS_ID))
        except (TypeError, ValueError):
            continue
        if belongs_to == int(gateway_id):
            dependent = dict(dependent)
            dependent[CONF_BASE_ID] = validated[CONF_BASE_ID]
            dependent[CONF_SENDER_ADDRESS_OFFSET] = validated[CONF_SENDER_ADDRESS_OFFSET]
            gateways[dependent_index] = validate_gateway(dependent)
    await _async_save(hass, gateways)

    LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Updated gateway '{get_description(validated)}' "
                f"({get_serial_path(validated)}) via user interface.")
    return validated


def find_config_entry(hass: HomeAssistant, gateway_id: int):
    """Config entry of a gateway, identified by the id inside its description."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        try:
            if config_helpers.get_id_from_gateway_name(entry.data[CONF_GATEWAY_DESCRIPTION]) == int(gateway_id):
                return entry
        except Exception:   # noqa: BLE001 - an entry without a usable description
            continue
    return None


def get_gateways_without_entry(hass: HomeAssistant) -> list[dict]:
    """Gateways of the web ui which have no config entry - configured, but never set up.

    The two stores can drift apart: deleting a gateway on the Home Assistant integration page
    removes its entry, while the gateway itself stays here (removing it is a separate step,
    see `async_remove_gateway`). What is left is invisible everywhere - the web ui lists the
    *running* gateway objects, and without an entry none is created (`async_setup_entry` is
    what builds them). So the gateway occupies its id and its serial port without doing
    anything, and there is no way to get rid of it short of editing '.storage' by hand.

    Reported to the web ui so it can offer both ways out: set it up again or remove it.
    """
    orphans = []
    for gateway in get_ui_gateways(hass):
        try:
            if find_config_entry(hass, int(gateway[CONF_ID])) is not None:
                continue
        except Exception:   # noqa: BLE001 - a stored gateway without a usable id
            continue
        orphans.append({
            'id': gateway.get(CONF_ID),
            'name': gateway.get(CONF_NAME) or '',
            'device_type': gateway.get(CONF_DEVICE_TYPE),
            'serial_path': get_serial_path(gateway),
            'base_id': gateway.get(CONF_BASE_ID),
            'description': get_description(gateway),
        })
    return sorted(orphans, key=lambda gateway: int(gateway['id']))


async def async_create_config_entry(hass: HomeAssistant, gateway: dict):
    """Create the config entry of a stored gateway, so Home Assistant sets it up.

    The same flow `ws_gateway_add` uses - a gateway is only ever built from an entry, so this
    is what turns a stored gateway into a running one.
    """
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={'source': SOURCE_UI_GATEWAY},
        data={
            CONF_GATEWAY_DESCRIPTION: get_description(gateway),
            CONF_SERIAL_PATH: get_serial_path(gateway),
        },
    )


async def async_repair_gateway(hass: HomeAssistant, gateway_id: int) -> dict:
    """Give a stored gateway its missing config entry back.

    Does nothing if the gateway already has one - repairing twice must not create a second
    entry for the same gateway.
    """
    gateway = next((stored for stored in get_ui_gateways(hass)
                    if int(stored[CONF_ID]) == int(gateway_id)), None)
    if gateway is None:
        return {'repaired': False, 'reason': 'unknown_gateway'}

    if find_config_entry(hass, int(gateway_id)) is not None:
        return {'repaired': False, 'reason': 'already_set_up'}

    result = await async_create_config_entry(hass, gateway)
    created = result.get('type') == 'create_entry'
    LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Gateway '{get_description(gateway)}' had no "
                f"Home Assistant entry - {'created one' if created else 'creating one failed'}.")
    return {'repaired': created, 'flow_result': result.get('type'), 'reason': result.get('reason')}


async def async_apply_to_config_entry(hass: HomeAssistant, gateway: dict) -> dict:
    """Write description and connection of a changed gateway into its config entry.

    The entry carries the description and the serial path (see async_setup_entry), so a
    renamed or re-plugged gateway has to be updated there as well. Updating the entry
    triggers the update listener which reloads the gateway; if nothing in the entry changed,
    the reload is requested explicitly - the rest of the configuration lives in the store and
    is only read while setting up.
    """
    entry = find_config_entry(hass, int(gateway[CONF_ID]))
    if entry is None:
        return {'config_entry_updated': False, 'reloaded': False}

    data = dict(entry.data)
    data[CONF_GATEWAY_DESCRIPTION] = get_description(gateway)
    data[CONF_SERIAL_PATH] = get_serial_path(gateway)

    if data != dict(entry.data):
        if data.get(CONF_SERIAL_PATH) != entry.data.get(CONF_SERIAL_PATH):
            hass.data.setdefault(DATA_ELTAKO, {}).setdefault(DATA_MANUAL_GATEWAY_PATHS, {})[
                int(gateway[CONF_ID])] = data.get(CONF_SERIAL_PATH)
        hass.config_entries.async_update_entry(entry, data=data)
        return {'config_entry_updated': True, 'reloaded': True}

    await hass.config_entries.async_reload(entry.entry_id)
    return {'config_entry_updated': False, 'reloaded': True}


async def async_remove_gateway(hass: HomeAssistant, gateway_id: int) -> bool:
    """Remove a gateway of the user interface (its config entry has to be removed separately)."""
    gateways = get_ui_gateways(hass)
    remaining = [gateway for gateway in gateways if int(gateway[CONF_ID]) != int(gateway_id)]
    if len(remaining) == len(gateways):
        return False

    await _async_save(hass, remaining)
    # its bus positions and memory images go with it (a later gateway may get the same id)
    from ..observation.bus_members import get_registry
    registry = get_registry(hass)
    if registry is not None:
        registry.forget_gateway(int(gateway_id))
    # and so does the stick it was bound to - otherwise the next gateway with this id opens
    # the port of the removed one instead of its own
    from ..tools.gateway_scan import async_forget_gateway_identity
    try:
        await async_forget_gateway_identity(hass, int(gateway_id))
    except Exception as e:  # noqa: BLE001 - the removal itself has succeeded
        LOGGER.warning(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Cannot forget the port of gateway "
                       f"{gateway_id}: {e}")
    LOGGER.info(f"[{LOG_PREFIX_GATEWAY_CONFIG}] Removed gateway {gateway_id} from the user interface.")
    return True


### ---------------------------------------------------------------------------
### descriptor for the web ui / config flow
### ---------------------------------------------------------------------------

def get_gateway_type_descriptors() -> list[dict]:
    """All supported gateway types incl. the fields they need."""
    from ..const import BAUD_RATE_DEVICE_TYPE_MAPPING

    display_names = {
        GatewayDeviceType.EnOceanUSB300.value: 'USB300',
        GatewayDeviceType.GatewayEltakoFAM14.value: 'FAM14',
        GatewayDeviceType.GatewayEltakoFGW14USB.value: 'FGW14-USB',
        GatewayDeviceType.GatewayEltakoFAMUSB.value: 'FAM-USB',
        GatewayDeviceType.EltakoFTD14.value: 'FTD14',
        GatewayDeviceType.ESP3.value: 'ESP3 gateway',
        GatewayDeviceType.LAN.value: 'LAN gateway',
        GatewayDeviceType.LAN_ESP2.value: 'LAN ESP2 gateway',
        GatewayDeviceType.VirtualNetworkAdapter.value: 'Virtual network adapter',
    }
    seen = {}
    for device_type in GatewayDeviceType:
        if device_type.value in seen:
            continue
        is_lan = GatewayDeviceType.is_lan_gateway(device_type)
        baud_rate = BAUD_RATE_DEVICE_TYPE_MAPPING.get(device_type, -1)
        seen[device_type.value] = {
            'device_type': device_type.value,
            'display_name': display_names.get(device_type.value, device_type.value),
            'protocol': 'ESP2' if GatewayDeviceType.is_esp2_gateway(device_type) else 'ESP3',
            'is_lan': is_lan,
            'is_bus_gateway': GatewayDeviceType.is_bus_gateway(device_type),
            # only a FAM14 may scan the bus and read/write the device memories (issue #248)
            'can_access_bus_memory': GatewayDeviceType.can_access_bus_memory(device_type),
            'is_transceiver': GatewayDeviceType.is_transceiver(device_type),
            'baud_rate': baud_rate if baud_rate > 0 else None,
            'fields': FIELDS_LAN if is_lan else FIELDS_SERIAL,
        }
    return list(seen.values())


def get_form_descriptor(hass: HomeAssistant) -> dict:
    """Everything the web ui needs to render the 'add gateway' wizard."""
    # the full scan knows which port is already used by a gateway ('free' flag)
    from ..tools.gateway_scan import scan as scan_ports

    config = hass.data.get(DATA_ELTAKO, {}).get(ELTAKO_CONFIG, {}) or {}
    ui_ids = {int(gateway[CONF_ID]) for gateway in get_ui_gateways(hass)}

    configured_gateways = list(config.get(CONF_GATEWAY, []) or [])
    by_id = {int(gateway[CONF_ID]): gateway for gateway in configured_gateways
             if gateway.get(CONF_ID) is not None}

    def resolve_effective_base_id(gateway):
        """Follow the base-id source so dependent gateways display the bus value."""
        current = gateway
        visited = set()
        while current.get(CONF_GATEWAY_BUS_ID) is not None:
            try:
                parent_id = int(current[CONF_GATEWAY_BUS_ID])
            except (TypeError, ValueError):
                break
            if parent_id in visited or parent_id not in by_id:
                break
            visited.add(parent_id)
            current = by_id[parent_id]
        return current.get(CONF_BASE_ID), current.get(CONF_ID)

    def resolve_effective_sender_address_offset(gateway):
        """Resolve the effective sender range for bus and wireless gateways.

        Wireless gateways use their own Base-ID as the beginning of the permitted sender
        range. Only a bus gateway, or a LAN gateway explicitly assigned to a bus, uses the
        configurable local sender offset.
        """
        current = gateway
        visited = set()
        while current.get(CONF_GATEWAY_BUS_ID) is not None:
            try:
                parent_id = int(current[CONF_GATEWAY_BUS_ID])
            except (TypeError, ValueError):
                break
            if parent_id in visited or parent_id not in by_id:
                break
            visited.add(parent_id)
            current = by_id[parent_id]
        current_type = GatewayDeviceType.find(str(current.get(CONF_DEVICE_TYPE, '')))
        if (current.get(CONF_GATEWAY_BUS_ID) is None
                and current_type is not None
                and not GatewayDeviceType.is_bus_gateway(current_type)):
            return current.get(CONF_BASE_ID, '00-00-00-00'), current.get(CONF_ID)
        return (current.get(CONF_SENDER_ADDRESS_OFFSET, DEFAULT_SENDER_ADDRESS_OFFSET),
                current.get(CONF_ID))

    gateways = []
    for gateway in configured_gateways:
        from_ui = int(gateway.get(CONF_ID, -1)) in ui_ids
        display_base_id, base_id_source_id = resolve_effective_base_id(gateway)
        display_sender_offset, sender_offset_source_id = resolve_effective_sender_address_offset(gateway)
        gateways.append({
            'id': gateway.get(CONF_ID),
            'name': gateway.get(CONF_NAME) or "",
            'device_type': str(gateway.get(CONF_DEVICE_TYPE)),
            'base_id': display_base_id,
            'configured_base_id': gateway.get(CONF_BASE_ID),
            'base_id_inherited': base_id_source_id != gateway.get(CONF_ID),
            'base_id_source_id': base_id_source_id,
            'sender_address_offset': display_sender_offset,
            'configured_sender_address_offset': gateway.get(CONF_SENDER_ADDRESS_OFFSET,
                                                            DEFAULT_SENDER_ADDRESS_OFFSET),
            'sender_address_offset_inherited': sender_offset_source_id != gateway.get(CONF_ID),
            'sender_address_offset_source_id': sender_offset_source_id,
            'serial_path': gateway.get(CONF_SERIAL_PATH),
            'address': gateway.get(CONF_GATEWAY_ADDRESS),
            'port': gateway.get(CONF_GATEWAY_PORT),
            'auto_reconnect': gateway.get(CONF_GATEWAY_AUTO_RECONNECT, True),
            'message_delay': gateway.get(CONF_GATEWAY_MESSAGE_DELAY),
            'reconnect_timeout': gateway.get(CONF_GATEWAY_RECONNECT_TIMEOUT, 10.0),
            'bus_gateway_id': gateway.get(CONF_GATEWAY_BUS_ID),
            'source': 'ui' if from_ui else 'yaml',
            # a gateway without hardware: its devices are simulated (see simulation/). Every
            # list of the web ui marks it, so a simulated device is never mistaken for a real one.
            'simulated': bool(gateway.get(CONF_SIMULATED, False)),
            # only a gateway of the user interface can be changed here, see async_update_gateway
            'editable': from_ui,
            'description': get_description(gateway) if gateway.get(CONF_DEVICE_TYPE) else None,
        })

    bus_gateways = [
        {'id': gateway['id'], 'name': gateway['name'] or get_description(gateway)}
        for gateway in gateways
        if GatewayDeviceType.is_bus_gateway(
            GatewayDeviceType.find(gateway.get('device_type', ''))
        )
    ]

    return {
        'gateways': gateways,
        'bus_gateways': bus_gateways,
        'types': get_gateway_type_descriptors(),
        'next_free_id': get_next_free_id(hass, config),
        'ports': [{'device': port['device'], 'name': port.get('name'),
                   'free': port.get('free', True), 'by_id': port.get('by_id'),
                   'suggested_device_types': port.get('suggested_device_types', [])}
                  for port in scan_ports(hass)['ports']],
        'default_base_id': '00-00-00-00',
        'default_sender_address_offset': DEFAULT_SENDER_ADDRESS_OFFSET,
        'editable_fields': list(EDITABLE_FIELDS),
        'hint': "A FAM14 and ESP3 gateways (e.g. USB300) report their official Base-ID automatically after "
                "connecting - simply leave 00-00-00-00, it is stored here as soon as it is known. "
                "For a FAM-USB enter the base id printed on the device, for a FGW14-USB the base "
                "id of its FAM14. The sender address offset is a separate local address range and "
                "defaults to 00-00-B0-00; gateways on the same bus inherit it.",
    }


### ---------------------------------------------------------------------------
### websocket api
### ---------------------------------------------------------------------------

def register_websocket_commands(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_gateway_form)
    websocket_api.async_register_command(hass, ws_gateway_add)
    websocket_api.async_register_command(hass, ws_gateway_update)
    websocket_api.async_register_command(hass, ws_gateway_read_base_id)
    websocket_api.async_register_command(hass, ws_gateway_bus_base_id)
    websocket_api.async_register_command(hass, ws_gateway_remove)
    websocket_api.async_register_command(hass, ws_gateway_repair)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required('type'): WS_GATEWAY_FORM})
@websocket_api.async_response
async def ws_gateway_form(hass: HomeAssistant, connection, msg) -> None:
    descriptor = await hass.async_add_executor_job(get_form_descriptor, hass)
    connection.send_result(msg['id'], descriptor)


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_BUS_BASE_ID,
    vol.Optional('bus_gateway_id', default=None): vol.Any(None, vol.Coerce(int)),
})
@websocket_api.async_response
async def ws_gateway_bus_base_id(hass: HomeAssistant, connection, msg) -> None:
    """Resolve the Base-ID shown when a gateway is assigned to another bus."""
    base_id, source_id = get_bus_base_id(hass, msg.get('bus_gateway_id'))
    sender_offset, sender_source_id = get_bus_sender_address_offset(hass, msg.get('bus_gateway_id'))
    connection.send_result(msg['id'], {
        'bus_gateway_id': msg.get('bus_gateway_id'),
        'base_id': base_id or '00-00-00-00',
        'base_id_inherited': source_id is not None,
        'base_id_source_id': source_id,
        'sender_address_offset': sender_offset or DEFAULT_SENDER_ADDRESS_OFFSET,
        'sender_address_offset_inherited': sender_source_id is not None,
        'sender_address_offset_source_id': sender_source_id,
    })


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_ADD,
    vol.Required('gateway'): dict,
})
@websocket_api.async_response
async def ws_gateway_add(hass: HomeAssistant, connection, msg) -> None:
    """Store the gateway and create its config entry, so it is set up right away."""
    try:
        validated = await async_add_gateway(hass, msg['gateway'])
    except vol.Invalid as e:
        connection.send_error(msg['id'], 'invalid_gateway', str(e))
        return

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={'source': SOURCE_UI_GATEWAY},
        data={
            CONF_GATEWAY_DESCRIPTION: get_description(validated),
            CONF_SERIAL_PATH: get_serial_path(validated),
        },
    )

    connection.send_result(msg['id'], {
        'gateway': {str(key): str(value) for key, value in validated.items()},
        'config_entry_created': result.get('type') == 'create_entry',
        'flow_result': result.get('type'),
        'reason': result.get('reason'),
    })


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_UPDATE,
    vol.Required('gateway_id'): vol.Coerce(int),
    vol.Required('gateway'): dict,
})
@websocket_api.async_response
async def ws_gateway_update(hass: HomeAssistant, connection, msg) -> None:
    """Store a UI gateway change and schedule the potentially slow reconnect in the background."""
    try:
        validated = await async_update_gateway(hass, msg['gateway_id'], msg['gateway'])
    except vol.Invalid as e:
        connection.send_error(msg['id'], 'invalid_gateway', str(e))
        return

    async def apply_in_background() -> None:
        try:
            await async_apply_to_config_entry(hass, validated)
            await async_reload_bus_transports(hass, msg['gateway_id'])
        except Exception:  # noqa: BLE001 - the websocket response has already been sent
            LOGGER.exception("[%s] Background reload of gateway %s failed",
                             LOG_PREFIX_GATEWAY_CONFIG, msg['gateway_id'])

    hass.async_create_task(apply_in_background())
    connection.send_result(msg['id'], {
        'gateway': {str(key): str(value) for key, value in validated.items()},
        'reload_pending': True,
    })


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_READ_BASE_ID,
    vol.Required('gateway_id'): vol.Coerce(int),
})
@websocket_api.async_response
async def ws_gateway_read_base_id(hass: HomeAssistant, connection, msg) -> None:
    """Read and persist the current hardware Base-ID through the normal gateway path.

    A dependent FGW14-USB cannot report a Base-ID of its own. In that case the FAM14 which
    owns the bus is queried instead. This is deliberately a backend operation: the frontend
    must not infer connectivity or manufacture a Base-ID.
    """
    try:
        result = await async_read_gateway_base_id(hass, msg['gateway_id'])
    except ValueError as err:
        connection.send_error(msg['id'], 'unknown_gateway', str(err))
        return
    except RuntimeError as err:
        connection.send_error(msg['id'], 'base_id_read_failed', str(err))
        return

    connection.send_result(msg['id'], result)


async def async_read_gateway_base_id(hass: HomeAssistant, gateway_id: int) -> dict:
    """Read the current Base-ID for a gateway and persist the value.

    The returned gateway may be an FGW14-USB, in which case the configured bus gateway is
    queried because the FGW14-USB has no Base-ID of its own.
    """
    gateways = [value for value in (hass.data.get(DATA_ELTAKO, {}) or {}).values()
                if hasattr(value, 'dev_id') and hasattr(value, 'query_for_base_id_and_version')]
    gateway = next((value for value in gateways if value.dev_id == gateway_id), None)
    if gateway is None:
        raise ValueError(f'Gateway {gateway_id} is not available.')

    source_id = getattr(gateway, 'bus_gateway_id', None)
    source = next((value for value in gateways if value.dev_id == source_id), gateway)
    try:
        if not source._bus.is_active():
            raise RuntimeError('The gateway is not connected.')
        # The normal connection hook deliberately runs once. A manual read is an explicit
        # retry and therefore resets that guard, while the existing lock still prevents overlap.
        source._base_id_query_done = False
        await source.query_for_base_id_and_version(True)
        base_id = source.base_id
        if base_id is None or not base_id[0] or int.from_bytes(base_id[0], 'big') == 0:
            raise RuntimeError('The gateway did not report a Base-ID.')
        base_id_text = b2s(base_id[0])
        await async_update_gateway_base_id(hass, source.dev_id, base_id_text)
    except Exception as err:  # noqa: BLE001 - return a useful diagnostic to the UI
        raise RuntimeError(str(err)) from err

    return {
        'gateway_id': gateway_id,
        'source_gateway_id': source.dev_id,
        'base_id': base_id_text,
        'connected': True,
    }


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_REMOVE,
    vol.Required('gateway_id'): vol.Coerce(int),
})
@websocket_api.async_response
async def ws_gateway_remove(hass: HomeAssistant, connection, msg) -> None:
    """Remove the gateway and its config entry."""
    gateway_id = msg['gateway_id']

    # The YAML configuration is read-only from this page. Check the UI store before touching
    # the Home Assistant config entry; otherwise a stale/misclassified button could remove the
    # entry while leaving the gateway in configuration.yaml, which makes the removal appear to
    # do nothing after the next reload.
    removed = await async_remove_gateway(hass, gateway_id)
    if not removed:
        connection.send_error(
            msg['id'], 'not_ui_gateway',
            f"Gateway {gateway_id} is not managed by the web UI and cannot be removed here.",
        )
        return

    removed_entries = 0
    for entry in list(hass.config_entries.async_entries(DOMAIN)):
        try:
            entry_id = config_helpers.get_id_from_gateway_name(entry.data[CONF_GATEWAY_DESCRIPTION])
        except Exception:   # noqa: BLE001
            continue
        if entry_id == gateway_id:
            await hass.config_entries.async_remove(entry.entry_id)
            removed_entries += 1

    connection.send_result(msg['id'], {'removed': True, 'removed_config_entries': removed_entries})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required('type'): WS_GATEWAY_REPAIR,
    vol.Required('gateway_id'): vol.Coerce(int),
})
@websocket_api.async_response
async def ws_gateway_repair(hass: HomeAssistant, connection, msg) -> None:
    """Create the missing config entry of a stored gateway (see get_gateways_without_entry)."""
    connection.send_result(msg['id'], await async_repair_gateway(hass, msg['gateway_id']))
