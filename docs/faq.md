# Frequently Asked Questions

This FAQ collects recurring setup and troubleshooting questions from the Eltako
community, GitHub issue reports and the [forum discussion about Eltako and Weber
Haus](https://community.simon42.com/t/enocean-steuerung-mit-eltako-weber-haus/4696?page=21).
For migration-specific questions, see [Migration from v1.x to
v2.2.x](./migration-v1-to-v2.2.md).
For practical instructions derived from resolved issues, see
[Resolved topics: how to apply them](./resolved-topics.md).

## Why is an actuator visible but does not switch?

An Eltako actuator only reacts to senders that are stored in its memory. Check
all of the following:

1. The actuator address and actuator EEP are correct.
2. The configured `sender.id` is the address Home Assistant actually transmits.
3. The configured `sender.eep` matches the command profile expected by the actuator.
4. The sender is taught into the actuator.
5. The sender belongs to the Base ID range of the selected wireless gateway.

For a bus actuator, use a connected FAM14 to write the sender into the actuator
memory. For a wireless actuator, put the actuator into teach-in mode and send the
Eltako teach-in telegram through the selected wireless gateway. The integration's
device teach-in action and sender check can guide this process.

## The gateway receives telegrams, but switching does not work. Is that a bug?

Not necessarily. Receiving proves that the adapter and receive path work, but it
does not prove that the transmitted sender is valid for the actuator. First check
the sender address, sender EEP, Base ID range and teach-in state. A command can be
visible in the log and still be ignored by the actuator because its sender is not
stored there.

## Why does a wireless gateway silently reject a sender?

Wireless transceivers only transmit sender addresses from their own 128-address
range: `Base ID` through `Base ID + 127`. A sender outside that range is not a
valid sender for that gateway. Use the configured gateway Base ID to derive the
sender, or select the gateway that owns the sender address.

The configuration checker reports this situation. The send-message service also
validates the sender and EEP instead of sending a misleading telegram.

## What is the difference between FAM14, FGW14-USB and USB300?

* **FAM14** is the bus master and can read and write actuator memory.
* **FGW14-USB** is a wired bus gateway. It can communicate with bus devices and
  can also provide the bus/radio path depending on the installation.
* **USB300** is an ESP3 wireless transceiver with its own Base ID range. It cannot
  write the memory of an RS485 actuator.

The gateway used for everyday operation must use sender addresses that the
actuators know. If operation is moved from a FAM14 to a wireless gateway, program
the wireless gateway's sender addresses into the bus actuators while the FAM14 is
still connected. See [Gateway usage](./gateway_usage/readme.md).

## Can I use several gateways on the same bus?

Yes. Configure the FAM14 as the canonical bus gateway and assign every FGW14,
FGW14-USB or TCP-to-serial gateway on that physical RS485 bus to it with
`bus_gateway_id`. They share the FAM14 Base ID and local device addresses. A
USB300 or FAM-USB which communicates with the bus by radio is different: it keeps
its own Base ID and uses external addresses, so it must not be assigned to the
FAM14 bus with `bus_gateway_id`.

The inherited Base ID is visible in the gateway configuration. Changing the
FAM14 Base ID later is supported; check the derived addresses and sender
configuration afterwards. See [Resolved topics](./resolved-topics.md#several-gateways-on-one-rs485-bus).

## Can I import a PCT14 project or export the whole configuration?

Yes. Use **Import** on the Configurations or Devices page and select a PCT14
`.xml`, EnOcean Device Manager `.eodm` or supported YAML file. Multiple files can
be previewed and applied together. Use **Export** to save the effective YAML,
including devices created in the web UI. PCT14 does not contain Home Assistant
TCP/serial connection details, so those gateway fields still need to be checked
or entered manually. Importing is configuration-only; it does not teach or
switch an actuator.

## Why does my window contact not show tilted?

This depends on the product, not only on `F6-10-00`. FTKE, FFTE, FTK and FTS14EM
are binary contacts and intentionally expose open/closed behavior. FFG7B is a
tri-state window handle and exposes closed/open/tilted. A5-14 multi-function
contacts can also expose a separate position sensor where the selected profile
defines it. Use the exact product and EEP in the device catalog.

## Do I need a virtual PTM215 or FT55 sender to switch an actuator?

No. After the Home Assistant sender has been taught into the actuator, Home
Assistant can switch it directly. Virtual F6-02-01 rocker senders are useful for
testing button-triggered automations and teach-in behavior without hardware, but
they are not required for normal actuator control.

## Why is a power or energy entity missing from a D2-01 device?

Power and energy are available only for D2-01 profiles which define those
measurements, such as D2-01-0E, and only after the addressed measurement response
has been received. Check the exact profile and the live telegram view before
assuming that the actuator or gateway is faulty.

## How do I calibrate an A5-10-03 setpoint sensor?

Set the device's temperature offset in its configuration. Positive and negative
offsets change the reported target/setpoint only; they do not alter the raw
telegram or the measured room temperature. The default offset is zero.

## Why does cover tilt not need a separate stop command anymore?

Version 2 encodes the calculated tilt runtime in 100 ms units in the
`H5-3F-7F` command. The actuator stops itself, so Home Assistant no longer waits
with a blocking sleep or sends a second stop telegram. Accurate open/close travel
times remain important for the calculation.

## Does the FGW14 need a Hold connection?

Yes. The Hold line must be connected reliably for FGW14 and FGW14-USB setups. The
termination resistor and bus wiring must also match the installation. A gateway
may be detected while bus communication is still unreliable if the Hold line or
bus termination is incorrect.

## Why is the USB300 detected but no telegram is sent?

Check the sender field name and format first. The service accepts `id`,
`sender_id`, `sender` or `address`, as a string such as `FF-A7-96-82` or a numeric
address such as `0xFFA79682`. Also verify that the sender is inside the USB300's
Base ID range and that the selected EEP can be encoded.

The symptom “the USB300 receives but does not transmit” has also been reported in
[GitHub issue #194](https://github.com/grimmpp/home-assistant-eltako/issues/194).
When reporting a similar problem, include the gateway type, Base ID, exact action
data and the relevant log entry.

## Can the official EnOcean integration run in parallel?

No, not on the same adapter. The official EnOcean integration, EnOceanMQTT and the
Eltako integration must not open the same USB300, FGW14-USB or other serial
adapter at the same time. This can cause dependency errors, missing telegrams,
or a setup that receives but cannot send reliably.

Disable the competing integration, remove stale configuration if necessary, then
restart Home Assistant before testing again. This is a setup conflict, not a
protocol-level migration bug.

## Why is the gateway not visible in a Docker installation?

The serial device must be passed through to the Home Assistant container and the
container user must have permission to access it. Check the host with `dmesg` or
the device path, then verify that the same path exists inside the container. A
YAML entry alone cannot make an adapter available if Docker has not passed through
the USB device.

## Why do climate entities show 0 °C, -1000 °C or 40 °C?

First verify the EEP against the actual device and raw telegram. `A5-10-06` and
`A5-10-12` are not interchangeable profiles. A wrong profile can decode valid
bytes into implausible temperatures or humidity values. Test the profile which is
actually used by the device and inspect the telegram log.

If the values are correct through a wired gateway but wrong through USB300, check
the ESP3-to-ESP2 conversion path and the gateway-specific logs. A working teach-in
does not prove that every climate data telegram is decoded correctly.

The following settings have different purposes:

* `room_sensor` is a Home Assistant entity supplying the current room temperature.
* `room_thermostat` is a physical EnOcean thermostat whose telegrams are received.
* `sender` is the address used by Home Assistant to control the heating actuator.

See [Heating and Cooling](./heating-and-cooling/readme.md) for the supported
climate configuration.

## Why does a target-temperature change reach the gateway but not the thermostat?

A FAM14 may receive radio telegrams and communicate with bus devices, but this
does not automatically make it a complete wireless thermostat gateway. The
configured climate sender, its EEP, the selected gateway and the thermostat's
teach-in state must all match. Check the outgoing telegram and whether the target
device is in learn mode when teaching the sender.

The forum reports cases where light and dimmer control worked while F4HK14/FUTH
climate values were wrong or target temperatures were not applied. These symptoms
should be isolated as a climate-profile or gateway-path problem rather than
treated as proof that all actuator control is broken.

## Why do devices configured in YAML differ from devices created in the web UI?

YAML remains the authoritative source for a YAML device. Web UI values do not
override an existing YAML declaration. A YAML device must be changed in
`configuration.yaml` and Home Assistant must be restarted or the configuration
reloaded as appropriate.

## What information should be included in a bug report?

Include:

* integration version and Home Assistant version;
* gateway type, Base ID, connection type and whether it is wired or wireless;
* device address and device EEP;
* sender address and sender EEP;
* whether the sender is taught into the actuator;
* one incoming and, if available, one outgoing raw telegram;
* the relevant log lines with `eltako` logging enabled;
* whether another EnOcean integration accesses the same adapter.

This distinguishes configuration, teach-in, wiring, gateway-range, decoding and
software defects without guessing from the user interface symptom alone.
