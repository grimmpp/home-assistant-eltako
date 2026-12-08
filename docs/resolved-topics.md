# Resolved topics: how to apply them

This page turns the most common questions from resolved GitHub issues into
operational instructions. It is intentionally written from the point of view
of an installed system: which address to use, which gateway must be selected,
and what result to expect.

## Migrating from version 1

Install version 2.2.x, restart Home Assistant, and open the ELTAKO **Overview**
before changing devices. Existing v1 gateway descriptions are migrated when the
config entry is loaded. Check the following values for every actuator:

* device address and device EEP;
* the Home Assistant `sender.id` and `sender.eep`;
* the gateway which transmits the command;
* whether that sender is still taught into the actuator.

Do not configure the same serial adapter in two integrations. The official
EnOcean integration, EnOceanMQTT and ELTAKO must not open the same USB or serial
gateway in parallel. If a migrated device has the right incoming status but no
reaction to commands, inspect the outgoing telegram and sender teach-in before
recreating the device.

See [Migration from v1.x to v2.2.x](./migration-v1-to-v2.2.md).

## Several gateways on one RS485 bus

Use the FAM14 as the canonical bus gateway. Its Base ID defines the external
address space for that bus. FGW14, FGW14-USB and a TCP-to-serial gateway on the
same bus must reference the FAM14 through `bus_gateway_id` (or the equivalent
field in the web UI).

```yaml
eltako:
  gateway:
    - id: 1
      device_type: fam14
      base_id: FF-AA-00-00
    - id: 2
      device_type: lan-gw-esp2
      bus_gateway_id: 1
      host: 192.0.2.20
```

Devices on that bus keep their local addresses such as `00-00-00-05`. The
integration expands local status telegrams with the shared FAM14 Base ID for
Home Assistant identity and converts external commands back to local bus
addresses before transmission. The secondary gateways inherit the Base ID; it
must not be copied as an unrelated independent radio Base ID.

If the FAM14 Base ID changes, update the FAM14 configuration and then verify the
inherited Base ID shown for every secondary bus gateway. Reassigning the
canonical bus gateway is supported, but two gateways must not claim the same
bus unless they are physically connected to it.

## A USB or radio gateway connected to the bus by radio

An independent USB300, FAM-USB or other wireless gateway is different from a
secondary wired bus gateway. It has its own Base ID and communicates with the
bus only through external EnOcean addresses.

* use the USB gateway Base ID for the sender addresses Home Assistant transmits;
* use the FAM14 Base ID plus the local bus address for a bus actuator's external
  device address;
* do not set `bus_gateway_id` unless the gateway is actually connected to the
  same RS485 bus.

This is why a bus actuator and a decentralized actuator can be configured under
the same radio gateway while still retaining different address rules.

## USB300, ESP3 and LAN gateways

Version 2 uses the native ESP3 transport from `eltako14bus` for USB300, FAM-USB
515 and MGW-LAN/TCP gateways. The old ESP2 conversion dependency is not required
for these gateways.

When a gateway receives but does not transmit:

1. ensure no other integration owns the serial adapter;
2. verify that the sender is inside the gateway's Base ID through Base ID + 127;
3. verify the sender EEP and actuator teach-in;
4. inspect the live telegram view for an outgoing telegram;
5. for LAN, verify the host, TCP port and that the gateway is not being used as
   both an independent radio gateway and a bus gateway accidentally.

An outgoing telegram visible in the log proves transmission from Home Assistant,
not that the actuator accepts it. The actuator still needs to know that sender.

### FGW14-USB over serial-over-TCP

An FGW14-USB can keep the gateway type `fgw14usb` while its serial connection is
provided by a bridge such as `socket://192.0.2.20:2001` or
`rfc2217://192.0.2.20:4001`. These URLs are complete transport endpoints and are
not local USB device paths. Version 2.2.14 preserves them before USB identity
discovery, so a local USB gateway cannot replace the network connection during
startup. Keep the FGW14-USB type: changing it to a LAN gateway is not required and
would change its bus capabilities.

## Importing PCT14 and EODM projects

Open the **Configurations** or **Devices** page and choose **Import**. Multiple
files can be selected in one operation. PCT14 XML exports, EnOcean Device
Manager `.eodm` projects and supported YAML files are previewed before they are
applied.

For a PCT14 project:

1. import the FAM14 project first;
2. check the detected Base ID and local bus addresses;
3. review the generated EEP and taught-in sender information;
4. apply the preview and run **Search devices** if the devices are not already
   present;
5. add FGW14 or TCP connection details manually, because PCT14 does not contain
   Home Assistant host/port information.

Export the resulting effective configuration as YAML after reviewing it. The
export includes devices created in the web UI and retained unknown-device
metadata. Import never transmits telegrams or changes actuator memory by itself.

## Window contacts and window handles

Do not choose the platform from the EEP alone. `F6-10-00` is used by both binary
contacts and the FFG7B tri-state window handle:

* FTKE, FFTE, FTK and FTS14EM are configured as `binary_sensor`; closed and
  open/tilted are reduced to the binary open/closed state;
* FFG7B is configured as a `sensor`; closed, open and tilted remain distinct.

For `A5-14-09` and `A5-14-0A`, configure the multi-function device according to
its actual product. The binary contact entity is safe for automations, while the
additional position sensor can expose closed, open and tilted where the profile
provides that information.

## A5-14 multi-function sensors

Use the exact A5-14 profile reported by the device. Version 2 can expose the
fields supplied by `eltako14bus`, including contact/door/lock/vibration/alarm and
supply voltage where defined. Do not expect an illumination entity from
`A5-14-0A` unless the selected library profile actually defines illumination.

If an entity is missing, check the raw telegram and selected EEP first. A
profile mismatch can make a valid telegram look like a missing sensor.

## Temperature calibration

For `A5-10-03`, set the per-device temperature offset in the device configuration
when the reported setpoint needs calibration. Positive and negative values are
accepted; the default is `0 °C`. The offset changes the reported target/setpoint
value only. It does not change the measured room temperature, the raw telegram,
or other devices using the same profile.

## Covers and tilt

For covers using `H5-3F-7F`, version 2 calculates the runtime and encodes it in
100 ms units. The integration does not block Home Assistant with a sleep and does
not send a separate stop telegram for tilt. Configure the cover travel times
accurately so the calculated runtime represents the real actuator.

If an intermediate position is estimated incorrectly after an external movement,
use the `eltako.invalidate_cover_position` service and let the next status
telegram establish a fresh state. `invert_direction` is configured per cover if
the physical open/close direction is reversed.

## D2-01 electronic switch actuators

Configure a D2-01 device as a `switch` with its exact D2-01 EEP. Native ESP3/VLD
status and measurement telegrams are used; they must not be forced through an
ESP2-only profile. D2-01-0E additionally provides power and energy entities when
those measurements are present in the profile.

If switching works but power or energy is missing, verify the exact EEP and look
for the addressed measurement response in the live telegram view.

## FL62 and other teach-in devices

Version 2 supports FL62 through the native ESP3 path. The device profile is
`M5-38-08` and the sender profile used for teach-in is `A5-38-08`. Use the
device's **Teach in** action while the actuator is ready to learn; the sender
must be the address Home Assistant will use later.

For ordinary actuator operation, a virtual PTM215/FT55 rocker is not required.
Once the sender is taught in, Home Assistant can switch the actuator directly.
Rocker simulation is useful only for testing button-triggered automations or
installations without physical hardware.

