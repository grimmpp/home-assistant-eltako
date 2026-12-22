"""Representation of an Eltako device."""

from eltakobus.message import (ESP2Message, EltakoWrappedRPS, EltakoWrapped1BS, EltakoWrapped4BS,
                               RPSMessage, Regular4BSMessage, Regular1BSMessage, VLDMessage, prettify)
from eltakobus.util import AddressExpression, b2s
from eltakobus.eep import EEP

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity_platform import DATA_ENTITY_PLATFORM
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, dispatcher_send
from homeassistant.helpers.entity import Entity
from homeassistant.helpers import area_registry as ar, device_registry as dr
from homeassistant.const import CONF_ID, Platform

from ..const import (CONF_GATEWAY_ID, DATA_ADDITIONAL_SENDERS, DATA_ELTAKO, DOMAIN,
                     ELTAKO_GLOBAL_EVENT_BUS_ID, LOGGER, MANUFACTURER, SIGNAL_SEND_MESSAGE)
from .gateway import EnOceanGateway
from ..config import config_helpers


SUPPORTED_MESSAGE_TYPES = (
    EltakoWrappedRPS,
    EltakoWrapped1BS,
    EltakoWrapped4BS,
    RPSMessage,
    Regular1BSMessage,
    Regular4BSMessage,
    VLDMessage,
)


def get_device_by_identifier(device_registry, identifier: tuple[str, str], config_entry_id: str | None):
    """Find a device scoped to its config entry when supported by Home Assistant."""
    scoped_lookup = getattr(device_registry, "async_get_device_by_identifier", None)
    if scoped_lookup is not None and config_entry_id is not None:
        return scoped_lookup(identifier, config_entry_id)
    # Compatibility with Home Assistant versions before the scoped registry API.
    try:
        return device_registry.async_get_device(identifiers={identifier})
    except AttributeError:
        # A registry can be obtained before Home Assistant has initialized its in-memory
        # indexes (notably in early startup and lightweight test hosts). DeviceInfo can still
        # be returned; the via-device relation will be resolved on the normal HA lifecycle.
        return None


class EltakoEntity(Entity):
    """Parent class for all entities associated with the Eltako component."""

    # Only entities which represent a device of the configuration carry an address which can
    # be validated against the gateway. Gateway-level, metadata, diagnostic, event-listener
    # and configuration entities intentionally use the gateway base id or 00-00-00-00 and
    # must not be validated as actuators - otherwise they produce false warnings.
    _attr_is_actuator_entity = True


    def __init__(self, platform: str, gateway: EnOceanGateway, dev_id: AddressExpression, dev_name: str="Device", dev_eep: EEP=None, description_key:str=None, dev_area: str=None):
        """Initialize the device."""
        self._attr_has_entity_name = True
        self._attr_should_poll = True

        self._attr_ha_platform = platform
        self._attr_gateway = gateway
        self.hass = self.gateway.hass
        self.general_settings = self.gateway.general_settings
        self._attr_dev_id = dev_id
        self._attr_dev_name = config_helpers.get_device_name(dev_name, dev_id, self.general_settings)
        self._attr_dev_eep = dev_eep
        self._attr_dev_area = dev_area
        self.listen_to_addresses = []

        # calculate external address
        if self.dev_id.is_local_address():
            self._external_dev_id = self.dev_id.add(self.gateway.base_id)
        else:
            self._external_dev_id = self.dev_id

        self.listen_to_addresses.append( self._external_dev_id[0] )

        self.description_key = description_key
        self._attr_unique_id = config_helpers.get_device_id(gateway.dev_id, self.dev_id, self._get_description_key())
        # The unique id is the identity in the entity registry and must not be changed. It can
        # however end with '_' (e.g. gateway entities without description key), which is not a
        # valid object id, so it is only sanitized for the entity id.
        self.entity_id = f"{self._attr_ha_platform}.{config_helpers.sanitize_object_id(self._attr_unique_id)}"

        LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] Added entity {self.dev_name} ({type(self).__name__}).")

    def _get_description_key(self, description_key:str=None):
        if description_key is not None:
            self.description_key = description_key

        if hasattr(self, 'entity_description') and self.entity_description is not None:
            if self.description_key is None:
                self.description_key = self.entity_description.key

        return self.description_key

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        device_info = {
            "identifiers": {
                # Local bus addresses are only unique within one bus.  Use the
                # canonical external address so equal local addresses on two
                # buses remain separate while all gateways on one bus converge.
                (DOMAIN, b2s(self._external_dev_id) )
            },
            "name": self.dev_name,
            "manufacturer": MANUFACTURER,
            "model": self.dev_eep.eep_string,
            "suggested_area": self._attr_dev_area,
        }
        gateway_identifier = (DOMAIN, self.gateway.serial_path)
        try:
            device_registry = dr.async_get(self.hass)
        except RuntimeError:
            # Entity metadata can be requested while a test double or an early setup phase
            # has no device registry yet. Do not make entity construction depend on registry
            # initialization; HA will resolve the legacy identifier once the registry exists.
            device_registry = None
        gateway_device = get_device_by_identifier(
            device_registry, gateway_identifier, getattr(self.gateway, "config_entry_id", None)
        ) if device_registry is not None else None
        if gateway_device is not None:
            device_info["via_device_id"] = gateway_device.id
        else:
            # Older Home Assistant versions only support the identifier-based DeviceInfo field.
            # It is also the safe fallback while the registry is not initialized yet.
            device_info["via_device"] = gateway_identifier
        return DeviceInfo(**device_info)


    async def async_added_to_hass(self) -> None:
        """Call when entity about to be added to hass."""
        await super().async_added_to_hass()

        # FAM14/ESP2 gateways report their physical Base-ID asynchronously
        # after connecting.  Entities may have been created from a persisted
        # configuration before that response arrives, so keep their external
        # receive address synchronized with the runtime address space.
        self.gateway.add_base_id_change_handler(self._async_base_id_changed)
        self.async_on_remove(
            lambda: self.gateway.remove_base_id_change_handler(self._async_base_id_changed)
        )

        # Register callbacks.
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, ELTAKO_GLOBAL_EVENT_BUS_ID, self._message_received_callback
            )
        )

        # Force-assign the device to the configured area. suggested_area on
        # DeviceInfo is only honored on initial device creation, so for
        # devices that already exist in the registry we update them here.
        if self._attr_dev_area:
            self._assign_device_to_area(self._attr_dev_area)

        # load initial value
        if isinstance(self, RestoreEntity):
            # check if value is not set
            is_value_available = getattr(self, '_attr_native_value', None)
            if is_value_available is None:
                is_value_available = getattr(self, '_attr_is_on', None)

            # update values
            if is_value_available is None:
                try:
                    latest_state: State = await self.async_get_last_state()
                except Exception as e:  # noqa: BLE001 - restore state is optional
                    # HA can expose a partially initialized restore/entity registry while an
                    # entity is being added (notably during startup and in lightweight test
                    # harnesses). A missing restored value must never keep the entity offline.
                    LOGGER.debug("[%s %s] Cannot load the last state of %s: %s",
                                 self._attr_ha_platform, self.dev_id, self.dev_name, e)
                    latest_state = None
                if latest_state is not None:
                    try:
                        self.load_value_initially(latest_state)
                    except Exception as e:   # noqa: BLE001 - restoring the last state must not prevent the entity from loading
                        # Restoring the last state must never prevent the entity from being added.
                        # Otherwise Home Assistant aborts the registration and the entity stays
                        # unavailable until the next restart. (e.g. attributes of the old state are missing)
                        LOGGER.warning(f"[{self._attr_ha_platform} {self.dev_id}] Cannot restore last state "
                                       f"'{latest_state.state}' of {self.dev_name}: {e}", exc_info=True)

    async def _async_base_id_changed(self, base_id: AddressExpression) -> None:
        """Update the external receive address after a gateway reports its Base-ID.

        Local Series-14 device addresses are converted to external addresses for
        global telegram dispatch.  The configured Base-ID can differ from the
        physical FAM14 Base-ID after a migration, so retaining the old address
        makes valid status telegrams appear as unknown to every entity.
        """
        if not self.dev_id.is_local_address():
            return

        self._external_dev_id = self.dev_id.add(base_id)
        if self.listen_to_addresses:
            self.listen_to_addresses[0] = self._external_dev_id[0]
        else:
            self.listen_to_addresses.append(self._external_dev_id[0])
        LOGGER.debug(
            "[%s %s] Updated external receive address to %s after gateway Base-ID change",
            self._attr_ha_platform,
            self.dev_id,
            b2s(self._external_dev_id[0]),
        )

    def _assign_device_to_area(self, area_name: str) -> None:
        """Ensure the configured area exists and link this entity's device to it."""
        area_reg = ar.async_get(self.hass)
        area = area_reg.async_get_area_by_name(area_name)
        if area is None:
            area = area_reg.async_create(area_name)

        device_reg = dr.async_get(self.hass)
        device = get_device_by_identifier(
            device_reg,
            (DOMAIN, b2s(self._external_dev_id)),
            getattr(self.gateway, "config_entry_id", None),
        )
        if device is not None and device.area_id != area.id:
            device_reg.async_update_device(device.id, area_id=area.id)
            LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] Assigned device to area '{area_name}' (id={area.id}).")


    def load_value_initially(self, latest_state:State):
        """This function is implemented in the concrete devices classes"""
        LOGGER.warning(f"[{self._attr_ha_platform} {self.dev_id}] DOES NOT HAVE AN IMPLEMENTATION FOR: load_value_initially()")
        LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] latest state - state: {latest_state.state}")
        LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] latest state - attributes: {latest_state.attributes}")


    def validate_dev_id(self) -> bool:
        if not self._attr_is_actuator_entity:
            return True
        return self.gateway.validate_dev_id(self.dev_id, self.dev_name)


    def validate_sender_id(self, sender_id=None) -> bool:
        if not self._attr_is_actuator_entity:
            return True

        if sender_id is None:
            # actuator entities store the sender as '_sender_id' (light, switch, cover, climate),
            # buttons and other helper entities as 'sender_id'.
            sender_id = getattr(self, "sender_id", None) or getattr(self, "_sender_id", None)

        if sender_id is not None:
            return self.gateway.validate_sender_id(sender_id, self.dev_name)
        return True

    @property
    def external_dev_id(self) -> str:
        return b2s(self._external_dev_id)

    @property
    def dev_name(self) -> str:
        """Return the name of device."""
        return self._attr_dev_name

    @property
    def dev_eep(self):
        """Return the eep of device."""
        return self._attr_dev_eep

    @property
    def dev_id(self) -> AddressExpression:
        """Return the id of device."""
        return self._attr_dev_id

    @property
    def gateway(self) -> EnOceanGateway:
        """Return the supporting gateway of device."""
        return self._attr_gateway

    @property
    def unique_id(self) -> str:
        """Return the unique id of device"""
        return self._attr_unique_id

    def _message_received_callback(self, data: dict) -> None:
        """Handle incoming messages."""
        msg = data['esp2_msg']

        if isinstance(msg, SUPPORTED_MESSAGE_TYPES):
            adr = AddressExpression((msg.address, None))
            if adr.is_local_address():
                adr = adr.add(self.gateway.base_id)

            # LOGGER.debug(f"[{self.platform} {self.dev_id}] check if message address {b2s(msg.address)} is in registered list {', '.join([b2s(a) for a in self.listen_to_addresses])}")
            if adr[0] in self.listen_to_addresses:
                ## TODO: filter out message sent twice through other gateways
                self.value_changed(msg)


    def value_changed(self, msg: ESP2Message):
        """Update the internal state of the device when a message arrives."""

    def send_message(self, msg: ESP2Message | VLDMessage):
        """Put message on RS485 bus. First the message is put onto HA event bus so that other automations can react on messages."""
        event_id = config_helpers.get_bus_event_type(self.gateway.dev_id, SIGNAL_SEND_MESSAGE)
        dispatcher_send(self.hass, event_id, msg)
        self._send_via_additional_gateways(msg)

    def _send_via_additional_gateways(self, msg: ESP2Message) -> None:
        """Repeat the command with the sender of every other gateway this device is taught into.

        The radio is a virtual bus with several gateways (and repeaters) attached to it.
        A wireless device declared for more than one gateway has one entity, but a sender
        per gateway (collected by config_helpers.collect_additional_senders).

        The send signal itself already reaches every gateway (SIGNAL_SEND_MESSAGE is one
        shared dispatcher signal) - but a gateway only transmits senders of its own base id
        range (ESP3 chips enforce that). So the command has to be repeated once per taught-in
        gateway with THAT gateway's sender. Commands are idempotent and an actuator receiving
        a telegram several times (also via repeaters) is fine. The sender sits in
        body[-5:-1] of every RPS/1BS/4BS telegram (same layout the gateway uses when it
        rewrites local addresses to external ones).
        """
        try:
            senders = (self.hass.data.get(DATA_ELTAKO, {}) or {}).get(DATA_ADDITIONAL_SENDERS, {})
            if not senders:
                return
            additional = senders.get((str(self._attr_ha_platform), b2s(self.dev_id[0])))
            if not additional:
                return

            primary = getattr(self, '_sender_id', None)
            body = bytearray(msg.body)
            if primary is None or len(body) < 5 or body[-5:-1] != bytes(primary[0]):
                return      # not built with our sender (e.g. a forwarded telegram)

            for sender in additional:
                try:
                    alt_address = AddressExpression.parse(str(sender[CONF_ID]))
                    alt_body = bytearray(msg.body)
                    alt_body[-5:-1] = alt_address[0]
                    alt_msg = prettify(ESP2Message(bytes(alt_body)))
                    event_id = config_helpers.get_bus_event_type(sender[CONF_GATEWAY_ID], SIGNAL_SEND_MESSAGE)
                    dispatcher_send(self.hass, event_id, alt_msg)
                    LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] Repeated command via "
                                 f"gateway {sender[CONF_GATEWAY_ID]} with sender {sender[CONF_ID]}.")
                except Exception as e:  # noqa: BLE001 - one broken sender must not stop the others
                    LOGGER.warning(f"[{self._attr_ha_platform} {self.dev_id}] Cannot repeat command "
                                   f"via gateway {sender.get(CONF_GATEWAY_ID)}: {e}")
        except Exception as e:  # noqa: BLE001 - the fanout must never break the primary send
            LOGGER.debug(f"[{self._attr_ha_platform} {self.dev_id}] Additional-gateway fanout failed: {e}")


def validate_actuators_dev_and_sender_id(entities:list[EltakoEntity]):
    """Validate device and sender addresses of the configured devices.

    The lists handed over by the platform setups are mixed: besides the entities of the
    configured devices they also contain gateway-level, metadata, diagnostic and
    configuration entities. Those carry the gateway base id or 00-00-00-00 as device id by
    design and are skipped here (they set _attr_is_actuator_entity to False), so that a
    warning always points at a real address problem in the configuration.
    """
    for e in entities:
        if not getattr(e, '_attr_is_actuator_entity', True):
            LOGGER.debug(f"[{getattr(e, '_attr_ha_platform', '')} {getattr(e, 'dev_id', None)}] "
                         f"Skip address validation of {type(e).__name__} (no configured device).")
            continue
        e.validate_dev_id()
        e.validate_sender_id()

def log_entities_to_be_added(entities:list[EltakoEntity], platform:Platform) -> None:
    for e in entities:
        temp_eep = ""
        if e.dev_eep:
             temp_eep = f"eep: {e.dev_eep.eep_string}),"
        LOGGER.debug(f"[{platform} {e.dev_id}] Add entity {e.dev_name} (id: {e.dev_id},{temp_eep} gw: {e.gateway.dev_name}) to Home Assistant.")

def get_entity_from_hass(hass: HomeAssistant, domain:Platform, dev_id: AddressExpression) -> bool:
    entity_platforms = hass.data[DATA_ENTITY_PLATFORM][DOMAIN]
    for platform in entity_platforms:
        if platform.domain == domain:
            for entity in platform.entities.values():
                LOGGER.debug(f"checking entity type: {type(entity)}, dev_eep: {entity.dev_eep.eep_string}, dev_id: {entity.dev_id}")
                if entity.dev_id == dev_id:
                    return entity
    return None
