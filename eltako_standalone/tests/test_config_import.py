"""Tests: importing configurations (.eodm of the EnOcean Device Manager / PCT14 export / yaml)."""

import asyncio
import os

from eltako_standalone.runtime import EltakoRuntime

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples")
EXAMPLE_EODM = os.path.join(EXAMPLES, "demo.eodm")
EXAMPLE_PCT14 = os.path.join(EXAMPLES, "demo_pct14_export.xml")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _example_content() -> str:
    return _read(EXAMPLE_EODM)


def _pct14_content() -> str:
    return _read(EXAMPLE_PCT14)


def _anonymized_pct14_v6_content() -> str:
    """A small PCT14 v6 export used for parser tests, not copied from an installation."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<exchange version="6.0">
  <rootdevice>
    <name>FAM14</name>
    <description>Test installation</description>
    <rootdevicedata>
      <baseid>
        <baseid_byte_0>255</baseid_byte_0>
        <baseid_byte_1>171</baseid_byte_1>
        <baseid_byte_2>18</baseid_byte_2>
        <baseid_byte_3>52</baseid_byte_3>
      </baseid>
    </rootdevicedata>
  </rootdevice>
  <devices>
    <device>
      <name>FSR14-4x</name>
      <description>Test lighting</description>
      <header>
        <address>42</address>
        <addressrange>2</addressrange>
      </header>
      <channels>
        <channel channelnumber="1" description="Desk"/>
        <channel channelnumber="2" description="Hall"/>
      </channels>
    </device>
  </devices>
</exchange>
"""


def _anonymized_pct14_climate_content() -> str:
    """PCT14 shape with two climate actors sharing one taught-in room sensor."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<exchange version="6.0">
  <rootdevice><name>FAM14</name><description>Climate test bus</description>
    <rootdevicedata><baseid><baseid_byte_0>255</baseid_byte_0>
      <baseid_byte_1>170</baseid_byte_1><baseid_byte_2>16</baseid_byte_2>
      <baseid_byte_3>0</baseid_byte_3></baseid></rootdevicedata>
  </rootdevice>
  <devices>
    <device><name>FHK14</name><description>Room A</description>
      <header><address>12</address><addressrange>1</addressrange></header>
      <channels><channel channelnumber="1" description="Heating"/></channels>
      <data><rangeofid><entry><entry_id>1351224705</entry_id>
        <entry_function>67</entry_function><entry_channel>1</entry_channel></entry></rangeofid></data>
    </device>
    <device><name>FHK14</name><description>Room B</description>
      <header><address>13</address><addressrange>1</addressrange></header>
      <channels><channel channelnumber="1" description="Heating"/></channels>
      <data><rangeofid><entry><entry_id>1351224705</entry_id>
        <entry_function>67</entry_function><entry_channel>1</entry_channel></entry></rangeofid></data>
    </device>
    <device><name>FFT65B</name><description>Shared room sensor</description>
      <header><address>90</address><addressrange>1</addressrange></header>
    </device>
  </devices>
</exchange>
"""


def _pct14_sender_id(address: str) -> int:
    """Encode an anonymized external sender as the little-endian PCT14 integer."""
    return int.from_bytes(bytes.fromhex(address.replace("-", "")), "little")


def _large_anonymized_pct14_export(base_id: str, first_address: int,
                                   climate_count: int, relay_count: int,
                                   sensor_count: int, sender_prefix: str) -> str:
    """Build a complete, anonymized PCT14 bus without copying an installation export."""
    devices = []
    address = first_address
    sensors = [
        f"{sender_prefix}-{index:02X}-01-{index:02X}"
        for index in range(1, sensor_count + 1)
    ]

    for index in range(climate_count):
        room = f"Room {sender_prefix} {index + 1}"
        sensor_id = sensors[index]
        devices.append(f"""
    <device><name>FHK14</name><description>{room}</description>
      <header><address>{address}</address><addressrange>1</addressrange></header>
      <channels><channel channelnumber="1" description="Heating"/></channels>
      <data><rangeofid><entry><entry_id>{_pct14_sender_id(sensor_id)}</entry_id>
        <entry_function>67</entry_function><entry_channel>1</entry_channel></entry></rangeofid></data>
    </device>""")
        address += 1

    for index in range(relay_count):
        devices.append(f"""
    <device><name>FSR14-4x</name><description>Relay {sender_prefix} {index + 1}</description>
      <header><address>{address}</address><addressrange>1</addressrange></header>
      <channels><channel channelnumber="1" description="Output"/></channels>
      <data><rangeofid></rangeofid></data>
    </device>""")
        address += 1

    # Additional taught-in room sensors deliberately include a shared sensor.  This verifies
    # that the importer deduplicates sensor devices without losing actor relationships.
    for index, sensor_id in enumerate(sensors[climate_count:], start=climate_count):
        target = devices[index % len(devices)]
        entry = f"<entry><entry_id>{_pct14_sender_id(sensor_id)}</entry_id>"
        entry += "<entry_function>67</entry_function><entry_channel>1</entry_channel></entry>"
        devices[index % len(devices)] = target.replace(
            "</rangeofid></data>", f"{entry}</rangeofid></data>")

    base_bytes = [int(part, 16) for part in base_id.split("-")]
    base_xml = "".join(f"<baseid_byte_{index}>{value}</baseid_byte_{index}>"
                        for index, value in enumerate(base_bytes))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<exchange version="6.0"><rootdevice><name>FAM14</name>
  <description>Anonymous bus {sender_prefix}</description>
  <rootdevicedata><baseid>{base_xml}</baseid></rootdevicedata>
</rootdevice><devices>{''.join(devices)}
</devices></exchange>"""


def _large_anonymized_wireless_export() -> str:
    """Three wireless gateways with 20 decentralized devices and 40 sensors."""
    import yaml

    gateways = []
    for gateway_index in range(3):
        devices = {"binary_sensor": [], "sensor": []}
        for device_index in range(20):
            if device_index % 3 == gateway_index:
                address = f"FE-A{gateway_index + 1}-{device_index + 1:02X}-01"
                devices["binary_sensor"].append({
                    "id": address, "eep": "F6-02-01",
                    "name": f"Anonymous decentralized device {device_index + 1}",
                })
        for sensor_index in range(40):
            if sensor_index % 3 == gateway_index:
                address = f"81-{gateway_index + 1:02X}-{sensor_index + 1:02X}-10"
                devices["sensor"].append({
                    "id": address, "eep": "A5-04-02",
                    "name": f"Anonymous sensor {sensor_index + 1}",
                })
        gateways.append({
            "id": gateway_index + 3,
            "device_type": "esp3",
            "base_id": f"FF-B{gateway_index + 1:02X}-10-00",
            "name": f"Anonymous radio gateway {gateway_index + 1}",
            "simulated": True,
            "devices": devices,
        })
    return yaml.safe_dump({"eltako": {"gateway": gateways}}, sort_keys=False)


def test_parse_demo_eodm():
    from custom_components.eltako.config.config_import import parse_eodm, eodm_to_config

    data = parse_eodm(_example_content())
    gateways, warnings = eodm_to_config(data)

    by_type = {gateway["device_type"]: gateway for gateway in gateways}
    assert "fam14" in by_type

    fam14 = by_type["fam14"]
    assert fam14["base_id"] == "FF-CD-60-80"

    lights = fam14["devices"]["light"]
    fmz14 = next(device for device in lights if device["id"] == "00-00-00-01")
    assert fmz14["eep"] == "M5-38-08"
    # sender of a bus gateway: 00-00-B0-00 offset + last byte
    assert fmz14["sender"]["id"] == "00-00-B0-01"
    assert fmz14["sender"]["eep"] == "A5-38-08"

    covers = fam14["devices"]["cover"]
    assert any(device.get("time_closes") == 25 for device in covers)

    # wireless buttons keep their external id
    all_binary = [device for gateway in gateways
                  for device in gateway["devices"].get("binary_sensor", [])]
    assert any(device["id"] == "FE-DB-0A-1B" for device in all_binary)


def test_export_includes_persisted_unknown_devices():
    """Unknown metadata must be present in the YAML backup even when added after startup."""
    import yaml

    from custom_components.eltako.config.config_import import async_export
    from custom_components.eltako.const import DATA_ELTAKO, DATA_UNKNOWN_DEVICES, ELTAKO_CONFIG

    class Hass:
        data = {DATA_ELTAKO: {
            ELTAKO_CONFIG: {"general_settings": {}},
            DATA_UNKNOWN_DEVICES: [{"id": "FF-AA-80-01", "eep": "A5-04-02", "platform": "sensor"}],
        }}

    exported = asyncio.run(async_export(Hass()))
    config = yaml.safe_load(exported)
    assert config["eltako"]["unknown"] == [{
        "id": "FF-AA-80-01", "eep": "A5-04-02", "platform": "sensor"}]


def test_parse_pct14_export():
    """A PCT14 export becomes the FAM14 bus with its actuators and its taught-in senders."""
    from custom_components.eltako.config.config_import import parse_import

    gateways, warnings, detected = parse_import(_pct14_content())
    assert detected == "pct14"
    assert len(gateways) == 1

    fam14 = gateways[0]
    assert fam14["device_type"] == "fam14"
    assert fam14["base_id"] == "FF-A2-24-00"        # <baseid> of the <rootdevice>
    assert fam14["name"] == "Test Bus 1"            # <description> of the <rootdevice>

    # one device per channel, named after the descriptions the user typed into PCT14
    lights = {device["id"]: device for device in fam14["devices"]["light"]}
    assert lights["00-00-00-04"]["name"] == "FSR14-4x - Light Kitchen - Light 4"
    assert lights["00-00-00-04"]["eep"] == "M5-38-08"
    # sender of a bus device: offset of the local senders + its bus address
    assert lights["00-00-00-04"]["sender"] == {"id": "00-00-B0-04", "eep": "A5-38-08"}
    # the FMZ14 is switched with a rocker switch, not with a dimmer value
    assert lights["00-00-00-0A"]["sender"]["eep"] == "F6-02-01"

    # channels without their own description keep their number, so no two devices are alike
    covers = {device["id"]: device for device in fam14["devices"]["cover"]}
    assert covers["00-00-00-06"]["name"] == "FSB14 - 00-00-00-06 (1/2)"
    assert covers["00-00-00-06"]["device_class"] == "shutter"
    assert covers["00-00-00-06"]["time_closes"] == 25

    climate = {device["id"]: device for device in fam14["devices"]["climate"]}
    assert climate["00-00-00-08"]["name"] == "FAE14SSR - Heater 1 (1/2)"
    assert climate["00-00-00-08"]["min_target_temperature"] == 16

    # the senders taught into the actuators: wireless pushbuttons and FTS14EM inputs
    binary = {device["id"]: device for device in fam14["devices"]["binary_sensor"]}
    assert binary["FE-DB-DA-04"] == {"id": "FE-DB-DA-04", "eep": "F6-02-01",
                                     "name": "Button FE-DB-DA-04"}
    assert binary["00-00-10-10"]["name"] == "FTS14EM input 00-00-10-10"
    # ... and the sensors whose EEP the key function of the teach-in reveals
    sensors = {device["id"]: device for device in fam14["devices"]["sensor"]}
    assert sensors["FF-E2-35-92"]["eep"] == "A5-10-12"

    # the virtual senders of home assistant itself (00-00-B*) are no devices
    assert not any(address.startswith("00-00-B") for address in binary)
    assert not any(address.startswith("00-00-B") for address in sensors)

    # an address can only be one device: a taught-in sender which is a bus position of the
    # export (an actuator used for a central function) is not imported a second time
    per_address: dict[str, list[str]] = {}
    for platform, devices in fam14["devices"].items():
        for device in devices:
            per_address.setdefault(device["id"], []).append(platform)
    assert not [address for address, platforms in per_address.items() if len(platforms) > 1]

    # the FGW14 of the same rack is no second gateway of this import
    assert any("FGW14" in warning for warning in warnings)


def test_pct14_climate_relationships_are_resolved_by_backend():
    """The PCT14 taught-in temperature sender becomes a HA room-sensor link.

    The same radio sensor is intentionally taught into two actors.  It must be imported
    once and referenced by both climate configurations; the frontend does not participate
    in this conversion.
    """
    from custom_components.eltako.config.config_import import (
        _resolve_pct14_relationships, parse_import,
    )

    gateways, warnings, detected = parse_import(_anonymized_pct14_climate_content())
    assert detected == "pct14"
    _resolve_pct14_relationships(gateways[0], 7, warnings)

    climates = gateways[0]["devices"]["climate"]
    assert [device["room_sensor"] for device in climates] == [
        "sensor.eltako_81_0d_8a_50_temperature",
        "sensor.eltako_81_0d_8a_50_temperature",
    ]
    assert all("_eltako_pct14_room_sensor_address" not in device for device in climates)
    assert not any("could not be linked" in warning for warning in warnings)


def test_large_project_keeps_two_buses_gateways_devices_and_links_separate():
    """Stress the backend importer with a complete anonymized multi-gateway project.

    The project contains five gateways on two different buses, 35 local bus devices, twenty
    decentralized devices and fifty sensors.  The assertions deliberately check counts and
    ownership instead of only a successful parse: a relation accidentally resolved against a
    sensor of the other bus would otherwise look valid.
    """
    from custom_components.eltako.config.config_import import (
        _pct14_sensor_entity_id, _resolve_pct14_relationships, parse_import,
    )

    bus_exports = [
        _large_anonymized_pct14_export("FF-A1-10-00", 1, 3, 14, 5, "C1"),
        _large_anonymized_pct14_export("FF-A2-20-00", 1, 2, 16, 5, "C2"),
    ]
    bus_gateways = []
    for gateway_id, content in enumerate(bus_exports, start=1):
        gateways, warnings, detected = parse_import(content)
        assert detected == "pct14"
        assert len(gateways) == 1
        _resolve_pct14_relationships(gateways[0], gateway_id, warnings)
        bus_gateways.extend(gateways)

    wireless_gateways, warnings, detected = parse_import(_large_anonymized_wireless_export())
    assert detected == "yaml"
    assert not warnings

    all_gateways = bus_gateways + wireless_gateways
    assert len(all_gateways) == 5
    assert {gateway["base_id"] for gateway in bus_gateways} == {
        "FF-A1-10-00", "FF-A2-20-00",
    }

    bus_device_count = sum(
        len(gateway["devices"].get(platform, []))
        for gateway in bus_gateways
        for platform in ("climate", "light")
    )
    assert bus_device_count == 35
    assert sum(len(gateway["devices"].get("binary_sensor", []))
               for gateway in wireless_gateways) == 20
    assert sum(len(gateway["devices"].get("sensor", []))
               for gateway in bus_gateways + wireless_gateways) == 50

    # Every imported climate link points to a sensor from the same PCT14 export.  Five
    # links are present and the generated sensor identities remain bus-local.
    linked = []
    for gateway_id, gateway in enumerate(bus_gateways, start=1):
        sensor_ids = {
            device["id"].upper() for device in gateway["devices"].get("sensor", [])
        }
        expected_room_sensors = {
            _pct14_sensor_entity_id(gateway_id, sensor_id) for sensor_id in sensor_ids
        }
        for climate in gateway["devices"].get("climate", []):
            assert climate["room_sensor"].startswith("sensor.")
            linked.append(climate["room_sensor"])
            assert climate["room_sensor"] in expected_room_sensors
    assert len(linked) == 5


def test_parse_anonymized_pct14_v6_export():
    """PCT14 version 6 keeps the same relevant structure and imports each channel."""
    from custom_components.eltako.config.config_import import parse_import

    gateways, warnings, detected = parse_import(_anonymized_pct14_v6_content())

    assert detected == "pct14"
    assert not warnings
    assert gateways[0]["base_id"] == "FF-AB-12-34"
    assert gateways[0]["name"] == "Test installation"
    lights = gateways[0]["devices"]["light"]
    assert [device["id"] for device in lights] == ["00-00-00-2A", "00-00-00-2B"]
    assert [device["name"] for device in lights] == [
        "FSR14-4x - Test lighting - Desk",
        "FSR14-4x - Test lighting - Hall",
    ]


def test_pct14_detection_and_broken_xml():
    import voluptuous as vol
    from custom_components.eltako.config.config_import import is_pct14, parse_import

    assert is_pct14(_pct14_content())
    assert not is_pct14(_example_content())

    try:
        parse_import("<exchange><rootdevice></exchange>")
    except vol.Invalid as e:
        assert "xml" in str(e).lower()
    else:
        raise AssertionError("a broken PCT14 export must be reported as an invalid file")

    try:
        parse_import("<exchange version='5.0'><rootdevice/></exchange>")
    except vol.Invalid as e:
        assert "FAM14" not in str(e) or "rootdevice" in str(e)


def test_apply_pct14_import_creates_entities(empty_config_dir):
    async def scenario():
        runtime = EltakoRuntime(empty_config_dir)
        await runtime.async_start()

        from custom_components.eltako.config.config_import import async_import
        from eltako_standalone.entity_api import list_entities

        result = await async_import(runtime.hass, _pct14_content(), dry_run=False,
                                    gateway_overrides={"auto_reconnect": False})
        assert result["created_gateways"] == 1
        assert result["created_devices"] >= 20
        await runtime.hass.async_block_till_done()

        entities = {entity["entity_id"] for entity in list_entities(runtime.hass)}
        for domain in ("light.", "cover.", "climate.", "binary_sensor.", "sensor."):
            assert any(entity.startswith(domain) for entity in entities), domain

        # importing the same export again changes nothing
        again = await async_import(runtime.hass, _pct14_content(), dry_run=False,
                                   gateway_overrides={"auto_reconnect": False})
        assert again["created_gateways"] == 0
        assert again["created_devices"] == 0
        assert again["skipped_devices"] == result["created_devices"]

        await runtime.async_stop()
    asyncio.run(scenario())


def test_yaml_import_parsing():
    from custom_components.eltako.config.config_import import parse_import

    content = """
eltako:
  gateway:
  - id: 7
    device_type: fgw14usb
    base_id: FF-AA-80-00
    serial_path: /dev/ttyUSB7
    devices:
      light:
      - id: 00-00-00-01
        eep: M5-38-08
        sender: {id: 00-00-B0-01, eep: A5-38-08}
"""
    gateways, warnings, detected = parse_import(content)
    assert detected == "yaml"
    assert gateways[0]["serial_path"] == "/dev/ttyUSB7"
    assert len(gateways[0]["devices"]["light"]) == 1


def test_apply_import_creates_entities_and_is_idempotent(empty_config_dir):
    async def scenario():
        runtime = EltakoRuntime(empty_config_dir)
        await runtime.async_start()

        from custom_components.eltako.config.config_import import async_import
        from eltako_standalone.entity_api import list_entities

        content = _example_content()
        result = await async_import(runtime.hass, content, dry_run=False,
                                    gateway_overrides={"auto_reconnect": False})
        # ALL gateways of the file are imported - including the FGW14-USB which sits on
        # the same bus as the FAM14 (same base id). Several gateways on one bus are a
        # supported setup, commands are idempotent.
        assert result["created_gateways"] == 4
        assert result["skipped_gateways"] == 0
        assert result["created_devices"] >= 10
        await runtime.hass.async_block_till_done()

        entities = {entity["entity_id"] for entity in list_entities(runtime.hass)}
        assert any(entity.startswith("cover.") for entity in entities)
        assert any(entity.startswith("light.") for entity in entities)

        # importing the same file again must not duplicate anything: all gateways are
        # recognized (type + base id + name) and every device already exists
        again = await async_import(runtime.hass, content, dry_run=False,
                                   gateway_overrides={"auto_reconnect": False})
        assert again["created_gateways"] == 0
        assert again["created_devices"] == 0
        assert again["skipped_gateways"] == result["created_gateways"]
        assert again["skipped_devices"] == result["created_devices"]

        await runtime.async_stop()
    asyncio.run(scenario())


def test_reimport_merges_new_devices_onto_the_existing_gateway(empty_config_dir):
    """An extended file adds exactly the new parts - nothing is lost, nothing duplicated."""
    async def scenario():
        runtime = EltakoRuntime(empty_config_dir)
        await runtime.async_start()

        from custom_components.eltako.config.config_import import async_import

        first = """
eltako:
  gateway:
  - id: 1
    device_type: fgw14usb
    base_id: FF-AA-80-00
    name: Bus
    serial_path: /dev/ttyUSB9
    devices:
      light:
      - id: 00-00-00-01
        eep: M5-38-08
        sender: {id: 00-00-B0-01, eep: A5-38-08}
"""
        extended = first + """
      - id: 00-00-00-02
        eep: M5-38-08
        sender: {id: 00-00-B0-02, eep: A5-38-08}
"""
        result = await async_import(runtime.hass, first, dry_run=False,
                                    gateway_overrides={"auto_reconnect": False})
        assert result["created_gateways"] == 1
        assert result["created_devices"] == 1

        merged = await async_import(runtime.hass, extended, dry_run=False,
                                    gateway_overrides={"auto_reconnect": False})
        assert merged["created_gateways"] == 0
        assert merged["skipped_gateways"] == 1
        assert merged["created_devices"] == 1       # only the new light
        assert merged["skipped_devices"] == 1       # the existing one is untouched

        await runtime.async_stop()
    asyncio.run(scenario())


def test_dry_run_reports_plan(empty_config_dir):
    async def scenario():
        runtime = EltakoRuntime(empty_config_dir)
        await runtime.async_start()

        from custom_components.eltako.config.config_import import async_import

        preview = await async_import(runtime.hass, _example_content(), dry_run=True)
        assert preview["dry_run"] is True
        assert preview["format"] == "eodm"
        assert len(preview["gateways"]) >= 2
        assert sum(gateway["device_count"] for gateway in preview["gateways"]) >= 10

        await runtime.async_stop()
    asyncio.run(scenario())


def test_test_runner_suites():
    from eltako_standalone.test_runner import get_suites

    suites = {suite["id"]: suite for suite in get_suites()}
    assert suites["integration"]["available"]
    assert suites["standalone"]["available"]
    assert "device-manager" in suites
