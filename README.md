[![Generic badge](https://img.shields.io/badge/HACS-Custom-3498db.svg)](https://github.com/hacs/integration)
[![Generic badge](https://img.shields.io/badge/Version-2.2.0-3498db.svg)](changes.md)
[![Generic badge](https://img.shields.io/github/commit-activity/y/grimmpp/home-assistant-eltako.svg?style=flat&color=3498db)](https://github.com/grimmpp/home-assistant-eltako/commits/main)
[![Generic badge](https://img.shields.io/badge/Community_Forum-ELTAKO_Integration_Debugging-3498db.svg)](https://community.home-assistant.io/t/eltako-baureihe-14-rs485-enocean-debugging/49712)
[![Generic badge](https://img.shields.io/badge/License-MIT-3498db.svg)](LICENSE)
[![Generic badge](https://img.shields.io/badge/SUPPORT_THIS_PROJECT-PayPal.me-27ae60.svg)](https://paypal.me/grimmpp)

# ELTAKO Bus Integration (RS485 &ndash; EnOcean) for Home Assistant

**Brings the ELTAKO Series 14 (RS485 bus) and EnOcean wireless devices into Home Assistant** &ndash; lights,
switches, covers, heating, meters and sensors as native Home Assistant entities, plus everything you need
to set them up and to find out why something does not work.

The integration is not limited to ELTAKO hardware: it speaks the **EnOcean standard**, ELTAKO devices are
just the ones named as examples throughout the documentation.

* **Nothing to enter, nothing to write.** Install it, add the integration &ndash; that is the whole setup. It
  looks for your gateways itself (serial ports and mDNS) and reads the RS485 bus, and the **ELTAKO** panel
  is in the sidebar, where gateways, devices and settings are configured graphically. Whatever is not
  detected is added there with a form, or in `configuration.yaml` for those who prefer files &ndash; the yaml
  still works and still wins, it is just not required for anything anymore. See
  [plug & play](docs/plug-and-play/readme.md).
* **See what is on the bus.** Live view of every telegram, statistics per EnOcean address, a passive list of
  all bus members, an active bus scan which reads the memory of every actuator, and
  [functional tests](docs/device-tests/readme.md)
  against the real hardware.
* **One panel, no extra package.** The [web ui](docs/web-ui/readme.md)
  is part of the integration &ndash; no add-on, no build step, no second installation to keep up to date.

New in this version: see the [change log](changes.md).

---

# Quick start

**1. Install the repository via HACS.** This integration is not part of the Home Assistant core
repositories, so [HACS](https://hacs.xyz/) is needed to install it. Click the button to open it directly in
your Home Assistant:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=grimmpp&repository=home-assistant-eltako&category=integration)

*Alternatives:* enter the url of this repository as a
[custom repository](https://hacs.xyz/docs/faq/custom_repositories/) in HACS, or install it by hand &ndash; clone
the repository and run `./install_custom_component_eltako.sh`, which copies `custom_components/eltako` into
your Home Assistant configuration. See
[installing a specific version or branch](docs/install-specific-version-or-branch.md) - which also
covers **beta versions and release candidates**: those are published as github pre-releases, HACS
only offers them when *show beta versions* is switched on, and the web ui marks them as what they
are on every page.

**2. Add the integration.** *Settings &rarr; Devices & services &rarr; Add integration &rarr; ELTAKO*. **Nothing is
asked and nothing has to be entered**: no gateway, no serial port, no `configuration.yaml`, no restart &ndash;
the dialog is over the moment you picked ELTAKO, there is not even an option to choose. The integration then looks for the hardware itself: every
free serial port is probed (FAM14, FGW14-USB, FAM-USB, USB300 &hellip;) and LAN gateways which announce
themselves via mDNS are picked up. Every gateway which is identified beyond doubt is set up on its own.

What you get is an entry called **ELTAKO Core** &ndash; the base component, holding no hardware: it is what
makes Home Assistant load the integration, and with it come the web ui, its websocket api and the
automatic detection. Every gateway found gets its own entry next to it; those are the hardware.

> This step is not optional, and it is not this integration being demanding: Home Assistant loads a custom
> integration only when it has a config entry or when its domain is in `configuration.yaml`. Until then none
> of its code runs, so nothing can put a panel into the sidebar. If you prefer files, a single line
> `eltako:` in your `configuration.yaml` does the same job &ndash; everything else is configured in the web ui
> either way.

**3. Open the ELTAKO panel.** It is in the sidebar right away (for administrators), and Home Assistant opens
it for you once, right after the installation &ndash; the web ui is part of the integration and **on by
default**. The overview page draws the running detection live. Everything from here on happens there. The
sidebar entry can be hidden later (*Settings &rarr; Web UI &rarr; Show in sidebar*, or on the integration page
under *Configure*); the panel then stays reachable under `/eltako`.

**A gateway which was not detected** &ndash; an FGW14-USB cannot be told apart from any other serial adapter, and
a LAN gateway which does not announce itself cannot be found at all &ndash; is added with **"+ add gateway"** on
the overview page: type, serial port or host, done. The ports of a scan are offered as suggestions. See
[gateways](docs/gateways/readme.md) and
[how to use gateways](docs/gateway_usage/readme.md).

**4. Add your devices** on the *Devices* page. Whichever way fits your setup:

| Way | Good for |
| --- | --- |
| [**Plug & play**](docs/plug-and-play/readme.md) | Series 14 racks: the bus is read and every device which can be identified beyond doubt is added. Everything ambiguous is listed with its reason instead of being guessed. Switch it on with one click on the overview page. |
| **By hand** | The device form with the device catalog as a template &ndash; selecting *FSR14_4x* prefills EEP, sender EEP and the PCT14 teach-in position. |
| **Import** | An `.eodm` project of the [EnOcean Device Manager](https://github.com/grimmpp/enocean-device-manager), an **ELTAKO PCT14 export (.xml)** or an existing `eltako:` yaml &ndash; with a preview before anything is applied. |

**5. Teach in the senders.** Actuators only obey a sender they know. The web ui has
*check & teach in HA senders* per FAM14, and there are
[teach-in buttons](docs/teach_in_buttons/readme.md)
per device for everything which is not on a bus.

That is the whole setup. Devices created this way can be edited and deleted again, in the web ui as well as
in the Home Assistant device page.

<details>
<summary><b>Prefer configuration files?</b> Everything can still be written in <code>configuration.yaml</code></summary>

Nothing was taken away: gateways, devices and the general settings can be declared in
`configuration.yaml` as before, and a device declared there always wins over the web ui &ndash; it cannot be
edited or deleted there, because the next reload would bring it back. Remove it from the yaml instead.

See [the configuration explained](docs/update_home_assistant_configuration.md)
and the example [`ha.yaml`](ha.yaml), which is
verified by a unit test and therefore never outdated. To generate it from your installation, use the
[EnOcean Device Manager](https://github.com/grimmpp/enocean-device-manager).

The web ui itself is switched off there as well, if it is not wanted:

```yaml
eltako:
  general_settings:
    enable_frontend: False
```

</details>

---

# The web ui

Own panel in the sidebar, part of the integration. Every page has its own url and can be bookmarked
(e.g. `/eltako#/telegrams`). Full description: [docs/web-ui](docs/web-ui/readme.md).

It comes in **two views**, switched at the right end of the navigation bar &ndash; the same installation,
once without and once with everything.

**Simple** &ndash; your devices as cards, grouped by room: state, switch, rename, remove. The
*Initial Setup* guide at the top says what a fresh installation needs, and ticks off what is done.
No EEPs, no bus positions, no base ids.

[![The simple view: devices as cards, grouped by room](docs/web-ui/img/simple-view.png)](docs/web-ui/img/simple-view.png)

**Expert** &ndash; everything the panel can do: gateways, the hierarchical bus view with the memory of
every actuator, live telegrams, statistics, device tests, simulation and all settings.

[![The expert view: the device page with the bus hierarchy and the taught-in senders](docs/web-ui/img/expert-view.png)](docs/web-ui/img/expert-view.png)

The pages of the panel:

| Page | What it is for |
| --- | --- |
| **Overview** | One tile per gateway (type, protocol, base id, connection, serial path) with add / edit / remove, counters for devices, entities and telegram rate, the plug & play run with its report, and the usb/serial port scan. |
| **HA Entities** | Use the devices &ndash; switch, dim, move covers, adjust temperatures. |
| **Devices** | All configured devices of all gateways with their source (yaml / web ui), the hierarchical view of the bus incl. the passively detected bus members, the active bus scan with the memory read-out, and add/edit/remove. |
| **Live telegrams** | Live stream of every telegram: time, direction, gateway, address, device name, entity ids, EEP, raw data and decoded values. Filterable, pausable, exportable, and telegrams can be sent from here. |
| **Statistics** | One row per EnOcean address: telegram counters, intervals, first/last seen, message types, entity ids, current state and the last decoded values. |
| **Tests** | [Functional tests](docs/device-tests/readme.md) against the real hardware: configuration check, teach-in test, burst test, cover travel times. |
| **Simulation** | [Gateways and devices without hardware](docs/simulation/readme.md): a simulated FAM14, USB300 or LAN gateway with virtual lights, covers, heating and sensors &ndash; define the values they report, trigger their telegrams, let them send periodically and announce their profile. |
| **Settings** | The general settings of the integration, editable at runtime. Values changed here override `configuration.yaml`, every override shows its origin and can be reset. |
| **Help** | Documentation, tutorials and every supported device, EEP, gateway and platform &ndash; compiled by the backend, so the lists always match the version you run. |
| **About** | Version, Home Assistant version, gateways, devices/entities, feature list and dependencies. |

---

# Supported gateways

Detected automatically where that is possible, and added on the overview page of the web ui where it is
not &ndash; no gateway has to be declared anywhere. Several of them can be used in parallel, also on the same
bus, and they can act as repeaters. See
[docs/gateways](docs/gateways/readme.md),
[how to use gateways](docs/gateway_usage/readme.md)
and [multiple gateway support](docs/multiple-gateway-support/readme.md).

| Gateway | Connection | Library |
| --- | --- | --- |
| **ELTAKO FAM14**, **ELTAKO FGW14-USB** | ESP2, RS485 bus, 57600 baud | [eltako14bus](https://github.com/grimmpp/eltako14bus) |
| **ELTAKO FAM-USB** | ESP2, 9600 baud | [eltako14bus](https://github.com/grimmpp/eltako14bus) |
| **EnOcean USB300** | ESP3 (ESP2 feature set), 57600 baud | native ESP3 transport in `eltako14bus` |
| [**PioTek FAM-USB 515**](https://www.piotek.de/PioTek-FAM-USB-515) | ESP3 (ESP2 feature set), 57600 baud | native ESP3 transport in `eltako14bus` |
| **PioTek MGW LAN** | ESP3 via TCP/LAN, port 5100 | native ESP3 transport in `eltako14bus` |
| [**EUL &ndash; EnOcean USB/WLAN light (TCM515)**](https://busware.de/tiki-index.php?page=EUL) | ESP3 via USB or Wifi, very large range | needs to be flashed with the provided software, detected by [eo_man](https://github.com/grimmpp/enocean-device-manager) |

---

# Supported devices and EEPs

<!-- generated: supported devices and eeps - do not edit, run generate_docs.py -->

**242 device types** and **79 EnOcean Equipment Profiles** are supported, **70** of them can become a Home Assistant entity. The lists below are generated from the code, so they describe exactly this version &ndash; the **Help** page of the web ui shows the same for the version you run.

| Platform | What it covers | EEP of the device | Sender EEP (what Home Assistant sends) |
| --- | --- | --- | --- |
| **binary sensor** | Contacts, rocker switches, occupancy and water sensors - everything with a state of on/off. | `A5-07-01`, `A5-07-02`, `A5-07-03`, `A5-08-01`, `A5-14-01`, `A5-14-03`, `A5-14-05`, `A5-14-07`, `A5-14-08`, `A5-14-09`, `A5-14-0A`, `A5-30-01`, `A5-30-03`, `D5-00-01`, `F6-01-01`, `F6-02-01`, `F6-02-02`, `F6-05-01`, `F6-05-02`, `F6-10-00` | &ndash; |
| **[climate](docs/heating-and-cooling/readme.md)** | Heating and cooling: room thermostats and the actuators they control. | `A5-10-06` | `A5-10-06`, `F6-02-01`, `F6-02-02` |
| **[cover](docs/relays-and-switches/readme.md)** | Blinds and shutters incl. travel times and tilt. | `G5-3F-7F` | `H5-3F-7F` |
| **fan** | Ventilation fans with on/off or percentage speed control. | `A5-38-08`, `M5-38-08` | `A5-38-08` |
| **[light](docs/lights-tutorial/readme.md)** | Switchable and dimmable lights. | `A5-38-08`, `H7-3F-7F`, `M5-38-08` | `A5-38-08`, `F6-02-01`, `F6-02-02`, `H7-3F-7F` |
| **sensor** | Measured values: temperature, humidity, brightness, air quality, meter readings, weather. | `A5-02-01`, `A5-02-02`, `A5-02-03`, `A5-02-04`, `A5-02-05`, `A5-02-06`, `A5-02-07`, `A5-02-08`, `A5-02-09`, `A5-02-0A`, `A5-02-0B`, `A5-02-10`, `A5-02-11`, `A5-02-12`, `A5-02-13`, `A5-02-14`, `A5-02-15`, `A5-02-16`, `A5-02-17`, `A5-02-18`, `A5-02-19`, `A5-02-1A`, `A5-02-1B`, `A5-02-20`, `A5-02-30`, `A5-04-01`, `A5-04-02`, `A5-04-03`, `A5-06-01`, `A5-06-02`, `A5-06-03`, `A5-07-01`, `A5-07-02`, `A5-07-03`, `A5-08-01`, `A5-09-04`, `A5-09-05`, `A5-09-0C`, `A5-10-03`, `A5-10-06`, `A5-10-12`, `A5-12-01`, `A5-12-02`, `A5-12-03`, `A5-13-01`, `A5-14-01`, `A5-14-03`, `A5-14-05`, `A5-14-07`, `A5-14-08`, `A5-14-09`, `A5-14-0A`, `A5-20-04`, `F6-10-00` | &ndash; |
| **[switch](docs/relays-and-switches/readme.md)** | Relays and everything else which is switched on and off. | `D2-01-0D`, `D2-01-0E`, `D2-01-0F`, `D2-01-12`, `F6-02-01`, `F6-02-02`, `M5-38-08` | `A5-38-08`, `D2-01-0D`, `D2-01-0E`, `D2-01-0F`, `D2-01-12`, `F6-02-01`, `F6-02-02` |

<details>
<summary><b>All 242 devices</b> &ndash; the hardware types the integration knows by name</summary>

| Device | Brand | What it is | Connection | Addresses | Platform | EEP | Sender EEP |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **A5-14 sensor** | ELTAKO | Contact and supply voltage sensor | wireless | 1 | binary_sensor | `A5-14-01`, `A5-14-03`, `A5-14-05`, `A5-14-07`, `A5-14-08` | &ndash; |
| **DSZ14DRS** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **DSZ14WDRS** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **F1FT65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **F1T55E** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **F1T65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **F2FT65** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2FT65B** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2FZT65B** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2L14** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **F2T55E** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2T55EB** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2T65** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2T65B** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2ZT55E** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F2ZT65** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F3Z14D** | ELTAKO | Electricity/Gas/Water Meter | RS485 bus | 3 | sensor | `A5-12-01`, `A5-12-02`, `A5-12-03` | &ndash; |
| **F4FT65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4FT65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4HK14** | ELTAKO | Heating/Cooling (4 channels) | RS485 bus | 4 | climate | `A5-10-06` | `A5-10-06` |
| **F4PT** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4PT55** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4SR14-LED** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **F4SR14_LED** | ELTAKO | Relay for LED (4 channels) | RS485 bus | 4 | light | `M5-38-08` | `A5-38-08` |
| **F4T55B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4T55E** | ELTAKO | Wireless 4-way pushbutton (E-Design55) | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F4T55EB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4T65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F4T65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **F6T55B** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **F6T65B** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **FABH130** | ELTAKO | Occupancy sensor | wireless | 1 | binary_sensor | `A5-07-01` | &ndash; |
| **FABH65S** | ELTAKO | Light, temperature and occupancy sensor | wireless | 1 | sensor | `A5-08-01` | &ndash; |
| **FAE14** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FAE14LPR** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FAE14SSR** | ELTAKO | Heating/Cooling | RS485 bus | 2 | climate | `A5-10-06` | `A5-10-06` |
| **FAH65S** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-06-01` | &ndash; |
| **FB55B** | ELTAKO | Temperature sensor | wireless | 1 | sensor, binary_sensor | `A5-07-01`, `A5-08-01` | &ndash; |
| **FB55EB** | ELTAKO | Occupancy sensor | wireless | 1 | binary_sensor | `A5-07-01` | &ndash; |
| **FB65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor, binary_sensor | `A5-07-01`, `A5-08-01` | &ndash; |
| **FBH55SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor, binary_sensor | `A5-04-03`, `A5-07-01`, `A5-08-01` | &ndash; |
| **FBH65** | ELTAKO | Light, temperature and occupancy sensor | wireless | 1 | sensor | `A5-08-01` | &ndash; |
| **FBH65S** | ELTAKO | Light, temperature and occupancy sensor | wireless | 1 | sensor | `A5-08-01` | &ndash; |
| **FBH65SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor, binary_sensor | `A5-04-03`, `A5-07-01`, `A5-08-01` | &ndash; |
| **FBH65TF** | ELTAKO | Light, temperature and occupancy sensor | wireless | 1 | sensor | `A5-08-01` | &ndash; |
| **FBHF65SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor, binary_sensor | `A5-04-03`, `A5-07-01`, `A5-08-01` | &ndash; |
| **FCO2TF65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-09-04` | &ndash; |
| **FCO2TS** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-09-04` | &ndash; |
| **FD2G14** | ELTAKO | Dali Gateway | RS485 bus | 16 | light | `A5-38-08` | `A5-38-08` |
| **FD62NP-230V** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FD62NPN-230V** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDG14** | ELTAKO | Dali Gateway | RS485 bus | 16 | light | `A5-38-08` | `A5-38-08` |
| **FDG71** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDG71L** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDH62** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDT55B** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDT55EB** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDT65B** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FDTF65B** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FET55E** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **FF8** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FFG7B** | ELTAKO | Window/door contact | wireless | 1 | binary_sensor, sensor | `A5-14-09`, `F6-10-00` | &ndash; |
| **FFGB-hg** | ELTAKO | Contact and vibration sensor | wireless | 1 | binary_sensor | `A5-14-03`, `A5-14-05`, `A5-14-07`, `A5-14-08`, `A5-14-09`, `A5-14-0A` | &ndash; |
| **FFR14** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FFT55B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FFT60** | ELTAKO | Temperature and Humidity Sensor | wireless | 1 | sensor | `A5-04-02` | &ndash; |
| **FFT60SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FFT65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FFTE** | ELTAKO | Window/door contact | wireless | 1 | binary_sensor | `F6-10-00` | &ndash; |
| **FFTF65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FGW14** | ELTAKO | Bus Gateway | RS485 bus |  | *detected only* | &ndash; | &ndash; |
| **FHD60SB** | ELTAKO | Twilight and daylight sensor | wireless | 1 | sensor | `A5-06-01` | &ndash; |
| **FHD62NP** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FHD65SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-06-02` | &ndash; |
| **FHK14** | ELTAKO | Heating/Cooling | RS485 bus | 2 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61-230V** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61SSR** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61SSR-230V** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61U** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHK61U-230V** | ELTAKO | Heating/Cooling | wireless | 1 | climate | `A5-10-06` | `A5-10-06` |
| **FHMB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-30-03` | &ndash; |
| **FHS2** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **FHS4** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FIH65B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-06-02` | &ndash; |
| **FIH65S** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-06-01` | &ndash; |
| **FJ62/12-36V DC** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FJ62NP-230V** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FKD** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **FKLD61** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FKS** | ELTAKO | Bidirectional heating valve actuator | wireless | 1 | climate | `A5-20-01` | `A5-20-01` |
| **FKS-E** | ELTAKO | Bidirectional heating valve actuator | wireless | 1 | climate | `A5-20-01` | `A5-20-01` |
| **FKS-H** | ELTAKO | Valve and temperature actuator | wireless | 1 | climate, sensor | `A5-20-04` | `A5-20-04` |
| **FKS-MD15** | ELTAKO | Bidirectional heating valve actuator | wireless | 1 | climate | `A5-20-01` | `A5-20-01` |
| **FKS-SV** | ELTAKO | Bidirectional Smart Valve heating actuator | wireless | 1 | climate | `A5-20-01` | `A5-20-01` |
| **FL62** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FL62-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FL62NP** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FL62NP-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FLC61** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FLC61NP** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FLC61NP-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FLD61** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FLGTF** | ELTAKO | Temperature and Humidity Sensor | wireless | 1 | sensor | `A5-04-02`, `A5-09-0C` | &ndash; |
| **FLGTF55** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-09-0C` | &ndash; |
| **FLGTF65** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-09-0C` | &ndash; |
| **FLT58** | ELTAKO | Temperature and Humidity Sensor | wireless | 1 | sensor | `A5-04-02`, `A5-09-05` | &ndash; |
| **FMH1W** | ELTAKO | Wireless single button | wireless | 1 | binary_sensor | `F6-01-01` | &ndash; |
| **FMH2** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **FMH2S** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **FMH4** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FMH4S** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FMH8** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FMMS44SB** | ELTAKO | Mini multisensor (factory default) | wireless | 1 | sensor | `A5-02-05`, `A5-04-01`, `A5-04-03`, `A5-06-02`, `A5-06-03`, `D2-00-01`, `D2-14-40`, `D2-14-41` | &ndash; |
| **FMS14** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FMS55ESB** | ELTAKO | Indoor multisensor with contact (factory default) | wireless | 1 | sensor | `A5-02-05`, `A5-04-01`, `A5-04-03`, `A5-06-02`, `A5-06-03`, `D2-14-40`, `D2-14-41` | &ndash; |
| **FMS55SB** | ELTAKO | Indoor multisensor (factory default) | wireless | 1 | sensor | `A5-02-05`, `A5-04-01`, `A5-04-03`, `A5-06-02`, `A5-06-03`, `D2-14-40`, `D2-14-41` | &ndash; |
| **FMS61** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FMS61NP-230V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FMS65ESB** | ELTAKO | Indoor multisensor with contact (factory default) | wireless | 1 | sensor | `A5-02-05`, `A5-04-01`, `A5-04-03`, `A5-06-02`, `A5-06-03`, `D2-14-40`, `D2-14-41` | &ndash; |
| **FMSR14** | ELTAKO | Multisensor relay | RS485 bus |  | *detected only* | &ndash; | &ndash; |
| **FMZ14** | ELTAKO | Relay (multifunction) | RS485 bus | 1 | light | `M5-38-08` | `F6-02-01` |
| **FMZ61** | ELTAKO | Relay (multifunction) | wireless | 1 | light | `M5-38-08` | `F6-02-01` |
| **FMZ61-230V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FNS55B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **FNS55EB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **FNS65EB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-01-01` | &ndash; |
| **FPE-1** | ELTAKO | Wireless pushbutton | wireless | 1 | binary_sensor | `F6-01-01` | &ndash; |
| **FR62** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FR62-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FR62NP** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FR62NP-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FRGBW14** | ELTAKO | RGBW dimmer (free 10-bit profile) | wireless | 4 | light | `H7-3F-7F` | `H7-3F-7F` |
| **FRGBW71L** | ELTAKO | RGBW dimmer (free 10-bit profile) | wireless | 4 | light | `H7-3F-7F` | `H7-3F-7F` |
| **FRWB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-30-03` | &ndash; |
| **FS55** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FS55E** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FS65E** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FSB14** | ELTAKO | Cover | RS485 bus | 2 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB61** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB61-230V** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB61NP** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB61NP-230V** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB71** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSB71NP** | ELTAKO | Cover | wireless | 1 | cover | `G5-3F-7F` | `H5-3F-7F` |
| **FSDG14** | ELTAKO | Electricity Meter | RS485 bus | 1 | sensor | `A5-12-01` | &ndash; |
| **FSG14_1_10V** | ELTAKO | Dimming for electr. ballasts (1-10V) | RS485 bus | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSG71/1-10V** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSHA** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSHA-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSM60B** | ELTAKO | Digital input with battery status | wireless | 1 | binary_sensor | `A5-30-01` | &ndash; |
| **FSR14** | ELTAKO | Relay | RS485 bus | 1 | light, fan | `M5-38-08` | `A5-38-08` |
| **FSR14M_2x** | ELTAKO | Relay (2 channels, with metering) | RS485 bus | 2 | light, sensor | `A5-12-01`, `M5-38-08` | `A5-38-08` |
| **FSR14SSR** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSR14_1x** | ELTAKO | Relay (1 channel) | RS485 bus | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR14_2x** | ELTAKO | Relay (2 channels) | RS485 bus | 2 | light | `M5-38-08` | `A5-38-08` |
| **FSR14_4x** | ELTAKO | Relay (4 channels) | RS485 bus | 4 | light | `M5-38-08` | `A5-38-08` |
| **FSR61** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61/8-24V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSR61/8-24V UC** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61G** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61G-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61LN** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61LN-230V** | ELTAKO | Relay | wireless | 2 | light | `M5-38-08` | `A5-38-08` |
| **FSR61NP** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61NP-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR61VA** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **FSR61VA-10A** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **FSR70S** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR70S-230V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSR71** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSR71NP-4x** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSSA** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSSA-230V** | ELTAKO | Socket switch actuator | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSSG** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSTAP** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-03` | &ndash; |
| **FSU14** | ELTAKO | Clock/timer module | RS485 bus |  | *detected only* | &ndash; | &ndash; |
| **FSU55D/230V** | ELTAKO | Clock and weekday transmitter | wireless | 1 | sensor | `A5-13-04` | &ndash; |
| **FSU65D/230V** | ELTAKO | Clock and weekday transmitter | wireless | 1 | sensor | `A5-13-04` | &ndash; |
| **FSUD** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FSUD-230V** | ELTAKO | Cover | wireless | 1 | cover, light | `A5-38-08`, `G5-3F-7F` | `A5-38-08`, `H5-3F-7F` |
| **FSVA** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FSVA-230V** | ELTAKO | Electricity meter | wireless | 1 | sensor, light | `A5-12-01`, `M5-38-08` | `A5-38-08` |
| **FSVA-230V-10A** | ELTAKO | Socket switch actuator | wireless | 1 | light, sensor | `A5-12-01`, `M5-38-08` | `A5-38-08` |
| **FT4F** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `F6-02-01` | &ndash; |
| **FT55** | ELTAKO | Wireless 4-way pushbutton | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **FTAF65D** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTF65S** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-02-05` | &ndash; |
| **FTFB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FTFSB** | ELTAKO | Temperature and Humidity Sensor | wireless | 1 | sensor | `A5-04-02`, `A5-04-03` | &ndash; |
| **FTK** | ELTAKO | Window/door contact | wireless | 1 | binary_sensor | `F6-10-00` | &ndash; |
| **FTKE** | ELTAKO | Window/door contact | wireless | 1 | binary_sensor | `F6-10-00` | &ndash; |
| **FTN14** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FTN61** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FTN61NP-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FTR55DSB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR55HB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR55SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR65DSB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR65HB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR65HS** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR65SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTR78S** | ELTAKO | Thermostat | wireless | 1 | sensor | `A5-10-03` | &ndash; |
| **FTR86B** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTRF65HB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTRF65SB** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06` | &ndash; |
| **FTS14EM** | ELTAKO | Wired inputs (switches, contacts) | RS485 bus | 1 | binary_sensor | `A5-08-01`, `D5-00-01`, `F6-02-01`, `F6-02-02`, `F6-10-00` | &ndash; |
| **FTTB** | ELTAKO | Occupancy sensor | wireless | 1 | binary_sensor | `A5-07-01` | &ndash; |
| **FUA12-230V** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FUD14** | ELTAKO | Light dimmer | RS485 bus | 1 | light, fan | `A5-38-08` | `A5-38-08` |
| **FUD14_800W** | ELTAKO | Light dimmer | RS485 bus | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD61** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD61NP** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD61NP-230V** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD61NPN** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD61NPN-230V** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD70S** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD70S-230V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD71** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUD71L** | ELTAKO | Light dimmer | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FUTH** | ELTAKO | Temperature sensor and controller | wireless | 1 | sensor | `A5-10-06`, `A5-10-12` | &ndash; |
| **FUTH55D** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06`, `A5-10-12` | &ndash; |
| **FUTH65D** | ELTAKO | Temperature sensor | wireless | 1 | sensor | `A5-10-06`, `A5-10-12` | &ndash; |
| **FWG14MS** | ELTAKO | Weather Station Gateway | RS485 bus | 1 | sensor | `A5-13-01` | &ndash; |
| **FWS61** | ELTAKO | Weather Station | wireless | 1 | sensor | `A5-13-01`, `A5-13-02` | &ndash; |
| **FWS81** | ELTAKO | Water leakage detector | wireless | 1 | binary_sensor | `F6-05-01` | &ndash; |
| **FWWKW71L** | ELTAKO | Warm-white/cold-white dimmer (free 10-bit profile) | wireless | 2 | light | `H7-3F-7F` | `H7-3F-7F` |
| **FWZ12** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **FWZ14** | ELTAKO | Electricity meter | wireless | 1 | sensor | `A5-12-01` | &ndash; |
| **FWZ14_65A** | ELTAKO | Electricity Meter | RS485 bus | 1 | sensor | `A5-12-01` | &ndash; |
| **FZK14** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08` | `A5-38-08` |
| **FZK61NP** | ELTAKO | Relay | wireless | 1 | light | `M5-38-08` | `A5-38-08` |
| **FZK61NP-230V** | ELTAKO | Light actuator | wireless | 1 | light | `A5-38-08`, `M5-38-08` | `A5-38-08` |
| **FZS65** | ELTAKO | Smoke detector | wireless | 1 | binary_sensor | `F6-05-02` | &ndash; |
| **FZT55** | ELTAKO | Wireless rocker switch | wireless | 1 | binary_sensor | `F6-02-01` | &ndash; |
| **MD15-FTL-HE** | Kieback&Peter | Bidirectional heating valve actuator | wireless | 1 | climate | `A5-20-01` | `A5-20-01` |
| **MS** | ELTAKO | Weather Station | wireless | 1 | sensor | `A5-13-01` | &ndash; |
| **NodOn Micro Smart Plug** | NodOn | Electronic switch actuator | wireless | 1 | switch | `D2-01-0E` | `D2-01-0E` |
| **WMS** | ELTAKO | Weather Station | wireless | 1 | sensor | `A5-13-01` | &ndash; |
| **eTronic** | ELTAKO | Contact sensor | wireless | 1 | binary_sensor | `A5-14-01` | &ndash; |
| **mTronic** | ELTAKO | Window/door contact | wireless | 1 | binary_sensor | `A5-14-0A` | &ndash; |

</details>

<details>
<summary><b>All 79 EEPs</b> &ndash; what they are and where they can be used</summary>

| EEP | What it is | Entity platform | Usable as sender for | Devices |
| --- | --- | --- | --- | --- |
| `A5-02-01` | Temperature sensor, -40 to 0 °C. | sensor | &ndash; | &ndash; |
| `A5-02-02` | Temperature sensor, -30 to 10 °C. | sensor | &ndash; | &ndash; |
| `A5-02-03` | Temperature sensor, -20 to 20 °C. | sensor | &ndash; | &ndash; |
| `A5-02-04` | Temperature sensor, -10 to 30 °C. | sensor | &ndash; | &ndash; |
| `A5-02-05` | Temperature Sensor, 0 to 40 °C (e.g. EnOcean STM 330). | sensor | &ndash; | FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB, FTF65S |
| `A5-02-06` | Temperature sensor, 10 to 50 °C. | sensor | &ndash; | &ndash; |
| `A5-02-07` | Temperature sensor, 20 to 60 °C. | sensor | &ndash; | &ndash; |
| `A5-02-08` | Temperature sensor, 30 to 70 °C. | sensor | &ndash; | &ndash; |
| `A5-02-09` | Temperature sensor, 40 to 80 °C. | sensor | &ndash; | &ndash; |
| `A5-02-0A` | Temperature sensor, 50 to 90 °C. | sensor | &ndash; | &ndash; |
| `A5-02-0B` | Temperature sensor, 60 to 100 °C. | sensor | &ndash; | &ndash; |
| `A5-02-10` | Temperature sensor, -60 to 20 °C. | sensor | &ndash; | &ndash; |
| `A5-02-11` | Temperature sensor, -50 to 30 °C. | sensor | &ndash; | &ndash; |
| `A5-02-12` | Temperature sensor, -40 to 40 °C. | sensor | &ndash; | &ndash; |
| `A5-02-13` | Temperature sensor, -30 to 50 °C. | sensor | &ndash; | &ndash; |
| `A5-02-14` | Temperature sensor, -20 to 60 °C. | sensor | &ndash; | &ndash; |
| `A5-02-15` | Temperature sensor, -10 to 70 °C. | sensor | &ndash; | &ndash; |
| `A5-02-16` | Temperature sensor, 0 to 80 °C. | sensor | &ndash; | &ndash; |
| `A5-02-17` | Temperature sensor, 10 to 90 °C. | sensor | &ndash; | &ndash; |
| `A5-02-18` | Temperature sensor, 20 to 100 °C. | sensor | &ndash; | &ndash; |
| `A5-02-19` | Temperature sensor, 30 to 110 °C. | sensor | &ndash; | &ndash; |
| `A5-02-1A` | Temperature sensor, 40 to 120 °C. | sensor | &ndash; | &ndash; |
| `A5-02-1B` | Temperature sensor, 50 to 130 °C. | sensor | &ndash; | &ndash; |
| `A5-02-20` | 10-bit temperature sensor, -10 to +41.2 °C. | sensor | &ndash; | &ndash; |
| `A5-02-30` | 10-bit temperature sensor, -40 to +62.3 °C. | sensor | &ndash; | &ndash; |
| `A5-04-01` | Temperature and Humidity Sensor | sensor | &ndash; | FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB |
| `A5-04-02` | Temperature and Humidity Sensor | sensor | &ndash; | FFT55B, FFT60, FFT60SB, FFT65B, FFTF65B, FLGTF, FLGTF55, FLGTF65, FLT58, FTFB, FTFSB |
| `A5-04-03` | Temperature and Humidity Sensor | sensor | &ndash; | FBH55SB, FBH65SB, FBHF65SB, FFT55B, FFT60SB, FFT65B, FFTF65B, FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB, FTFB, FTFSB |
| `A5-06-01` | Brightness Twilight Sensor | sensor | &ndash; | FAH65S, FHD60SB, FIH65S |
| `A5-06-02` | ELTAKO FHD65SB light and supply-voltage telegram. | sensor | &ndash; | FHD65SB, FIH65B, FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB |
| `A5-06-03` | 10-bit light sensor with 0 to 1000 lx range. | sensor | &ndash; | FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB |
| `A5-07-01` |  | binary_sensor, sensor | &ndash; | FABH130, FB55B, FB55EB, FB65B, FBH55SB, FBH65SB, FBHF65SB, FTTB |
| `A5-07-02` | Occupancy with supply voltage monitor (standard EEP A5-07-02). | binary_sensor, sensor | &ndash; | &ndash; |
| `A5-07-03` | Occupancy with supply voltage monitor and 10-bit illumination. | binary_sensor, sensor | &ndash; | &ndash; |
| `A5-08-01` | Light, Temperature and Occupancy sensor | binary_sensor, sensor | &ndash; | FABH65S, FB55B, FB65B, FBH55SB, FBH65, FBH65S, FBH65SB, FBH65TF, FBHF65SB, FTS14EM |
| `A5-09-04` | CO2, Temperature and Humidity Sensor | sensor | &ndash; | FCO2TF65, FCO2TS |
| `A5-09-05` | ELTAKO VOC sensor telegram used by FLT58. | sensor | &ndash; | FLT58 |
| `A5-09-0C` | Air quality sensor | sensor | &ndash; | FLGTF, FLGTF55, FLGTF65 |
| `A5-10-03` | Thermostat - current and desired temperature | sensor | &ndash; | FSTAP, FTR78S |
| `A5-10-06` | Heating and Cooling | climate, sensor | climate | F4HK14, FAE14LPR, FAE14SSR, FHK14, FHK61, FHK61-230V, FHK61SSR, FHK61SSR-230V, FHK61U, FHK61U-230V, FTAF65D, FTR55DSB, FTR55HB, FTR55SB, FTR65DSB, FTR65HB, FTR65HS, FTR65SB, FTR86B, FTRF65HB, FTRF65SB, FUTH, FUTH55D, FUTH65D |
| `A5-10-12` | Temperature Controller Command | sensor | &ndash; | FUTH, FUTH55D, FUTH65D |
| `A5-12-01` |  | sensor | &ndash; | DSZ14DRS, DSZ14WDRS, F3Z14D, FSDG14, FSR14M_2x, FSR61VA, FSR61VA-10A, FSVA-230V, FSVA-230V-10A, FWZ12, FWZ14, FWZ14_65A |
| `A5-12-02` |  | sensor | &ndash; | F3Z14D |
| `A5-12-03` |  | sensor | &ndash; | F3Z14D |
| `A5-13-01` | Weather station | sensor | &ndash; | FWG14MS, FWS61, MS, WMS |
| `A5-13-02` | Sun-position telegram with west, south and east light sensors. | *recording only* | *recording only* | FWS61 |
| `A5-13-04` | Clock and weekday telegram used by ELTAKO time transmitters. | *recording only* | *recording only* | FSU55D/230V, FSU65D/230V |
| `A5-14-01` | Contact and supply voltage sensor. | binary_sensor, sensor | &ndash; | A5-14 sensor, eTronic |
| `A5-14-03` | Contact and vibration sensor. | binary_sensor, sensor | &ndash; | A5-14 sensor, FFGB-hg |
| `A5-14-05` | Vibration sensor with supply-voltage monitoring. | binary_sensor, sensor | &ndash; | A5-14 sensor, FFGB-hg |
| `A5-14-07` | Door and lock contact sensor. | binary_sensor, sensor | &ndash; | A5-14 sensor, FFGB-hg |
| `A5-14-08` | Door, lock and vibration contact sensor. | binary_sensor, sensor | &ndash; | A5-14 sensor, FFGB-hg |
| `A5-14-09` | ELTAKO FFGB window contact status. | binary_sensor, sensor | &ndash; | FFG7B, FFGB-hg |
| `A5-14-0A` | ELTAKO mTronic window contact status with alarm flag. | binary_sensor, sensor | &ndash; | FFGB-hg, mTronic |
| `A5-20-01` | MD15-FTL-HE battery-powered bidirectional heating actuator. | *recording only* | *recording only* | FKS, FKS-E, FKS-MD15, FKS-SV, MD15-FTL-HE |
| `A5-20-04` | ELTAKO FKS-H valve and temperature telegram. | sensor | &ndash; | FKS-H |
| `A5-30-01` |  | binary_sensor | &ndash; | FSM60B |
| `A5-30-03` | Digital Inputs | binary_sensor | &ndash; | FHMB, FRWB |
| `A5-38-08` | Central switching/dimming command for gateway-to-actuator control. | fan, light | fan, light, switch | F2L14, F4SR14-LED, F4SR14_LED, FAE14, FD2G14, FD62NP-230V, FD62NPN-230V, FDG14, FDG71, FDG71L, FDH62, FDT55B, FDT55EB, FDT65B, FDTF65B, FFR14, FHD62NP, FKLD61, FL62, FL62-230V, FL62NP, FL62NP-230V, FLC61, FLC61NP, FLC61NP-230V, FLD61, FMS14, FMS61, FMS61NP-230V, FMZ61-230V, FR62, FR62-230V, FR62NP, FR62NP-230V, FSG14_1_10V, FSG71/1-10V, FSHA, FSHA-230V, FSR14, FSR14M_2x, FSR14SSR, FSR14_1x, FSR14_2x, FSR14_4x, FSR61, FSR61-230V, FSR61/8-24V, FSR61/8-24V UC, FSR61G, FSR61G-230V, FSR61LN, FSR61LN-230V, FSR61NP, FSR61NP-230V, FSR70S, FSR70S-230V, FSR71, FSR71NP-4x, FSSA, FSSA-230V, FSSG, FSUD, FSUD-230V, FSVA, FSVA-230V, FSVA-230V-10A, FTN14, FTN61, FTN61NP-230V, FUA12-230V, FUD14, FUD14_800W, FUD61, FUD61NP, FUD61NP-230V, FUD61NPN, FUD61NPN-230V, FUD70S, FUD70S-230V, FUD71, FUD71L, FZK14, FZK61NP, FZK61NP-230V |
| `A5-3F-7F` | FJ62/FJ62NP GFVS shutter control profile ``A5-3F-7F``. | *recording only* | *recording only* | &ndash; |
| `D2-00-01` | Bidirectional room-control-panel messages A through E. | *recording only* | *recording only* | FMMS44SB |
| `D2-01-0D` | D2-01 single-channel micro smart plug without metering. | switch | switch | &ndash; |
| `D2-01-0E` | Electronic switch with power and energy measurement. | switch | switch | NodOn Micro Smart Plug |
| `D2-01-0F` | NodOn single-channel slot-in/in-wall actuator without metering. | switch | switch | &ndash; |
| `D2-01-12` | NodOn two-channel slot-in/in-wall actuator without metering. | switch | switch | &ndash; |
| `D2-06-01` | Multisensor window handle, alarm and optional environment sensors. | *recording only* | *recording only* | &ndash; |
| `D2-14-40` | Indoor multisensor proposal profile without a contact bit. | *recording only* | *recording only* | FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB |
| `D2-14-41` | Indoor multisensor proposal profile with a window/contact bit. | *recording only* | *recording only* | FMMS44SB, FMS55ESB, FMS55SB, FMS65ESB |
| `D5-00-01` | Single input contact | binary_sensor | &ndash; | FTS14EM |
| `F6-01-01` | one button switch | binary_sensor | &ndash; | F1FT65, F1T55E, F1T65, FET55E, FKD, FMH1W, FNS55B, FNS55EB, FNS65EB, FPE-1 |
| `F6-02-01` |  | binary_sensor, switch | climate, light, switch | F2FT65, F2FT65B, F2FZT65B, F2T55E, F2T55EB, F2T65, F2T65B, F2ZT55E, F2ZT65, F4FT65, F4FT65B, F4PT, F4PT55, F4T55B, F4T55E, F4T55EB, F4T65, F4T65B, F6T55B, F6T65B, FF8, FHS2, FHS4, FMH2, FMH2S, FMH4, FMH4S, FMH8, FMZ14, FMZ61, FS55, FS55E, FS65E, FT4F, FT55, FTS14EM, FZT55 |
| `F6-02-02` |  | binary_sensor, switch | climate, light, switch | FTS14EM |
| `F6-05-01` | Water leakage sensor (e.g. ELTAKO FWS81). | binary_sensor | &ndash; | FWS81 |
| `F6-05-02` | Smoke detector status (e.g. ELTAKO FRW). | binary_sensor | &ndash; | FZS65 |
| `F6-10-00` | Windows handle | binary_sensor, sensor | &ndash; | FFG7B, FFTE, FTK, FTKE, FTS14EM |
| `G5-3F-7F` | ELTAKO Shutters | cover | &ndash; | FJ62/12-36V DC, FJ62NP-230V, FSB14, FSB61, FSB61-230V, FSB61NP, FSB61NP-230V, FSB71, FSB71NP, FSUD-230V |
| `H5-3F-7F` | ELTAKO Shutter Command | &ndash; | cover | FJ62/12-36V DC, FJ62NP-230V, FSB14, FSB61, FSB61-230V, FSB61NP, FSB61NP-230V, FSB71, FSB71NP, FSUD-230V |
| `H7-3F-7F` | ELTAKO free RGBW/WWKW profile ``07-3F-7F``. | light | light | FRGBW14, FRGBW71L, FWWKW71L |
| `M5-38-08` |  | fan, light, switch | &ndash; | F2L14, F4SR14-LED, F4SR14_LED, FAE14, FFR14, FL62, FL62-230V, FL62NP, FL62NP-230V, FLC61NP-230V, FMS14, FMZ14, FMZ61, FR62, FR62-230V, FR62NP, FR62NP-230V, FSHA, FSHA-230V, FSR14, FSR14M_2x, FSR14_1x, FSR14_2x, FSR14_4x, FSR61, FSR61-230V, FSR61/8-24V UC, FSR61G, FSR61G-230V, FSR61LN, FSR61LN-230V, FSR61NP, FSR61NP-230V, FSR70S, FSR71, FSR71NP-4x, FSSA, FSSA-230V, FSSG, FSVA, FSVA-230V, FSVA-230V-10A, FTN14, FTN61, FTN61NP-230V, FUA12-230V, FZK61NP, FZK61NP-230V |

</details>

Full reference: [docs/supported-devices.md](docs/supported-devices.md).

<!-- /generated -->

Beyond the entities themselves:

* **[Send message service](docs/service-send-message/readme.md)** &ndash;
  sends any EnOcean message, so non-EnOcean and EnOcean devices can be combined in
  [automations](https://www.home-assistant.io/getting-started/automation/). Not supported there: A5-09-0C
  (air quality) and A5-38-08 (central command). Arbitrary telegrams can also be sent from the live view of
  the web ui, either built from an EEP or as raw ESP2 hex.
* **[Events](docs/telegram-events/readme.md)** &ndash;
  every incoming telegram is published on the Home Assistant event bus, and
  [rocker switches](docs/rocker_switch/readme.md)
  send button events with timing information, which is what the
  [blueprints](blueprints/automation) for dimming
  and central on/off are built on. That way an EnOcean switch can control a Zigbee or Wifi light as well.
* **[Telegram logging and analysis](docs/telegram-analysis/readme.md)** &ndash;
  records all telegrams incl. EEP and entity references into a rotating file, detects devices which are not
  configured yet, and can export everything into an InfluxDB for
  [analysis with Grafana](docs/grafana/readme.md).

---

# Documentation

The complete table of contents is in [docs/](docs/readme.md).
A good place to start:

* [Example setup: wiring and teach-in of Series 14 devices](docs/01_getting_started/readme.md)
* [Configuration explained](docs/update_home_assistant_configuration.md)
* [Plug & play](docs/plug-and-play/readme.md)
* [Lights](docs/lights-tutorial/readme.md) &middot;
  [Relays and switches](docs/relays-and-switches/readme.md) &middot;
  [Heating and cooling](docs/heating-and-cooling/readme.md) &middot;
  [Window and door contacts](docs/window_sensor_setup_FTS14EM.md)
* [Automations triggered by wall-mounted EnOcean switches](docs/rocker_switch/readme.md)
* [Logging](docs/logging/readme.md) and
  [telegram analysis](docs/telegram-analysis/readme.md)
* [Web ui](docs/web-ui/readme.md) &middot;
  [Device tests](docs/device-tests/readme.md) &middot;
  [Simulation without hardware](docs/simulation/readme.md)
* [Change log](changes.md)

---

# Development and testing

[Architecture](docs/architecture/readme.md) explains
how the integration is put together and where to start.

Only what Home Assistant loads by file name (`const.py`, `config_flow.py`, the entity platforms)
sits at the top of [`custom_components/eltako/`](custom_components/eltako); everything else is grouped by
what it does &ndash; `core/` (gateway, entity base, startup), `config/`, `catalog/`, `observation/`,
`simulation/`, `tools/`, `frontend/`. Each subpackage's `__init__.py` lists its modules in one line
each, and [The layout](docs/architecture/readme.md#the-layout) says which group a new module belongs in.

There are three ready-to-use environments for manual testing:

* **[Development container](docs/dev-container/readme.md)** &ndash;
  `cd dev && ./start.sh` starts a Home Assistant with the integration mounted live, a seeded admin user
  (admin/admin), the example configuration [`ha.yaml`](ha.yaml)
  and 24 h of example telegram history. Optionally with InfluxDB + Grafana (`./start.sh analytics`).
* **[Standalone runtime](docs/standalone/readme.md)** &ndash;
  runs `custom_components/eltako` unchanged **without** Home Assistant, for tests, analysis and calibration.
* **[Simulation](docs/simulation/readme.md)** &ndash;
  no hardware at all: a simulated FAM14, USB300 or LAN gateway with virtual devices, one click for a
  complete example installation. The detection picks the devices up like real ones, and switching a
  simulated light really switches the entity. Also on the command line
  (`python -m eltako_standalone simulate starter`).

Testing through a Home Assistant instance is slow, so the repository carries unit and component tests which
give quick feedback. They live in [`tests/`](tests),
and a vscode `settings.json` to run them from the ide is prepared:

```
python -m unittest discover tests -v
```

The lists of supported devices and EEPs above are **not written by hand** &ndash; they are rendered from the
device catalog, the platform schemas and the profile registry of `eltakobus`, the same source the *Help*
page of the web ui uses. After changing any of them, run:

```
python generate_docs.py
```

`tests/test_generated_docs.py` renders them again and fails while a generated file is out of date, so the
documentation cannot silently drift away from the code.

# Dependencies

* [Home Assistant Community Store (HACS)](https://hacs.xyz/) &ndash; needed to install custom components.
* [Eltako14Bus Python library](https://github.com/grimmpp/eltako14bus) &ndash; serial communication with FAM14 and FGW14-USB.
* [Python EnOcean](https://github.com/kipe/enocean) &ndash; serial communication with the USB300 and other ESP3 devices.
* [`eltako14bus`](https://github.com/grimmpp/eltako14bus) &ndash; native ESP2/ESP3 framing, transport and message conversion.
* [ELTAKO PCT14](https://www.eltako.com/en/software-pct14/) &ndash; for programming and configuring Series 14 devices natively (not required, but its exports can be imported).
* [EnOcean Device Manager (eo_man)](https://github.com/grimmpp/enocean-device-manager) &ndash; for inventorying and managing EnOcean devices (not required, but its projects can be imported).

# Useful Home Assistant add-ons

* [File Editor](https://github.com/home-assistant/addons/tree/master/configurator)
* [Log Viewer](https://github.com/hassio-addons/addon-log-viewer)
* [Terminal & SSH](https://github.com/home-assistant/addons/tree/master/ssh)
* [Studio Code Server](https://github.com/hassio-addons/addon-vscode)

# External documentation

* [Full setup journey and automation project with ELTAKO](https://github.com/cvanlabe/ELTAKO-home-automation/tree/main) from [Cedric Van Labeke](https://github.com/cvanlabe) &ndash; **recommended**
* [Home Assistant developer docs](https://developers.home-assistant.io/)
* [EnOcean Equipment Profiles &ndash; EEP 2.1](https://www.trio2sys.fr/images/media/EnOcean_Equipment_Profiles_EEP2.1.pdf)
* [EnOcean Equipment Profiles &ndash; EEP v2.6.7](https://www.enocean-alliance.org/wp-content/uploads/2017/05/EnOcean_Equipment_Profiles_EEP_v2.6.7_public.pdf)
* [ELTAKO technical specification of devices](https://www.eltako.com/fileadmin/downloads/de/Gesamtkatalog/Eltako_Gesamtkatalog_KapT_low_res.pdf) &ndash; contains the mapping of EEPs to devices
* [OpenHAB binding for EnOcean](https://github.com/fruggy83/openocean)

# Contribution and support

This integration has grown far beyond the use cases realized in one home: the variety of supported devices
keeps increasing and the stability is reaching a professional level. Keeping that up needs a proper
development and test environment &ndash; which is where support in the form of devices and money goes.

You can contribute by:

* Helping users in the Home Assistant community ([ELTAKO "Baureihe 14 &ndash; RS485" (EnOcean) debugging](https://community.home-assistant.io/t/eltako-baureihe-14-rs485-enocean-debugging))
* Reporting [issues](https://github.com/grimmpp/home-assistant-eltako/issues)
* Creating [pull requests](https://github.com/grimmpp/home-assistant-eltako/pulls)
* Providing [documentation](docs)
* Supporting the development and test environment with devices and/or money
  [![Generic badge](https://img.shields.io/badge/SUPPORT_THIS_PROJECT-PayPal.me-27ae60.svg)](https://paypal.me/grimmpp)

# Credits

Thanks to [chrysn](https://gitlab.com/chrysn) and [Johannes Bosecker](https://github.com/JBosecker), who
initiated the first version of this code, made it publicly available on their GitLab repositories and shared
it in the Home Assistant community
([ELTAKO "Baureihe 14 &ndash; RS485" (EnOcean) debugging](https://community.home-assistant.io/t/eltako-baureihe-14-rs485-enocean-debugging)).
This fork was decoupled because of many fundamental changes to the original repository.

Big thanks as well to [Cedric Van Labeke](https://github.com/cvanlabe), who provides a very good
[documentation](https://github.com/cvanlabe/ELTAKO-home-automation/tree/main) and helped with the first steps
into this world, and to [LHBL2003](https://github.com/LHBL2003), who is eagerly testing and pushing things to
a good quality with pull requests and issues.
