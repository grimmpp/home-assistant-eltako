# Changes and Feature List

## Unreleased — Configurable bus sender address offset

* Separated the official FAM14 Base-ID from the local Home Assistant sender address offset.
* Added the per-bus `sender_address_offset` setting, defaulting to `00-00-B0-00`; FGW14,
  FGW14-USB and other transports assigned to the same bus inherit it automatically.
* The offset is validated as a local `00-00-XX-XX` address and is used consistently for
  imported, automatically detected and manually configured bus devices.
* Existing configurations remain compatible because the default produces the previous
  `00-00-B0-xx` sender addresses.

## Unreleased — Correct D5-00-01 contact polarity

* **Breaking: `D5-00-01` contacts no longer show open and closed swapped.** The contact bit
  is 0 = open and 1 = closed, so an open contact is now `on` (open) and a closed contact is
  `off` (closed).
  * If you set `invert_signal: True` to compensate, remove it.
  * Automations and templates which relied on the swapped state must be adapted. This includes
    `is_on` in the button event; `pressed` is unchanged and still means a closed contact.
  * The state corrects itself with the next telegram of each contact after the update.

## Version 2.2.23 — Bus button event compatibility

* Bus button telegrams now emit both the v2 event with the external address and the
  legacy event with the local bus address.
* Legacy events use the canonical bus gateway ID, keeping equal local addresses on
  separate buses unambiguous while preserving existing v1 automations.
* Added regression coverage for external and local event IDs.

## Version 2.2.22 — Bus Base-ID synchronization in gateway editor

* Changing the bus assignment of an FGW14/FGW14-USB now resolves and displays the Base-ID of
  the selected bus gateway immediately.
* The backend enforces the selected bus Base-ID when saving, preventing mismatched gateway
  assignments and address spaces.
* Added a backend Base-ID read action in the gateway edit modal, including diagnostics for
  disconnected gateways and FGW14-USB devices which inherit from a FAM14.
* Added regression tests for bus reassignment, Base-ID resolution and the gateway editor.

## Version 2.2.21 — PCT14 display names and reliable area selection

* PCT14 device and channel descriptions are now imported directly as Home Assistant display
  names. Devices without a description continue to use a technical fallback name.
* The Area field opens its suggestions on the first click after focus is restored and remains
  usable when the field is revisited.
* Added regression coverage for PCT14 display names and the updated frontend behavior.

## Unreleased — Adopt devices during manual bus scans

* Manual bus scans now use the same backend device-adoption pipeline as Plug & Play.
  Unambiguous devices are stored while the scan is running, with a final pass after
  the last memory response.

## Version 2.2.20 — Correct climate demand state

* Fixed A5-10-06 climate entities reporting no or incorrect HVAC action. The
  integration now derives `heating`, `idle` and `off` from the decoded mode and
  target/current temperatures while keeping the library's controller-priority
  encoding unchanged.
* Made `HVACMode.OFF` an absolute command: repeating OFF no longer toggles the
  climate entity back to heating while actuator confirmation is pending.
* Added regression tests for heating demand, reached setpoint and repeated OFF.

## Version 2.2.19 — Correct inverted motion sensors

* Fixed inverted `A5-08-01` and `A5-07-01` motion sensors. The PIR value is now
  decoded before `invert_signal` is applied, so motion and clear telegrams produce
  the correct Home Assistant state in both configurations.
* Added regression tests for both PIR profiles, both inversion settings and both
  motion states.

## Version 2.2.18 — Runtime FAM14 Base-ID synchronization

* Entities now update their external receive address when an ESP2/FAM14 gateway
  reports its physical Base-ID after startup. This keeps migrated local bus devices
  correlated with incoming status telegrams even when the configured Base-ID differs.
* Added regression tests for local entities, external entities and the exact address
  transition described in issue #252.

## Version 2.2.17 — Meter and thermostat priority fixes

* Updated the integration dependency to `eltako14bus>=2.0.9`.
* Added regression coverage for official F3Z14D A5-12-01 telegrams: normal and
  off-peak meter readings, instantaneous power and the power-up teach-in telegram.
* Preserved the normal electricity tariff entity for older or imported configurations
  which do not contain an explicit `meter_tariffs` option.
* Meter values use the library's `scaled_meter_reading` API when available, with a
  compatibility fallback for older installations.
* Fixed A5-10-06 thermostat-priority selection so it no longer sends a synthetic
  40 °C target to F4HK14/FUTH-compatible actuators.

## Version 2.2.16 — USB300 sender range fix

* Added an explicit **USB300** label to the add/edit gateway selector. The label is
  supplied by the backend descriptor, while the frontend keeps the technical device
  type as its submitted value.
* Added regression coverage for a FAM14 and FGW14-USB sharing one bus: only the FAM14
  queries the bus Base ID, while the FGW14-USB keeps its local `00-00-00-00` value and
  does not start a bus-memory operation.
* Fixed sender-address calculation for valid radio Base IDs whose range starts at `0x80`,
  such as `FF-96-8E-80` (issue #249). USB300 sender programming now uses the correct
  address range instead of reporting every bus actuator as `out_of_range`.

## Version 2.2.15

* Added a defensive default of `0.01` seconds for gateways migrated from YAML configurations
  without an explicit `message_delay`.
* Added the minor-version migration for gateway sensor identifiers written by early 2.2.x
  releases, while preserving existing entity IDs and avoiding device-ID false positives.
* Added regression tests for all gateway information sensors, idempotent migrations, collision
  handling and explicit zero/custom message delays.

## Version 2.2.14

* Fixed FGW14-USB gateways connected through serial-over-TCP bridges. Configured
  `socket://` and `rfc2217://` URLs are preserved and are no longer mistaken for
  local USB ports during startup, even when local USB gateways are configured too.
* Added regression coverage for network serial URLs and the unchanged local USB
  identity-resolution path.
* Added bulk sender programming and default-controller handling for bus gateways.
  Bus gateways use the local `00-00-B0-xx` sender range; wireless/LAN gateways
  continue to use their external Base ID range.
* Added explicit partial-failure reporting and repeated teach-in filtering: already
  programmed actuator entries are not programmed again.
* Added the gateway connection-state display and completed the web UI gateway editor,
  import/export and navigation documentation/tests from the current 2.2.x worktree.

## Version 2.2.13

* Fixed binary sensor defaults when `invert_signal` is omitted from imported or UI-created
  device configurations. The default is now the normal, non-inverted state.
* Fixed `F6-05-02` smoke detectors so a low-battery telegram updates only the battery entity
  and does not clear an active smoke alarm. The alarm changes only on alarm and all-clear
  telegrams.
* Added regression tests for FTKE/F6-10-00 inversion and the complete smoke-detector state
  sequence.
* Fixed FGW14-USB installations without status and without reaction after updating from 1.5.x
  (issue #248). Only a FAM14 may lock the bus and read or write the actuator memories, so an
  FGW14-USB no longer runs the automatic bus scan, plug & play bus reading, teach-in or
  memory-line deletion. After every bus lock the bus is now unlocked, also when no FAM
  confirmed the lock - a FAM14 which stayed locked stopped polling its actuators.
* The configuration check no longer reports "never answered on the bus" for an FGW14-USB; it
  says that no status telegram was received yet. The first command which has to wait for a
  busy bus is logged as a warning.
* A gateway whose serial port does not exist (a wrong port, or the placeholder
  `/dev/ttyUSB-imported-N` of an imported .eodm file) no longer logs a full traceback every
  10 seconds. It warns once, stays disconnected and connects as soon as the port appears. The
  configuration check reports the missing port.

## Version 2.2.12

* Fixed legacy registry migration for current Home Assistant registry objects and
  duplicate device identifiers on multi-gateway installations.

## Version 2.2.11

* Fixed a release-only import error for the `A5-3F-7F` GFVS cover profile. Added a
  clean-import regression test so the integration cannot be published with an unresolved
  schema symbol again.

## Version 2.2.10

* Corrected the TF-TTB/PioTek tracker catalog entry to `A5-07-01` and added regression
  coverage for decentralized occupancy sensors, smoke detectors (`F6-05-02`) and FSR71/
  FSR61NP actuators (`M5-38-08` status with `A5-38-08` commands).

## Version 2.2.9

* Added FJ62/FJ62NP GFVS teach-in support using the dedicated `A5-3F-7F` profile from
  `eltako14bus>=2.0.6`, while retaining `H5-3F-7F` for normal cover commands. Existing
  cover configurations remain valid and PCT14 imports preserve the separate profile.

## Version 2.2.8

* Fixed legacy F6 pushbutton sender handling for lights: existing configurations remain
  valid, but no unsupported brightness slider is exposed.

## Version 2.2.7

* Added regression coverage for FDG14 DALI gateway group control using `A5-38-08`,
  including the taught-in sender address and group feedback telegrams.

## Version 2.2.4

* **Completed PCT14 climate relationships in the backend.** A taught-in PCT14 temperature
  sensor is now imported once and linked to every climate actuator which uses it. The
  resulting Home Assistant `room_sensor` references are generated by the backend, including
  when an existing import is completed later; the frontend only displays the backend result.

## Version 2.2.3

Patch release for simulation imports and reliable simulated device state updates.

* Import PCT14 XML, EODM projects and Eltako YAML exports directly as simulated
  gateways and devices.
* Simulated devices report their initial state and changed values through the
  normal gateway receive path.
* Added regression coverage for simulation imports and initial status reports.

## Version 2.2.2

Patch release for complete native D2-01 actuator support, including addressed
ESP3/VLD status and measurement queries, power and energy entities, and the
corresponding regression tests. It also includes the v1.x configuration
migration fixes and the `eltako14bus` 2.0.5 update.

* **Added FRGBW14, FRGBW71L and FWWKW71L support.** These devices use the
  library-owned `H7-3F-7F` free RGBW/white-channel profile from
  `eltako14bus>=2.0.5`. Home Assistant sends and decodes the library's absolute
  channel commands and uses the library's ESP3 conversion; no protocol or EEP
  workaround is implemented in the integration.

* **Improved simulated devices.** Simulated devices now report their initial
  state through the normal gateway receive path, and changing simulated values
  immediately produces a status telegram. This makes climate, light, cover,
  switch and sensor entities behave like their real counterparts from the
  moment they are created.

* **Added simulation imports.** PCT14 XML, EODM projects and exported Eltako
  YAML configurations can now be imported directly as simulated gateways and
  devices. The physical configuration and `configuration.yaml` remain
  unchanged.

* **Completed A5-14 multi-function sensor support (issue #222).** Supported A5-14
  profiles now expose the fields defined by `eltako14bus`, including contact,
  door, lock, vibration, alarm and supply-voltage entities. A5-14-09/-0A also
  retain the distinct closed, tilted and open position in a separate sensor,
  while the binary contact remains safe for automations. No illumination entity
  is created because A5-14-0A does not define an illumination field.

## Version 2.2.1

Stable release of the 2.2.1 patch version. It includes the complete 2.2.x
setup, diagnostics, multi-gateway, simulation and native ESP3 transport work
listed below.

### Main features at a glance

The v2.2.x release adds a web-based setup and diagnostics workflow for Eltako
installations. The main features are:

* device and gateway setup through the web UI;
* automatic device discovery, bus scanning and sender teach-in;
* sender/gateway assignment for bus and wireless actuators;
* visibility of taught-in senders and targeted re-teach-in;
* manual EEP, raw and teach-in telegrams;
* multi-gateway support;
* heating and cooling support with thermostat and room-sensor options;
* improved device editing, including editing all instances of a device type;
* standalone and CLI support, plus simulation without hardware.

The detailed changes are listed below.

* **Updated `eltako14bus` to 2.0.3.** The Home Assistant and standalone dependency
  pins now use the latest patch release, keeping the native ESP2/ESP3 transports
  and message handling aligned with the library.
* **Added native ESP3 support for D2-01 electronic switch actuators (issue #230).**
  D2-01-0D, D2-01-0E, D2-01-0F and D2-01-12 can be configured as switches. On/off
  and status/measurement queries keep the native VLD telegram and addressed ESP3
  destination. D2-01-0E additionally exposes power and energy sensors, while
  status and measurement responses are validated by `eltako14bus` without passing
  through lossy ESP2 conversion.
* **Fixed upgrades from v1.x config entries (issues #234/#235).** Existing
  gateway descriptions containing the legacy ``(Id: ..., BaseId: ...)`` format
  are now parsed and migrated to the v2 format. The migration also updates the
  config-entry title and unique ID and translates the old entity/device registry
  identifiers, so existing entity IDs, names, areas and automations remain
  intact instead of creating duplicates after restarting Home Assistant.
  Legacy v1.x rocker-button event names continue to be emitted as aliases so
  existing automations do not stop reacting after the update.
* **Bus devices use one shared base-ID address space.** Local RS485 addresses are expanded with the base ID of the configured bus gateway for Home Assistant device identity and incoming telegrams, while external sender addresses are converted back to local addresses before a command is put on the RS485 bus. Identical local addresses on different buses remain separate; FAM14, FGW14 and TCP transports on the same bus resolve to one device. Independent USB/FAM-USB/USB300 radio gateways keep their own base ID and exchange only external addresses. The address-space resolution also covers telegram logging and secondary gateways which start before their canonical bus gateway. The overview now shows the inherited base ID on bus transports and propagates FAM14 base-ID changes to their stored UI configurations.
* **Added local Home Assistant brand assets.** The integration now ships the current ELTAKO icon in 256px and 512px (`icon@2x.png`) variants, so Home Assistant 2026.3 and newer can display the branding without relying on the external brand repository. The standalone package includes and tests both files as package data.
* **Replaced `esp2-gateway-adapter` with native `eltako14bus` ESP3 transport.** USB gateways use `ESP3SerialInterface`, LAN gateways use `ESP3TCPInterface`, both preserve fragmented ESP3 frames, CRC recovery, reconnects, RSSI and ESP2-compatible callbacks, and no integration-specific conversion workaround remains.
* **Fixed window-contact platform selection for EEP `F6-10-00` (issue #231).** FTKE, FFTE, FTK and FTS14EM are binary contacts: closed, open and the Eltako tilt extension are handled safely as binary open/closed states. The FFG7B window handle remains a tri-state sensor with closed, open and tilted states. The device catalogue, configuration validation and regression tests now reflect the device-specific behaviour.
* **Completed the A5-14-0A multi-function contact sensors (issue #222).** A configured mTronic/FFGB contact now also exposes its decoded supply voltage as a Home Assistant voltage sensor; the existing window and alarm entities continue to use the same telegram and configuration entry.
* **Fixed blind tilt runtime commands (issue #226).** H5-3F-7F tilt commands now encode the calculated runtime in 100-ms units, allowing the actuator to stop autonomously. The integration no longer waits in Home Assistant or sends a separate stop telegram.
* **Expanded device-catalog regression coverage.** Data-driven tests now cover every catalogued product and profile, validate real Home Assistant device configurations including actuator senders, construct the corresponding entities, feed realistic received state telegrams to every supported device, exercise actuator commands, and cover truncated telegrams and invalid profile ranges in addition to valid A5-14-0A values.
* **Added per-sensor target-temperature offsets for EEP `A5-10-03` (issue #223).** Positive and negative calibration offsets can be configured individually; they affect only the reported setpoint and never the measured room temperature. The default offset is `0 °C`.
* **Release candidate `2.2.1rc5` prepared.** The example configuration now enables gateway auto-reconnect explicitly and disables the experimental test page for normal operation.
* **PCT14 XML projects can be imported directly.** The importer understands the current PCT14 XML export structure, including version 6 exports, creates the FAM14 bus and converts its known bus devices and taught-in senders into the integration configuration. Additional FGW14/FTD14 entries are reported as notes because the XML does not contain the HA connection details for those gateways.
* **Several configuration files can be imported together.** The simple, overview and devices views now accept multiple `.eodm`, PCT14 `.xml` or YAML files and show one combined confirmation before applying them. The complete effective configuration can be exported as YAML from the same views.
* **Standalone PCT14 tests are independent of installation data.** An anonymized PCT14-v6 unit fixture covers base IDs, multi-channel devices and channel descriptions. The standalone runtime also contains minimal `fan` compatibility shims instead of adding a Home Assistant runtime dependency.
* **Standalone configurations can be managed from the web UI.** The new *Configurations* page lists saved profiles and local YAML files and supports saving, loading, importing, exporting and switching configurations. Local files are stored below `standalone_configurations/local/`, which is ignored by Git; example configurations are included separately.
* **Devices are configuration data.** The Devices page now uses the hierarchy view only; import/export includes UI-created devices, and an unknown device can be saved under `eltako: unknown` without creating a Home Assistant entity.
* **Unknown devices are included reliably in exports.** Persisted unknown-device metadata is now explicitly merged into every YAML export and configuration saved from the web UI.
* **Polling no longer floods the Home Assistant log.** Poll telegrams remain available for optional recording and analysis, but are never emitted as regular log messages.
* **Deleted devices disappear immediately.** The Devices page now applies the backend's refreshed device list directly while the gateway reload runs in the background.
* **An empty standalone configuration can be loaded.** The *Configurations* page now offers an explicit entry which keeps only the `eltako:` integration section and removes all persisted UI gateways and devices.
* **Standalone configuration storage is configurable.** The *Configurations* page uses the repository's `standalone_configurations/` folder by default, remembers a user-selected folder, lists YAML files with a gateway/device summary and description, and offers per-file **Load**, **Save as** and **View details** actions.
* **Search operations can be cancelled safely.** Cancelling device discovery or a bus scan now releases the bus and prevents the cancelled operation from interfering with a later search.
* **Device cleanup includes a backup option.** Expert mode can remove all UI-managed devices and gateways after confirmation and optionally download the current YAML configuration as a backup.
* **Diagnostics are easier to read.** The live telegram view now includes the telegram status, and the Help page provides a contents overview, explanations of its subpages and links to the relevant repository documentation.
* **Frontend changes are refreshed reliably in development.** The integration uses a source-based cache key and no-cache headers so frontend changes from a dev-container bind mount become visible after restarting Home Assistant and reloading the panel.
* **The dev-container panel detects frontend changes automatically.** After the initial restart, it checks the mounted source every five seconds and reloads the panel when the frontend changes.
* **Loading a standalone configuration is now a clean replacement.** Persisted UI-created gateways and devices from the previous configuration are cleared before restart, so only entities from the loaded YAML are started.
* **Saved standalone configurations can be deleted.** The configuration page now offers a confirmed delete action while protecting the active `configuration.yaml`.
* **Loading saved configurations uses the correct active file.** The selected YAML is now copied to the runtime's `--config/configuration.yaml` before restart; the storage folder remains only the library of saved configurations.
* **Live telegrams can be exported and replayed.** The live view now exports JSONL in addition to CSV and imports both formats. Imported raw ESP2 frames go through the normal receive-side gateway path, so decoding, statistics, unknown-device recognition, activity and bus-member analysis work as with received telegrams; nothing is transmitted.
* **The standalone storage folder uses the browser-native directory picker.** The selected folder is managed through a browser file handle; loading sends YAML to the runtime, while save, details and delete operate directly on the selected folder. Manual server paths remain available for unsupported/headless browsers.
* **Configuration loading shows a blocking progress screen.** The screen remains visible while the old runtime is stopped, UI entities are cleared and all gateways and entities of the new configuration are started.
* **Telegram import supports legacy log files without `raw`.** Older JSONL/CSV records are reconstructed from `msg_type`, `address`, `data`, `status` and direction before being replayed through the receive path.
* **Release candidate `2.2.1rc4`.** This release adds per-cover `invert_direction` support for FSB/shutter actuators, including commands, status telegrams, intermediate positions, tilt handling and runtime-based position estimates. It also prepares the device registry lookups for the newer Home Assistant config-entry-scoped API while retaining compatibility with older Home Assistant versions.
* **Release candidate `2.2.1rc3` prepared.** This candidate contains the current Expert-Devices type editing and documentation changes on top of the `2.2.1rc2` release candidate.
* Added a documented migration path from v1.x to v2.2.x, including sender teach-in, gateway conflicts and actuator troubleshooting.
* **Edit complete device types in one operation.** On the expert *Devices* page, **edit type** lists all instances of the same detected model across the installation. Each entry shows its name, gateway and address; YAML instances remain visible but cannot be changed. After selecting the instances, the normal device form shows mixed values as **different values**. Saving changes only fields which were actually edited, so all untouched fields retain their individual value on every device.
* **Release candidate `2.2.1rc2`.** This pre-release fixes teach-in EEP prioritisation and opens the Add device form with the selected EEP and device prefilled from the unknown-device popup.
* Replaced deprecated Home Assistant cover state constants with the `CoverState` enum.
* Cover position estimates now survive Home Assistant restarts, and the `eltako.invalidate_cover_position` service can explicitly invalidate an estimate after an external movement.
* **Release candidate `2.2.1rc1`.** This pre-release is intended for final testing before the stable `2.2.1` release.
* Updated the `eltako14bus` dependency to version `1.0.1`.
* Added twilight sensor support for EEP `A5-06-01`.
* Added the missing ELTAKO catalogue profiles `FIH65B` (`A5-06-02`) and `FFG7B` (`F6-10-00`).
* Updated the generated device documentation and catalogue tests.
* Added the fan platform for ventilation devices using `A5-38-08` (speed control) and `M5-38-08` (on/off).

## Version 2.2.0
* **The values of a telegram can be picked instead of guessed.** A profile field is the parameter of a class in the library, and its name alone says nothing: `state`, `command`, `movement`, `dimming_range` are plain numbers, and `mode = 112` is not something anybody types by accident. Every field now says what it is - a **choice with named options** ("on / off", "up / down / stop", "closed / open / tilted", "data telegram / teach-in telegram") or a **number with its unit and range** (°C, %, lx, m/s, 0.1 s steps for a cover). The tables live in `simulation/core/field_info.py`, next to the encoders they were read from, and the enums of a profile (the modes and priorities of `A5-10-06`) become their options by themselves - two members which share one code are one option whose label names both, because the telegram cannot tell them apart either.
  * **Only the fields which are really read** are offered: the central command writes completely different bytes for switching and for dimming, a weather station reports either wind or sun - picking the one decides the other fields, the rest disappear instead of promising a value which is dropped.
  * The free **"Send telegram"** form of the telegram page (expert view, next to the pause button) and the send fields of a device on the control page use the same renderer, so both offer the same names, units and ranges. A profile which can only be decoded says so instead of offering a form.
  * A test sends **every offered option of every profile** - an option which cannot be encoded would be a trap, and this is what would find it.
* **Teach-in telegrams can be sent by hand.** The "Send telegram" form of the live view could only send values; teaching something in meant using the teach-in button of a configured device or the simulation. It offers both teach-in telegrams as its own input modes now - and they run in opposite directions, which the form says instead of leaving it to be known:
  * **profile teach-in** - what a *sensor* sends to announce what it is: 4BS states function, type and manufacturer, 1BS clears the LRN bit, and RPS has no teach-in telegram at all, so a button press *and* its release are sent (the answer says `count: 2`).
  * **ELTAKO teach-in** - what a *sender* sends so that an ELTAKO actuator takes it into its memory, with the four data bytes of the sender profile (`catalog/teach_in.py`) - the telegram the teach-in button of a device produces. Offered for the four sender profiles which have one, and the form shows the data bytes it will send.
  * Both modes offer the **sender profiles the integration teaches in at all** (`EEP_WITH_TEACH_IN_BUTTONS` in `catalog/teach_in.py`), not every profile of the library - and a teach-in has no value fields, just the profile and the address it is sent from.
  * The telegrams are built by the encoders of the **simulation** (`build_teach_in_telegrams`), so a teach-in written by hand, the one of a simulated device and the one of the teach-in button are the very same telegram - only marked as outgoing (`as_outgoing`).
  * `eltako/send_telegram` takes a `mode` (`eep`, `teach_in`, `eltako_teach_in`, `raw`) and answers with `count`; the descriptor of `eltako/send_telegram_form` says per profile which teach-in it has.
* **The teach-in of a device is one button on its card - and a popup which says what it will do.** "This device does not react" is answered by two facts which stood nowhere: which gateway switches it, and with which address. The popup names both, offers the gateways the device can be moved to and does the whole change in one press. What that press is depends on the device, which is exactly what nobody should have to know: a device on the RS485 bus gets the address **written into its memory** (only a FAM14 can write, so it has to be connected), a wireless one **learns it from a telegram** - *Send teach-in* while it is in learn mode. In both cases the address becomes the sender of that device in Home Assistant, because otherwise the integration would keep transmitting the old one.
  * It replaced the dropdown which sat on the card itself: the current gateway, the address it hands out and the sentence which says what happens are what makes this usable, and none of that fits next to the state of a device. The card stays a card - a button, and the rest in the popup.
  * The button is only where the choice is real: not on a sensor (nothing switches it), not on a device out of `configuration.yaml` (it is changed there), and not when the installation has no gateway which could take the device over. A wireless device is only offered the gateways which transmit; a bus device can also stay on its bus, where the local senders `00-00-B0-xx` apply.
  * **The toolbar of the simple view lost two buttons**: *Search devices* - it is step 2 of the setup instruction, which is where somebody looks for it - and the teach-in dialog which briefly sat next to *+ Add device*. A search which can be started from three places looks like three different searches.
* **An actuator whose sender is missing offers to teach it in.** The control page reads out of the device memory whether the sender of Home Assistant is really in it (`sender_taught_in`, from the bus scan) and puts a **"teach in (missing)"** button in that row - without that sender no command ever arrives, which is the single most common reason for a device which does nothing. One click does what that kind of device needs: a device on the RS485 bus gets the sender **written into its memory** (`eltako/devices/teach_in`, the procedure of the EnOcean Device Manager, no hardware to touch), a wireless actuator gets the **teach-in telegram** it takes its sender from while it is in teach-in mode. Where nothing is known about the memory the button is offered quietly; where the sender is in it, no button appears.
  * The teach-in button **entities** are no longer listed on the control page: they carry the name of their device and do the same thing, so of two rows called "FSR14_4x ch1" the first one was a "Press" which explained nothing. The toolbar brings them back, and `enable_teach_in_buttons: false` removes them for good.
* **Every device can be sent a telegram by hand** - on the *Control* page, next to its normal controls: "telegram&hellip;" opens the values of its profile as input fields, prefilled with a usable start value, and sends them. Which telegram that is follows from the configuration: an actuator gets the profile of its **sender** (a relay does not listen to its own address - `A5-38-08` from `00-00-B0-01` is what switches it), a sensor or a contact its own profile, so a temperature of 21.5 °C or a rocker press can be produced without any hardware. It is the same encoder the simulation and the free send form use, so a hand written, a simulated and a real telegram are built by one piece of code.
  * The start values come from the profile, not from a row of zeros: `A5-04-02` opens with 21 °C and 45 %, `A5-38-08` with the switching command, `A5-10-06` with its mode and both temperatures - a form which can be sent as it is. A weather station (`A5-13-01`) needed a start value of its own: it sends two different telegrams and only `identifier` says which, `0` cannot be encoded at all.
  * A profile which the library can only **decode** offers no form instead of one which always fails - `A5-09-0C`, the air quality profile of the FLGTF, has no encoder. The descriptor says so (`sendable`), and a test insists that this flag tells the truth for every profile and that no *other* profile silently joins that group.
  * Tests pin the whole point of it: every EEP of the device catalog has fields **and** a start value per field, the start values really produce a sendable telegram, an actuator row offers the sender profile, a sensor row its own - and the rendered form carries the input fields and the send button.
* **On the *Control* page the device stands above its buttons.** The rows came in the order of the entity ids, so of the two rows called "FSR14_4x ch1" the first one was the **teach-in button** with its single "Press" - the light with On/Off stood fourteen rows further down, behind every button of the installation. That reads like the relay cannot be switched and the dimmer has no brightness at all. Inside a room the rows are now ordered by what they are for - lights, sockets, covers, heating, selections, then the buttons - and every row says its kind next to the name, because two rows of the same name cannot be told apart otherwise. A rendering test pins the order, the On/Off of a relay and the brightness slider of a dimmer.
* **The table of the *HA Entities* page is a table again.** Its rows had stopped being rows: the cells sat squeezed against the left edge instead of under the columns of their own head, and On, Off and "telegram&hellip;" stood underneath each other in a stack three rows high. The cause was in a completely different page. The panel puts the styles of **every** page into one `<style>` of its shadow root, so nothing is scoped - and the radio analysis styled `.controls { display: flex; flex-direction: column }` and `.control-row { display: flex }` for its filter boxes, while this page has carried exactly those two names on its `<tr>` and its `<td>` all along. Two `display: flex` and the table was no longer a table. The radio page now calls them `.radio-controls` / `.radio-control-row`.
  * **A test keeps the pages out of each other's stylesheets.** It resolves the css of every page the way the panel does (the shared constants of `lib/` are left out) and insists that each rule is anchored to at least one class no other page uses in its markup: `.type-chip.on` is fine, a plain `.controls` is not. The handful of rules which really do style shared markup are listed with their reason instead of being invisible.
  * While it was open: the table also got the card of `.table-wrapper` and a head, like every other table of the panel - it was the only one rendered as a bare `<table>`, so it sat on the page background without a border and its four columns carried no names.
* **Devices created in the web ui count as known everywhere.** The telegram analysis, the bus member view and the teach-in of the HA senders read the devices out of `configuration.yaml` only, so on an installation configured entirely in the web ui - which is what this version aims at - they saw nothing. The visible consequence: the **sender** addresses of those devices were unknown, and a sender is what Home Assistant transmits with. Every command it sent came back as the telegram of an unconfigured address and was offered on the pages as a **"newly discovered device"** - a FUD14 which switched perfectly was announced as a device to add, with an EEP "confirmed" by Home Assistant's own dimming telegram. On a bus gateway that is not even recognizable by eye: the sender `00-00-B0-01` appears on the wire as base id + offset (`FF-A2-24-00` + `00-00-B0-01` = `FF-A2-D4-01`), which reads like a device of its own. All three now read both sources through `get_devices_of_gateway()`, like the configuration check and the platforms always did.
* **The search of the simple view programs the actuators, not only the configuration.** A bus actuator only reacts to sender addresses which are in its memory - a device which was just found would be listed in Home Assistant and do nothing when it is switched. So the search writes them itself, right after it added the devices: the FAM14 which can write is connected in that moment, the bus is free again, and asking for a second button afterwards would be a trap for exactly the installation this search exists for. What an actuator refuses (a full memory, no answer) becomes a warning of the run instead of turning the whole search into a failure.
* **A bus scan which breaks off is continued where it stopped**, up to three attempts. Reading a bus takes minutes, and it can end in the middle for reasons which have nothing to do with the position being read: the serial connection dies, the port throws, the gateway goes quiet for a moment. Starting at position 1 again would read everything a second time - so the positions which are done are remembered and the next attempt visits only the rest. The counters say which attempt it is ("attempt 2/3"), because numbers which start low again otherwise read like a scan which lost everything.
* **The device table says who may switch each actuator.** A new column *Taught in* lists every sender which is in the memory of that device, each named by the gateway it belongs to - Home Assistant on this bus, a FAM-USB, a LAN gateway - and a sender which belongs to no configured gateway is shown as what it is instead of being hidden: a wall switch taught in with the PCT14 lives in the same memory. That column answers both directions of the question which costs the most time on a real installation: why does this light react to that switch, and why does it not react to Home Assistant.
  * **Single entries can be removed.** The `×` next to an entry clears exactly that memory line - the same thing the PCT14 does. The line is read again first and only cleared when it really still holds that sender, so a page which is a few seconds out of date cannot delete what moved into that line meanwhile; an entry whose memory line is unknown is shown but not offered for deletion. The stored memory image follows the write, so the table is right immediately instead of after the next bus scan.
* **"open device" is called "details" now - and stays in the panel.** On the *Devices* page the bus headings, the wireless gateway rows and a bus position with a configured device carried a button which jumped straight into the device page of Home Assistant: it left the panel for a page nobody had asked for, and in the [standalone runtime](docs/standalone/readme.md) it led nowhere at all. They open the **same popup** every other "details" of this ui opens (`frontend/lib/details.js`) - for a gateway: connection, port, base id, protocol, baud rate and how many devices talk through it; for a bus position: the device which sits there. The way into Home Assistant is one button **inside** that popup, offered where that page exists. So the answer to "what is this?" comes without leaving the page, and the jump is a decision instead of a surprise.
* **The add / edit form of the device page is a popup.** It is opened from all over that page - the toolbar, an unconfigured bus channel deep inside a bus section, an address which only sent telegrams, the details popup of a device - and as a block above the table it appeared where nobody was looking: pressing *edit* on a row far down the list scrolled the form into view, and after saving the row had to be found again. Now it opens in front of the page, which keeps its scroll position and its tables, and it closes the three ways every popup of this ui closes: the ×, *Cancel*, a click next to it. It is the same shell the details popup uses (`renderModal` in `frontend/lib/details.js`), so there is one popup in this ui and not a second one which looks almost like it.
* **Writing shows what it is doing and what is in there.** A teach-in writes a discovery and up to one memory line per actuator, which takes a while - so it has counters like a bus scan now ("actuator 3/14 - 00-00-00-05, 2 written"), with the same progress row and the same cancel button. And under every bus stands **who is already in the actuators**: one tag per gateway with "12/14", green when it is complete. A position whose memory was never read counts as **unknown**, not as missing - "not programmed" and "not looked at" are different answers, and only one of them is a reason to press a button.
* **The search of the simple view programs the connected wireless gateways as well.** Not only the sender addresses Home Assistant uses on the bus, but those of every connected FAM-USB, USB300 or LAN gateway - written while the FAM14 is there, because afterwards nobody can write them anymore. That is what makes the promise of the note above real: read and program once with the FAM14, then operate the installation with whatever is convenient. The result says how many addresses were written; what an actuator refuses (a full memory, no answer) is a warning of the run, not a failed search.
* **The senders of another gateway can be written into the actuators while the FAM14 is connected.** On the bus of a FAM14 (page *Devices*) there is a dropdown with the wireless gateways and a **program** button: every configured actuator gets the address of that gateway - its base id plus the last byte of the actuator address (`00-00-00-04` behind `FF-C0-02-00` becomes `FF-C0-02-04`), the rule the EnOcean Device Manager writes as well. Without it an installation cannot be moved from the FAM14 to a FAM-USB, a USB300 or a LAN gateway: a transceiver only transmits senders out of its own base id range, and only a FAM14 can write them into a device. The existing entries stay untouched - the actuator keeps reacting to what it reacted to before.
* **Which gateway switches a device is a choice now - per device, and it does both halves of it.** An actuator only reacts to the sender addresses in its own memory, and a transceiver only transmits senders out of its own base id range: an installation which is moved from the FAM14 to a FAM-USB needs the new address **in the actuator** *and* as the **sender of that device in Home Assistant**. Doing one without the other gives a device which is configured, listed and dead - so one command does both (`eltako/devices/sender_gateway`, `config/sender_gateway.py`), and it is offered where somebody stands when a device does not react: as a **"switched by"** picker in every actuator row of the expert device table and on every actuator card of the simple view.
  * **A bus actuator** gets `base id of the chosen gateway + the last byte of its own address` written into its memory - the rule of the EnOcean Device Manager. Only the addresses which are really missing go onto the bus: an actuator which already carries the one it is being switched to is changed in Home Assistant alone, which is why moving *back* to the bus (the local `00-00-B0-xx` of the FAM14, the default) needs neither a connected FAM14 nor a lock on the bus.
  * **A wireless actuator** has no memory anybody can write into - it learns the address which is sent to it while it is in teach-in mode. So there the picker is followed by a **teach in** button: the teach-in telegram of that profile goes out **through the chosen gateway** and its address becomes the sender of the device. Which address it is, is picked instead of derived: the offset the current sender has inside the range of its old gateway is kept (`FF-AA-80-05` becomes `FF-C0-02-05`), otherwise the first address of the new range which no other device already sends with.
  * **Nothing is switched over on paper.** A device whose actuator refused the write keeps its old sender and is named in the result, a device out of `configuration.yaml` is left alone (it is changed there) and said so, and an actuator outside the 128 addresses of a base id is reported instead of silently skipped.
  * **Step 4 of the setup instruction does it for the whole installation**: pick the gateway which is to operate everything from now on and every bus actuator is switched over in one go - the step which has to happen while the FAM14 is still connected.
* **The simple view says which gateway is needed for what - as four steps.** It is the one thing about an ELTAKO bus which cannot be guessed from a user interface, and it used to stand there as three paragraphs of prose which nobody reads twice. Now it is a numbered instruction on the start page: **1.** connect the **FAM14** by USB - only it reads the memory of the actuators and writes into it. **2.** press *Search devices* - it finds the gateway, reads every bus, adds what it recognises and writes the senders of Home Assistant into the actuators, without which nothing reacts to a command. **3.** check the list below and add with *+ Add device* what could not be identified for sure. **4.** optionally switch to an **FGW14-USB or a wireless gateway** for everyday use - running permanently on the FAM14 works technically but can be less stable, and a wireless gateway needs its senders programmed **while the FAM14 is still connected**. A step which is already done carries a checkmark instead of its number, so the list doubles as the progress of the setup instead of being a text to read again on every visit. **Two of the steps carry the button which does them**: the search sits in step 2, and step 4 has the gateway which is to operate the installation from then on - a step which only says what to press somewhere else is a step people get wrong.
  * It is called **Initial Setup**, stands at the **very top** of the simple view - above the gateways and the devices, because it is the first thing a fresh installation needs - and it **folds away**. Folded it is one line with the progress ("3/4"), and it stays folded: the state lives in the browser (`localStorage`), so it survives a reload, a page change and the redraws this page does on every state change. A fresh browser gets it folded out.
  * **Every gateway is in the list of step 4**, the ones on the bus included - not only the wireless ones. Whichever gateway is to carry the installation, Home Assistant has to send with **its** addresses, and that half is a change of the configuration in either direction: away from the FAM14 it is `base id + last byte of the actuator address`, back onto the bus it is the local `00-00-B0-xx` again. Offering only the wireless gateways made the way back invisible, although it is the way out of every wrong choice. The gateway which carries the installation right now is preselected, so the list says what is set instead of proposing a change nobody asked for.
  * **Written is only what is missing.** An actuator which already carries the address - the memory image of the last bus scan says so - is switched over in Home Assistant alone. A run in which nothing is missing therefore touches the bus not at all: no lock, no minutes of waiting, and **no connected FAM14**. That is what makes the way back usable at all, because the local senders have been in the memories since the search; an installation which runs on an FGW14-USB can move back onto the bus without plugging the FAM14 in again. Where an address really is missing the FAM14 is still required and said so - the button is no longer disabled for the cases which do work. A memory which was never read counts as missing, and the actuator checks it itself before anything is written.
* **There are release candidates now** - a version like `2.2.0rc1` which can be installed and used like a release, but is not one. It is published as a github **pre-release**, so HACS hides it until *show beta versions* is switched on for this repository: nobody gets it by accident, and an installation which only takes releases stays where it is. On PyPI the same marker makes it a pre-release for pip, so `pip install eltako-enocean-tool` keeps installing the last finished release and only `--pre` takes the candidate.
  * **It is visible in the running integration**, not only in the release notes: the version in the header of the web ui carries a `pre-release` tag on every page, and the *About* page says what that means, that it can contain bugs a release does not have, and how to get back to a release. A tester should never have to remember which version they are on.
  * The [build pipeline](.github/workflows/build_package.yml) refuses both ways to get it wrong: a version with a marker on a release which is *not* marked as a pre-release (HACS would offer it to everybody), and a finished version on a release which *is* marked as one (nobody but a beta tester would ever see it). How to create one: [installing a specific version or branch](docs/install-specific-version-or-branch.md).
* **The "Eltako" lettering stands as a watermark behind every page** - large, centred and barely a shade away from the page background, the way a letterhead carries it. It is the lettering of the official logo without the blue square around it (`img/eltako-watermark.svg`, cropped to its bounding box) and it is drawn as a **css mask** filled with the brand colour, not as a fixed grey image: on a dark theme it switches to the lightened blue, so it stays the same faint shade instead of disappearing. It sits behind the content (`.shell::before`), never scrolls with the page and takes no clicks; the url is handed to the stylesheet as `--eltako-watermark`, because a relative url inside it would be resolved against the Home Assistant document instead of the frontend folder.
  * **The tables are slightly translucent** so it shows through them - they are the largest surface of the page and would otherwise cut the lettering in half. Their card colour is *mixed* with transparency (`color-mix`, 60 %), so a custom or dark theme keeps its own surface - and 60 % is what really makes the lettering readable through them: the watermark is 5 % strong, so a nearly opaque table leaves a difference of one percent, which exists in the css and not on the screen. The text of the table is opaque and keeps its contrast. The sticky table head stays opaque on purpose: the rows scroll underneath it and would ghost through a translucent one.
* **One silent bus position no longer ends the whole scan.** `eltakobus.error.TimeoutError` shares only its *name* with the builtin - it inherits from `Exception`, so `except TimeoutError` never caught it, and the library raises exactly that whenever the gateway answers with an EltakoTimeout telegram ("the addressed device did not answer"), which is the normal reply for a gap in the bus or for an answer which arrived damaged (`ParseError: No preamble found`). The scan then died at that position and everything behind it stayed unread - looking exactly like a scan which hangs. Every position is guarded now: a position which does not answer, or whose answer cannot be read, costs that position and is named in the log; the rest of the bus is read.
* **A bus operation can be cancelled - and the bus is released even when it cannot be reached anymore.** A scan reads every position and every memory row of an RS485 bus; that takes minutes, holds the bus and queues every command of Home Assistant meanwhile. If such a scan hangs - the serial write runs into a timeout and its thread never reaches its own cleanup - the bus stays locked, nothing switches, and from the outside that looks exactly like a scan which is simply slow. The web ui now has the way out: **cancel & release bus**, in the activity banner of every page and next to every bus on the device page.
  * **It does two things, because two different failures have to be cured.** The running loop is asked to stop between two bus requests - the clean end, which unlocks the bus in the library and lets reception continue. And the lock is released **regardless**, so the commands which were waiting go out immediately instead of being dropped after 20 seconds.
  * **It can be pressed at any time**, also when nothing appears to be running. That is the point: a hanging operation and an idle bus are indistinguishable from the outside, and a button which is disabled exactly when it is needed is no button. When nothing was running the answer says so instead of pretending to have fixed something.
  * **A cancelled operation cannot take the bus away from the next one.** The thread of a hanging scan runs its `finally` whenever its serial call finally returns - minutes later, when somebody has long started a new scan. Every acquisition therefore carries a generation number and a release which names an old one is ignored.
* **The simple view shows one progress bar instead of two.** While devices are searched, the activity banner of the panel stands directly above the white card of the start page and already lists every bus with its counters - the card below repeated the same bars a few pixels further down, which reads like two operations instead of one. The card keeps its words (what is happening, that the devices do not react meanwhile, how many devices were found so far), the bars belong to the banner.
* **The web ui shows the log of the integration** - new page *Logs* in the expert view. The answers this integration produces are in the log ("did the command go out?", "why did the scan stop?", "which telegram could not be decoded?"), and the log is the hardest thing to reach: file access or the Home Assistant log viewer, mixed with every other integration. The records of the `eltako` logger are now additionally kept in a ring buffer in memory and shown here - newest at the bottom like `tail -f`, with the time to the millisecond, the level, the child logger and the traceback of an error, filterable by level and by text (the search runs in the backend, so it finds records which are not on screen) and downloadable as a text file.
  * **The log level is set on the same page.** A log which does not contain the answer is worth nothing, and switching to `debug` meant editing `configuration.yaml` and restarting until now. Here it takes effect immediately, is remembered across restarts, and `inherit` gives it back to the `logger:` section of Home Assistant. Deliberately *not* through the normal settings path: that reloads every gateway config entry, which closes the serial ports - the last thing anybody wants while they are debugging a bus.
  * Nothing is redirected: the buffer is a handler **next to** the ones Home Assistant installed, so the log file keeps everything it had. The page says how many records already fell out of the buffer instead of pretending its oldest line is the beginning.
* **While a bus scan runs, nothing else talks on that bus.** A scan, the teach-in of the HA senders, the reading of the device memories and the base id request of a FAM14 all lock the RS485 bus and switch reception off while they ask every position in turn - and a switch command which went onto the wire in between corrupted exactly those answers: positions came back empty, devices looked missing, the memory image was incomplete, and the cause was invisible because both sides looked like they had worked. The gateway now hands the bus to one operation at a time (`try_acquire_bus()` / `release_bus()`, `with gateway.exclusive_bus_access(...)`).
  * **Commands wait instead of disturbing.** A telegram which Home Assistant wants to send while the bus is busy - a light, a cover, a simulated device on that gateway - is queued and sent the moment the bus is free, so a light switched during a scan still goes on afterwards. Only what waited longer than 20 seconds is dropped rather than arriving minutes late, and the log says how many were dropped: a cover which starts moving long after the click is worse than one which did not move at all.
  * **A second operation is refused, not queued.** Two scans, or a teach-in during a scan, are a mistake and not a queueing problem, so they are answered with `already_running` and the name of what is running. The bus is taken **before** the scan thread starts - the old check-then-start left a window in which two clicks in the same moment both passed. A device test does not start at all while the bus is busy: it measures answer times, which a queued telegram would falsify.
  * **The web ui says what is going on.** The bus scan buttons of a gateway are disabled with the reason ("scanning bus", "teaching in the senders") instead of the fixed "scanning bus...", because it can be the teach-in or the base id request as well; `eltako/bus/members` delivers it per gateway (`busy_with`).
  * It is all **per gateway**: a scan on the FAM14 does not stop a second gateway from sending. The state is exposed as `gateway.is_bus_busy` / `bus_busy_reason`, and the event everything used to look at (`_reading_memory_of_devices_is_running`) is still set and cleared with it.
* **The standalone runtime can be installed with `pip install eltako-enocean-tool`** instead of cloning this repository, a `pip install -r` and remembering to start it from the right folder. The package contains the runtime **and** the integration - the two are the same program, one imports the other unchanged - so `eet serve` works in any folder on a laptop, a test bench or a build server which never saw this repository. Home Assistant is unaffected: there the integration is still installed by HACS, and the pip package is the runtime which works *without* Home Assistant. A [pipeline](.github/workflows/build_package.yml) builds it on every push, and a published GitHub release uploads it to PyPI ([packaging](docs/standalone/packaging.md)).
  * **The wheel is proven to work before it can be released.** Building a package which imports fine in its own repository and is broken after `pip install` is the normal failure of this kind of change, so the pipeline installs the built wheel in a clean environment **without** the repository and boots it: the shim wins over `homeassistant`, the integration imports, the files it reads from disk (the whole web ui, the catalogs, the translations, the Grafana dashboards) are really in the wheel, and `eet --demo devices` produces the entities of the demo installation. On linux 3.12, 3.13 and 3.14 and on windows and macos - there the standalone runtime is the only way to reach a USB gateway natively, so a package which is broken there is a broken feature.
  * **One version for both.** `pip install eltako-enocean-tool==2.2.0` has to give the integration of version 2.2.0, so `manifest.json` and `eltako_standalone/__init__.py` are bumped together; a test compares them, the pipeline checks them again before it builds and refuses a release tag which does not belong to the version.
  * `custom_components` stays a namespace package (no `__init__.py`) and the shim is not one at all, so an installed wheel merges with a `custom_components` folder which already exists elsewhere instead of shadowing it, and `import homeassistant` still only resolves to the shim after `install_shim()` - never by accident.
  * **The package is named after what it is**, not after what it is not: *standalone* only means something next to Home Assistant, and whoever installs it with pip does not use Home Assistant. `eltako-enocean-tool` says installation, protocol and purpose, and *tool* keeps it distinguishable from the [EnOcean Device Manager](https://github.com/grimmpp/enocean-device-manager), which covers the same ground as a desktop application and is developed further - two names which cannot be confused are worth more than a version relationship which has to be explained in every issue. The command is `eet`, with `eltako-enocean-tool` next to it because three letters are cheap and taken elsewhere (`/usr/bin/eet` of the EFL data tool). The import package keeps its name, `python -m eltako_standalone` is unchanged.
* **The web ui is called ELTAKO EnOcean Tool** - the same name as the pip package, in the sidebar of Home Assistant, in the heading of the web ui and in the browser tab of the standalone runtime. The dash of "ELTAKO - EnOcean" made two things out of one name. The heading lives in the frontend and the sidebar entry in `const.py`; a test compares them, so one of them cannot be renamed alone.
* **The web ui of the standalone runtime listens on port 8124** instead of 8123 (`serve --port` still takes any port). 8123 belongs to Home Assistant, and sharing a port means sharing the origin in the browser: the service worker of the Home Assistant frontend stays registered for `localhost:8123` and keeps serving its cached app shell, so the standalone web ui looks like a Home Assistant which never finishes starting - a confusing bug to chase, and one which only appears on the machine where both were opened once. A test pins the default.
* **The integration can be tested without any hardware**: a gateway which carries `simulated: True` in its configuration is a normal gateway of a real type - a FAM14, a USB300, a LAN gateway - with an id, a base id, a config entry and entities; only its connection is not a serial port but the new [simulation](docs/simulation/readme.md). Behind it sit virtual devices whose reported values are defined by hand and whose telegrams are triggered on demand. They are injected exactly where a real gateway hands over what it read from its port, so everything behind the gateway is exercised unchanged: entity states, telegram recording, statistics, device activity, the bus event and the timeseries export.
  * **A starter set in one click** (page *Simulation*, expert view, or `python -m eltako_standalone simulate starter`): the three kinds of gateway this integration talks to - a LAN gateway, a USB ESP3 stick and a FAM14 on the bus - each with the devices an installation actually consists of: light, dimmable light, cover, heating/cooling, temperature and humidity, motion, a 4-way wall switch and a window contact. The addresses follow the real hardware, so the address validation stays meaningful: a simulated bus gateway hands out local addresses (`00-00-00-xx`) with senders at `00-00-B0-xx`, a simulated transceiver wireless addresses inside its own base id range (`FF-C0-xx-xx`).
  * **The devices are found like real ones.** A simulated device is a candidate of the [plug & play detection](docs/plug-and-play/readme.md) - the most reliable one, because it states its platform, its EEP and (for an actuator) its sender instead of being guessed - so *Search devices* takes it over into the configuration. The bus of a simulated FAM14 is not read: there is no device memory behind it, and running into that timeout would only make the detection look broken.
  * **Commands are answered.** Switching a simulated light really turns the entity on: the command Home Assistant sends is decoded and the actuator reports back the status telegram its real counterpart would send - a relay reports on/off, a dimmer its brightness, a cover the end position it reached, a heating actuator the target temperature it acknowledges. One class per kind (`simulation/core/actuators.py`), so another one is a small addition.
  * **Values and telegrams by hand.** Every device row on the *Simulation* page has one input per value its profile carries and a *Send telegram* button. The values are stored, so the device keeps reporting them until they are changed again.
  * **Devices can send on their own.** Every device carries an interval (1 s … 24 h): *Start* and it repeats its telegram like a real sensor which reports every few minutes - which is what makes the telegram rate, the statistics, the activity tracker ("has this device reported lately?") and an automation reacting on a value testable at all. One timer per device (`simulation/scheduler.py`), applied the moment the number changes, stored with the device and started again after a restart; the page counts how many devices are sending.
  * **Every device can announce its profile** with one button, and it announces it the way its profile family does: 4BS sends the real teach-in telegram which names function, type and manufacturer (the telegram analysis marks such an EEP as *confirmed*), 1BS a learn telegram with the LRN bit cleared, and RPS - which has no teach-in telegram at all - a button press with its release, exactly what teaching in a rocker switch does. The button says which kind it uses and the result line says what was sent.
  * **Any sender can be taught into a simulated actuator** - it has a memory like a real one. A rocker switch, a central command, a second switch in another room: every sender which was taught in may switch it, one sender can control several actuators, and the address field offers the devices which reported lately as suggestions. That includes **real** hardware: every telegram of the installation is published on the global telegram bus, so a real wall switch behind a real FAM14 can switch a simulated light - press it once, pick its address, done.
  * **The whole simulation can be deactivated** with one button at the top of the page (`simulate deactivate` on the command line). Then nothing of it exists in Home Assistant anymore: every simulated device is removed from the configuration - its entities and its device entry disappear - and the config entries of the simulated gateways are removed as well, so a deactivated simulation cannot be used, neither by an automation nor by accident. Nothing is lost: the integration keeps every gateway, device, value, taught-in sender and interval, they can still be created, changed and removed, and activating puts all of it back. The state is stored and survives a restart (the standalone runtime does not set those gateways up again either).
  * **A virtual device can also sit on a real gateway.** Its telegrams are then really transmitted, so a simulated wall switch switches a real actuator - and its addresses derive from the base id of that gateway, because a wireless transceiver only sends senders of its own range (a real bus gateway hands out local addresses instead). The simulation page offers the real gateways as hosts and marks such a gateway as a real one.
  * **Both teach-in telegrams** can be sent, and they are not the same: the *profile teach-in* is what a sensor sends to announce what it is (4BS variation 2 with function, type and manufacturer; 1BS a learn telegram; RPS a button press), the *ELTAKO teach-in* is what a sender sends so that an actuator takes it into its memory (`E0 40 0D 80` for A5-38-08 and so on, from the sender address) - the telegram the teach-in button of a device in Home Assistant produces. Both have their own button, and the payloads come from `catalog/teach_in.py`, so there is one source for them.
  * **The telegrams are sent by the backend**, not by the browser: every interval is a timer inside Home Assistant. The page can be closed, the simulated devices keep reporting - which is what a test running over hours needs.
  * **The gateway itself can report its base id** with one button: the info telegram (`8B 98`) a real FAM14 or ESP3 stick answers with when it is asked after connecting - which is where the base id sensor, the validation of sender addresses and the stored configuration of a gateway created in the web ui get it from. A simulated gateway reports it on connect as well, so that path is no longer a blind spot of a hardware-less test.
  * **A simulated device is marked everywhere** - the device table, the hierarchy, the device cards of the simple view and the gateway tiles of the overview all carry a `⚗ simulated` tag, and the backend delivers the flag (`simulated`) with every device and every gateway. Every recorded **telegram** carries it too, so the live view marks a simulated telegram and the flag ends up in the CSV export, in the log file and in the InfluxDB export - a recording made while testing can still be told apart from a real one afterwards. A simulation which can be confused with reality is worse than none.
  * **All logic is in python**, so the web ui and the command line do exactly the same thing: `simulate starter|list|gateway|device|set|trigger` of the standalone runtime and the eight `eltako/simulator/*` websocket commands both call `simulation/service.py`. `simulation/core/` imports no Home Assistant at all - it can be moved into a library of its own, and a test insists on it. The generic EEP encoder lives there now as well and is shared with the "send telegram" form, so a hand written and a simulated telegram are built by the same code.
* **The integration is grouped into subpackages** instead of 34 modules in one flat folder. Only what Home Assistant looks up by file name stays at the top of `custom_components/eltako/` - `__init__.py`, `const.py`, `config_flow.py` and the entity platforms; everything else moved to where its job says it belongs: `core/` (startup, gateway, entity base class, websocket api), `config/` (schemas, yaml and ui configuration, import, check), `catalog/` (what is known about devices, and the help compiled from it), `observation/` (telegram log, bus members, activity, timeseries export), `tools/` (port scan, plug & play, device tests, grafana sync) and `simulation/`. Two modules were renamed on the way, because their name pointed at the wrong thing: `device.py` &rarr; `core/entity.py` (it contains `EltakoEntity` and stood between `device_config`, `device_catalog` and `device_tests`) and `eltako_integration_init.py` &rarr; `core/integration.py`. Nothing about the runtime behaviour changed - the moves are `git mv` plus imports.
  * The grouping is the one [the architecture guide](docs/architecture/readme.md#the-layout) already described, so the folder tree and the document now say the same thing. Every subpackage `__init__.py` lists its modules with one line each, which is the shortest answer to "what is in here", and the guide has a table for the reverse question: which group does a new module belong in.
  * `INTEGRATION_DIR` in `const.py` is the one place which knows where the package lies. Four modules used to resolve `manifest.json`, `docs_index.json`, `frontend/` and `grafana/` from their own `__file__` - which silently points at the wrong folder as soon as a module moves.
  * `EEP_WITH_TEACH_IN_BUTTONS` left `button.py` for `catalog/teach_in.py`: which sender EEP can be taught in is a property of the EEP, not of a button entity. `supports_teach_in_button()` and `get_teach_in_payload()` accept the EEP class as well as its name (`'A5-10-06'`), so config checks, the help catalog and the web ui can use the same table.
  * Three tests hold the structure in place: `test_no_undefined_names.py` scans the subpackages as well now (it only ever looked at the top level, and found two undefined names on its first recursive run), and `test_architecture_doc.py` fails when a subpackage is not explained in the guide or when a module appears at the top level which Home Assistant does not load by name. `test_readonly_entity_properties.py` resolves who actually derives from an entity base before it complains about `self.state = ...` - a plain model class may own an attribute of that name.
* **The web ui has two views: simple and expert**, switched with one small button at the right end of the navigation bar. The choice is stored in the browser, so a reload and the next visit open the same view again. Home Assistant starts in the **simple** view, the standalone runtime (a tool for installation and development) in the **expert** view. See [docs/web-ui](docs/web-ui/readme.md).
  * **Simple** is the new page *My devices* (`pages/home.js`): every device as a card, grouped by room - name, kind, current state, and for lights, sockets and covers the buttons to switch or move them. Renaming a device and moving it to another room is a two field form, removing it is one button. What a user does not need to see - EEPs, bus positions, base ids, telegrams - is not on it.
  * **Add device** in the simple view asks only for what cannot be guessed: kind of device, model (fills in the EEP from the device catalog), address, name and room. The other fields of the platform keep their default, so a device created here is exactly what the expert form would have produced. The **sender address** of an actuator is suggested automatically - a bus position gets `00-00-B0-xx` (the convention of the automatic detection and of the EnOcean Device Manager), a wireless device the next free address out of the base id range of its gateway - and stays editable.
  * **"Search devices"** starts the [plug & play](docs/plug-and-play/readme.md) detection incl. re-reading every bus: gateways on the serial ports and in the network, the actuators on their bus and the sensors taught into them. The page shows the progress and afterwards in plain words what was found, added or needs a decision. Devices which sent a telegram but are not configured yet are offered as cards with a single "+ add" (profile and model come from the backend suggestion).
  * **Expert** is the panel as it was - overview, devices, live telegrams, statistics, tests and settings. A page declares which views it appears in (`modes`, default: expert only); *Control*, *Help* and *About* are in both. A bookmarked url wins over the stored view: `/eltako#/telegrams` switches to the expert view by itself.
  * The device list of the backend carries the **entity ids** of every device now (read from the live entities, not from the telegram statistics), so the simple view shows states even when telegram recording is off. Info fields which describe a device instead of measuring something (event id, address) are marked as such and left out there.
* **Installing needs no input at all** - no gateway, no serial port, no `configuration.yaml`, no restart. *Add integration &rarr; ELTAKO* offers "set up and detect my gateways automatically" as its first option and creates an entry which carries **no gateway**: it is the integration itself, which brings the web ui and the detection with it (new `CONF_HUB` entry, handled by `async_setup_hub_entry`). Right after it was added one [plug & play](docs/plug-and-play/readme.md) run starts: the free serial ports are probed, LAN gateways which announce themselves via mDNS are picked up, every gateway which is identified beyond doubt gets its own config entry, its bus is read and the devices which are unambiguous are added. The overview page draws that run live.
  * The run happens **once**, requested by the config flow through a flag which the setup consumes - repeating it on every restart would lock the RS485 bus for minutes each time. Whether the detection keeps running afterwards is the setting `plug_and_play` as before.
  * A gateway which **cannot be identified** - an FGW14-USB is indistinguishable from any other serial adapter, a LAN gateway which does not announce itself cannot be found at all - is added on the overview page of the web ui ("+ add gateway", the form which already existed), or in the yaml. Neither the automatic nor the manual way needs a file.
  * The two manual paths of the config flow stay: picking up a gateway which is declared in the configuration but not set up yet, and defining one in the wizard. The wizard is what a second "Add integration" leads to once the integration itself is set up.
  * Everything which iterates the config entries already skipped an entry without a gateway description, so a gateway-less entry passes through; unloading it and deleting a device "of" it are handled explicitly.
* **Adding the integration asks nothing at all anymore.** *Add integration &rarr; ELTAKO* used to open a menu whose first entry was "set up and detect my gateways automatically"; that is now simply what installing does, so the menu entry is gone and the dialog is over the moment ELTAKO is picked - the panel is in the sidebar, the detection is running. Setting the integration up is not a decision, and an option which is always the right one is a question without an answer. *Add integration* becomes a menu only once the integration is there, and then it is about **gateways**: picking up one declared in `configuration.yaml` which is not set up in Home Assistant yet, or adding one by hand. This matters more than one saved click: Home Assistant loads a custom integration **only** when it has a config entry or when its domain is in `configuration.yaml` (`bootstrap._get_domains()`), so copying the files and restarting runs none of its code and no panel can appear. Adding it is what loads it, therefore that step has to be as short as it can be.
  * For everyone who prefers files, the shortest configuration is now **one line**: `eltako:` with nothing under it is accepted (it used to fail validation - an empty yaml section arrives as `None`, which the dictionary schema rejected). That single line loads the integration and brings up the web ui; gateways, devices and settings are configured there.
* **The web ui opens itself the first time.** Installing the integration asks for nothing, so the moment the dialog closes the place where everything is configured is a sidebar entry nobody has seen yet - Home Assistant now navigates there once, on its own. A very small module (`frontend/eltako-onboarding.js`) is registered with the Home Assistant frontend while that redirect is pending; it asks the backend whether it is still open (`core/onboarding.py`), and the first browser which asks gets it - the flag is flipped in the same call and the module is unregistered again, so several open tabs cannot fight over it and a reload does not repeat it. The flag lives in the config entry, so installing from a terminal and opening Home Assistant the next morning still leads into the web ui, while a restart never does it twice. It waits for the "integration added" dialog to be closed before navigating.
* **The entry of the integration itself is called "ELTAKO Core" now.** It used to carry the name of the integration, which made it read like a device sitting between the gateways - while it is the opposite: the base component the rest needs. It holds no hardware; it is what makes Home Assistant load the integration at all, and with it come the web ui, the websocket api behind it and the automatic detection. Gateways are the hardware and keep their own entry each, next to it. Existing installations are renamed on the next start, unless the entry was given a name by hand - then it stays. What is *stored* keeps its old wording on purpose (the key in the entry data and the unique id): renaming those would leave an upgraded installation with a core entry which nobody recognises anymore.
* **The web ui disappears with the last config entry.** Removing the ELTAKO entries used to leave the panel in the sidebar until the next restart - a navigation entry of an integration which has nothing on its page anymore, leading into nothing. It is now removed together with the last entry (`async_remove_entry`) and registered again the moment one is added (`async_setup_entry`), so neither direction needs a restart. A `configuration.yaml` with an `eltako:` section keeps it: there the yaml is what loads the integration, entries or not.
* **The web ui can be taken out of the sidebar** without switching it off: the new setting `show_panel_in_sidebar` (group *Web UI*) only removes the navigation entry - the panel stays registered and `/eltako` keeps working, so it can be bookmarked and switched back on. It takes effect immediately, without a restart and without reloading the browser: the panel is re-registered and Home Assistant pushes the change to every open frontend.
* **All general settings are editable on the Home Assistant integration page**, not only in the web ui: *Settings &rarr; Devices & services &rarr; ELTAKO &rarr; Configure* opens a menu with the same groups (general, plug & play, web ui, telegram recording, timeseries export, log levels) and the same fields, because the form is generated from `SETTING_DESCRIPTORS` - a setting added for the web ui appears here as well. Both uis write into the same storage with the same precedence (ui override > `configuration.yaml` > default), and a change takes effect right away. Only values which actually differ from the ones in effect are stored, so saving one form does not silently detach a whole group from the yaml. `enable_frontend` stays out of it for the reason it is locked in the web ui. That closes the loop the sidebar switch opens: even with the panel hidden, everything remains configurable from Home Assistant itself.
* **The web ui is on by default** (`enable_frontend`, was off): install the integration, add it in Home Assistant, and the **ELTAKO** panel is in the sidebar - gateways, devices and all general settings are configured there. Nothing has to be written into `configuration.yaml` for anything anymore, so the option which had to be set before the ui could be reached is gone as a first step. The yaml keeps working and keeps winning for everyone who prefers files; the panel is switched off there with `enable_frontend: False` (still not switchable from the ui itself - an override stored there would win over the yaml and take away the page that could bring it back). The documentation leads with the ui way now, the file based configuration is documented as the alternative.
* **Links between the documents are relative** instead of `https://github.com/grimmpp/home-assistant-eltako/tree/main/...` (44 of them in the readme alone). An absolute link always points at the state of `main`, so every link to a document which was added on a branch was a 404 until that branch was merged - which was the case for the whole plug & play, architecture and device test documentation - and a fork linked back into this repository instead of into itself. Relative links follow whatever branch, fork or checkout they are read in. Absolute stays where it has to: github features (issues, pull requests, commits) have no file behind them, and the help page of the web ui renders inside Home Assistant, where a relative link would point into the Home Assistant frontend. `tests/test_doc_links.py` fails on a `tree/`, `blob/` or `raw/` link into this repository and on a relative link which does not resolve - which surfaced a handful of dead ones (a badge pointing at `github.com/LICENSE`, links into the removed `eltakodevice_discovery/` folder, and two table rows in the gateway documentation whose markdown had been pasted over each other).
* **The list of supported devices and EEPs is generated** (`generate_docs.py`) instead of written down: it is rendered from the device catalog, the platform schemas and the profile registry of `eltakobus` - the same source the help page of the web ui uses - into [docs/supported-devices.md](docs/supported-devices.md) and into the marked block of the readme. A device added to the catalog or an EEP added to a schema shows up there without anyone editing markdown. `tests/test_generated_docs.py` renders them again and fails while a generated file is out of date.
* No Need for defining base id in config file except for FGW14-SUB
  * Entity Ids of gateways change so that base id is not contained anymore
* Reverse Network EnOcean Bridge to be able to connect eo_man.
  * TODO: sending of message does often not work in the beginning
  * TODO: send gateway information frequently
* FAM14 can detect bus devices and report it into eo_man 
* Support for EUL Gateway
* Gateways can be used as repeater inside HA
* Button event ids changed => INCOMPATIBILTIY to older versions
* Button events can be used for e.g. dimming therefore events contains time information when and for how long buttons were pushed
* Created blueprint for dmming and switch lights off and on which trigger by EnOcean switches and not controlled via eltako actuators. You can use EnOcean switches to e.g. controll Zigbee lights from Philips Hue or any other protocol and lights which can be controlled by Home Assistant Automations.
* Connection state fixed: Display information about gateway connection was sometimes displayed incorrectly
* added repeater mode selection field for gateways
* added support for optional area field
* Bus members are detected passively and shown hierarchically (new module `bus_members.py`)
  * polling, status answers and discovery replies of the gateway are aggregated into a table of all bus positions - no bus lock, no active scan
  * models are identified via the library (`discovery_names`, disambiguated by size: FSR14_1x vs FSR14_4x) and enriched with the mapping table of the EnOcean Device Manager: description, suggested EEP/platform and the PCT14 teach-in position (function group / key function)
  * multi-channel devices: follow-up positions are attributed to their physical device (`Pos. 1-4 FSR14_4x`)
  * the device page has a hierarchical view (default): one section per RS485 bus with the physical devices and their channels, unconfigured channels can be taken over with one click; radio devices incl. the wireless gateways are listed under "Radio devices". Several buses stay apart - one section per bus gateway.
  * rows are linked with the Home Assistant device registry: "open device" jumps to the device page (every configured device row has its own "open" button as well)
  * clicking a device highlights its teach-in relations in green (sensor -> actuators and actuator -> taught-in sensors, both directions)
  * devices of a bus gateway which is configured but not set up in Home Assistant are shown at their bus position of the live bus (tagged with their gateway) instead of a second listing - the same physical device never appears twice
* Active bus scan with memory read-out ("scan bus & read memory" per FAM14)
  * own paced scan instead of `request_memory_of_all_devices` of the library: its sleeps are not awaited, which overruns the bus and killed the serial connection with write timeouts on a real FAM14
  * the scan runs in a dedicated thread with its own event loop, so nothing in Home Assistant can delay it, and every request is followed by a real pause - the bus timing stays intact
  * the taught-in senders of every device are extracted from the memory image (`get_all_sensors` of the library): sensor id, key function, channel and target address are shown per device, and the configured HA senders get a "taught in / not taught in" badge
  * the memory image survives the periodic re-enumeration of the FAM14 (a routine discovery reply no longer wipes it)
  * the memory content opens in a side panel on the right ("memory: n senders" per device) instead of cluttering the table
  * taught-in senders which are not configured yet appear in the device list: their EEP is derived from the key function (classification of the EnOcean Device Manager: EEP in the function name, push buttons F6-02-01, ids below 0x1500 are FTS14EM inputs, 00-00-B*.. are the virtual HA senders) - "+ add device" opens the form prefilled, so the device is registered correctly with one click. Wireless senders are listed under "Radio devices", wired FTS14EM inputs under their bus.
  * a watchdog reloads the config entry of the gateway if no telegram arrives after a scan
  * the memory images are persisted in the Home Assistant storage, so the taught-in senders are known right after a restart without scanning again (the scan locks the bus for minutes). Only the scan result is stored - the passively collected counters describe the current session. An image is discarded when the next discovery reply reports a different model or memory size, i.e. when the actuator behind that bus position was actually swapped; images which were not confirmed for a year are dropped. The comparison runs against the persisted (model, memory size) signature and not against the previous discovery reply, because the reply objects do not survive a restart.
* "check & teach in HA senders" per FAM14: verifies the configured sender ids against the device memories and writes missing ones with `ensure_programmed` (bus locked, standard procedure of the EnOcean Device Manager)
* **Plug & play** (new module `plug_and_play.py`, general setting `plug_and_play`, off by default): detects a gateway which was plugged in, reads its bus and adds every device which can be identified without any doubt. Switched on with a checkbox in the configuration, and the same switch sits as a push button on the overview page ("Plug & Play on/off", plus "Detect now" and "Detect + re-read all buses"). See [docs/plug-and-play](docs/plug-and-play/readme.md).
  * **Gateway (serial)**: every serial port which is not used by one of our gateways is probed actively (ported from the `SerialPortDetector` of the EnOcean Device Manager): a FAM14 is recognized because only its adapter echoes back what is written to it, an ESP3 stick (USB300) and a FAM-USB because they answer a base id request. Those three are created including their config entry, so their entities exist a few seconds later. An **FGW14-USB cannot be proven** - the test matches every port which is reachable and does not echo - so it is only suggested with a "+ add" button and never created behind the back of the user.
  * **Gateway (network)**: LAN gateways which announce themselves via **mDNS** are picked up in every run (ported from the `LanServiceDetector` of the EnOcean Device Manager): `_bsc-sc-socket._tcp` with `SmartConn` in its name becomes a `lan` gateway, `_tcm515._tcp` with `EUL` an `eul_lan` gateway - both with the ip address and port from the announcement. A service states its own type and name, which is a positive identification, so those are created. The only exception is `Virtual-Network-Gateway-Adapter`: **this integration publishes it itself** for the EnOcean Device Manager, so creating a gateway for it would connect Home Assistant to itself - it is only suggested. A gateway which is already configured with that address (or host name) and port is skipped. Uses the Zeroconf instance of Home Assistant (now declared as a dependency in the manifest, the reverse bridge used it undeclared before). A gateway which does not announce itself still has to be added once by hand.
  * The detection runs **once a day** by default (`plug_and_play_interval: 1440`, plus once a minute after a restart) and can be set to anything between hourly and weekly, or to 0 for "only when the button is pressed". Probing opens every free serial port and a bus scan locks the bus, so a tighter interval buys nothing - a gateway is plugged in rarely, and for that moment there is the button.
  * A port whose usb descriptor is known but fits no ELTAKO/EnOcean gateway (Zigbee/Z-Wave sticks, ...) is not opened at all; a port without a descriptor is probed, because inside a container only the device nodes are passed through. A stick which another program holds open cannot be opened twice, so it is skipped by the probe itself.
  * **Bus**: a bus gateway gets its bus read once (discovery plus the complete memory of every device - the same paced scan as the button on the device page). Reading it locks the bus for minutes, therefore the periodic check skips a bus which was already scanned; re-reading is the explicit second button.
  * **Devices**: added are only those which are unambiguous - a bus position whose discovery reply names a model which maps to exactly one device class and which the device catalog knows (one device per channel of a multi channel device, sender ids `00-00-B0-<position>` like the EnOcean Device Manager uses), a sender which was found in the memory of a bus actuator (its key function names the EEP) and an address which sent a 4BS teach-in telegram (the telegram states the EEP). Everything else - position not identified, model shared by several device classes, EEP only guessed from the data bytes, actuator which needs a sender to be taught in - is listed as "needs a decision" with its reason and stays a manual step on the device page.
  * Detected devices are stored like devices created in the web ui, so **their attributes can be changed and they can be removed again**. Nothing is written into any device: the sender ids of added actuators still have to be taught in ("check & teach in HA senders").
  * The overview page draws the run as the flow it is: three tiles (gateway &rarr; bus &rarr; devices) with the result of each stage, the stage which is currently running highlighted and its arrow animated, an indeterminate progress bar with the current step, and the switch of the configuration as a real toggle. The report (new gateways, added devices, what needs a decision, warnings) is folded out below it and remembers which block the user opened - the page rebuilds itself every few seconds. Only the brand tokens are used, so a dark or custom Home Assistant theme keeps working; the stacked layout on a phone was verified with a real layout engine.
  * The report is published **while the run is still going**, so the stages fill up live instead of showing the numbers of the previous run. It can be polled with `eltako/plug_and_play/status` (with a machine readable `stage` next to the readable step); a run happens in the background because reading a bus takes minutes. A newly created transceiver or LAN gateway is no longer waited for - only a bus gateway, whose bus is read in the next step.
* **Gateways of the web ui can be edited** ("edit gateway" on their tile), until now they could only be created and removed. Name, type, serial port or host/port, base id, auto reconnect and message delay are changeable and are validated with the same schema as the yaml; description and connection are written back into the config entry and the gateway reconnects with the new settings. The id stays fixed - it is part of every entity id of that gateway. A gateway declared in `configuration.yaml` is not editable here (it wins over the ui anyway) and says so.
* Editing a device in the web ui dropped the settings the **form cannot show**: the schemas support more than the form offers (`cooling_mode` of a climate device, `voc_type_indexes` and `language` of a sensor), and the ui sends exactly the fields it rendered. Saving an imported or hand written device therefore silently lost them. Such a field is taken from the stored device now, while every field the form does offer still comes from the ui - so it can be cleared by emptying it.
* Adding many devices at once reloaded the gateway once **per device**: every write of the options of a config entry triggers a reload, which rebuilds the serial connection and all entities. With a config import (or a plug & play run) that meant dozens of reloads racing each other - and a device edited afterwards kept its old name until the next restart, because the new entities were rejected as duplicates of the ones a parallel reload had just registered. `device_config.async_add_ui_devices()` validates all devices first and writes them in one go; config import and plug & play use it, so a gateway is reloaded exactly once. An invalid device is reported and skipped instead of stopping the others.
* The base id of a gateway is queried from the hardware after it connects; for gateways created in the web ui the reported base id is stored automatically - no need to know it upfront (a wrong overwrite of the base id by the repeater-mode answer was fixed on the way)
* The statistics page shows the current state of every entity next to its entity id
* Arbitrary EnOcean telegrams can be sent from the web ui (button "Send telegram" on the live view)
  * either built from an EEP: the form offers every EEP of the library with its fields (A5-38-08 central command with the flat fields of its switching/dimming variants), sender id and gateway are selectable
  * or as raw ESP2 hex: 11 body bytes or the full 14 byte frame (checksum is validated)
  * the sent telegram appears in the live list right away (direction "out"); the live rendering pauses while the form is open, so nothing typed gets lost
  * new websocket commands `eltako/send_telegram` and `eltako/send_telegram_form` - complements the per-gateway `send_message` services
* If the configured serial port of a gateway does not exist (the kernel renumbers /dev/ttyUSB* on re-plugging), the stick is searched by its usb serial number and, as a fallback, by an unambiguous usb descriptor match - reception no longer dies silently after re-plugging
* General settings can be edited in the web ui (new module `general_settings.py`)
  * the section "Active configuration" on the about page is an editable form now, structured in the groups *General*, *Web UI*, *Telegram recording* and *Log levels of telegrams*
  * values changed there override `configuration.yaml` (opposite precedence to the device configuration - on purpose, otherwise a yaml value could never be changed from the ui), every override shows its origin and can be reset to the yaml/default value
  * changes are applied immediately: the telegram logger is re-created and the gateways are reloaded. No restart needed except for `enable_frontend`.
  * stored in the Home Assistant storage and validated with the same voluptuous schema as the yaml
* Log levels per telegram category (logger `eltako.telegrams`)
  * new settings `log_level_incoming`, `log_level_outgoing`, `log_level_unknown_devices`, `log_level_bus_messages`, `log_level_polling` and `log_level_decode_errors` with the values `off`, `debug`, `info`, `warning` (all `off` by default)
  * useful for troubleshooting: set unknown devices to `warning` to make a newly pressed button stand out, outgoing commands to `info` to check whether a command really goes onto the bus, decode errors to `warning` to find a wrong EEP
  * polling is logged without being buffered, so the flood of a FAM14 can be analysed without filling the ring buffer
  * the logger level is raised automatically so the messages are not dropped by the level of the `eltako` logger
* USB/serial port scan for gateways (new module `gateway_scan.py`)
  * button "Scan USB ports" on the overview page: shows every serial port, the usb descriptor behind it, which gateway uses it and a suggestion for the `device_type`
  * works inside a docker container as well: `/dev/serial/by-id` is created by udev and does not exist there, so the devices are globbed directly and the usb descriptor is read from sysfs. (The former `gateway.detect()` finds nothing in container setups.)
  * warns about configured gateways whose serial port does not exist right now
* Live telegram view: filter by gateway
* Send telegram form: the EEP dropdown shows the description next to the EEP number (`A5-38-08 - Central Command Gateway (central command - PREFERRED for lights and switches)`) and repeats it under the field for the selected EEP. Same source as the device form (`describe_eep`), so both dropdowns read identically.
* Device list: the row of a device flashes blue when one of its telegrams (or one of its sender) is received
* Long term activity per EnOcean address (new module `device_activity.py`)
  * counts telegrams per address and remembers first/last time seen, number of Home Assistant sessions, message types and average telegrams per day
  * persisted in the Home Assistant storage, so the information survives restarts (debounced writes, old entries are pruned after 180 days, at most 2000 addresses)
  * runs independently of the telegram logging: the information is needed exactly when something does not work
  * the device page shows per device how often it reported and when it was heard from the last time. Devices which never reported are highlighted (wrong address, wrong gateway or device does not exist) and can be filtered.
  * for actuators the activity of their sender address is used as fallback
  * new websocket commands `eltako/devices/activity` and `eltako/devices/activity_clear`
* Devices can now be created in the web ui in addition to `configuration.yaml` (new module `device_config.py`)
  * new page **Devices**: all devices of all gateways incl. their source (yaml/web ui), add/edit/remove for devices of the web ui
  * the form fields and EEP lists are derived from the voluptuous schemas of the integration, so the ui always offers exactly what is supported. Both sources are validated identically.
  * devices of the web ui are stored in the options of the config entry of their gateway. The gateway is reloaded automatically, so new devices appear without restarting Home Assistant.
  * devices declared in `configuration.yaml` always win and cannot be edited in the ui
  * unknown devices can be taken over with one click: the form opens prefilled with address and detected EEP
  * devices can be deleted in the Home Assistant device page now (`async_remove_config_entry_device`); devices of the yaml are protected
  * config entries unload their platforms properly now, which is the prerequisite for reloading without duplicated entities
* Multiple gateways on one bus and devices taught into several gateways are fully supported
  * telegrams arriving through more than one gateway are fine and all commands are idempotent - nothing breaks
  * bus devices (local 00-00-.. addresses) may be declared for more than one gateway: every declaration becomes its own working entity (the unique id contains the gateway id)
  * the radio is treated as one virtual bus with several gateways and repeaters attached to it: a wireless device declared for more than one gateway gets ONE entity (it receives through all gateways anyway), and every command is repeated with the sender of each taught-in gateway (`collect_additional_senders`) - a gateway only transmits senders of its own base id range, so each gateway needs its own sender variant. Before, the second declaration was dropped completely and its sender was lost.
  * the only collision still removed with a warning: the same device declared twice for the same gateway
  * the configuration import (.eodm / PCT14 export / yaml) imports **all** gateways of the file - also several on the same bus (identity: type + base id + name instead of the base id alone). Devices of gateways which already exist are merged: missing ones are added, existing ones stay untouched. Importing the same file twice changes nothing, an extended file adds exactly the new parts (`skipped_devices` in the result).
* **Exports of the ELTAKO PCT14 tool (.xml) can be imported** as well - next to `.eodm` projects of the EnOcean Device Manager and an `eltako:` yaml. The format is detected from the content, the file extension does not matter, and the preview before applying is the same for all three.
  * the `<rootdevice>` of the export (the FAM14 the pc tool was connected to) becomes the gateway with the base id and the description of the export
  * every bus device becomes one device **per channel** at its bus address; EEP, sender EEP and platform come from the central device catalog, the descriptions typed into PCT14 become the names ("FSR14-4x - Light Kitchen - Light 4"), and a channel without its own description keeps its number so no two devices are named alike. Sender ids follow the rule of the EnOcean Device Manager (`00-00-B0-<bus address>`), covers and climate devices get its defaults.
  * the senders **taught into** the actuators become devices too: radio pushbuttons and FTS14EM inputs (F6-02-01) and the sensors whose EEP the key function of the teach-in names - classified exactly like a bus scan does (`bus_members.classify_taught_in_sensor`). A switch taught into several actuators is imported once, the virtual senders of Home Assistant itself (`00-00-B*`) are skipped, and a sender whose address is a bus position of the export is the actuator itself (central function, feedback) and no device of its own.
  * skipped and reported in the preview: bus devices whose type the catalog does not know (no EEP can be guessed) and further bus gateways of the same rack - a PCT14 export describes one bus, so an FGW14-USB or FTD14 next to the FAM14 would only duplicate its gateway
  * the xml is parsed with `defusedxml` when Home Assistant provides it, otherwise with the standard library; a broken file is reported as an invalid file instead of raising
* Central device catalog (new module `device_catalog.py`, ported from the complete EEP_MAPPING of the EnOcean Device Manager)
  * the device form of the web ui offers the known devices as templates - selecting e.g. "FSR14_4x - Relay (4 channels)" prefills device EEP and sender EEP, shows the PCT14 teach-in position and how many addresses the device occupies. All values stay editable.
  * one single source: the device page (identified bus devices) and the device form read the same catalog, served through the form websocket - the frontend hardcodes no device knowledge
  * templates are filtered against the EEPs the platform schema supports, so the form can never offer a combination the validation would reject
* The area of a device is picked from a dropdown with all areas Home Assistant knows (rooms/areas of the area registry). Free text stays possible - a new area is created automatically. The list is injected by the backend into the form descriptor.
* Time based rotation of the telegram log file (`telegram_log_rotate_days`, default 7)
  * the file rotates when its oldest telegram is older than the limit **or** when the size limit is reached - whichever comes first. The rotated files then align with time ranges ("last week" = `<name>.1`).
  * the age survives restarts: it is read back from the first record of the existing file
* Telegrams can be exported into a timeseries database ([docs](docs/telegram-analysis/readme.md))
  * new settings `timeseries_enabled`, `timeseries_url`, `timeseries_token`, `timeseries_org`, `timeseries_bucket`, `timeseries_measurement` - editable in the web ui as well
  * every telegram is written into InfluxDB (2.x or 1.8+) with its correlated meta data as tags (device name, EEP, area, platform, direction, known/unknown) and the decoded EEP values as fields - built for analysing tests, calibrations and long term behaviour with Grafana
  * batched line protocol from an own worker thread, no client library, never blocks the bus
  * new service `eltako.export_telegram_log_to_timeseries`: backfill of the complete history from the rotating jsonl log files
  * the statistics page shows recording, rotation and export state (written/exported counters, errors)
* Web ui: app header with the standard Home Assistant menu button above the navigation - on a smartphone the sidebar could not be opened from inside the panel before, there was no way to navigate back
* A serial gateway can be used from the dev container although docker on macOS/Windows has no usb access: `dev/share-serial.sh` publishes the port with socat and the gateway is configured as `lan-gw-esp2`. Two bugs had to be fixed for that, both verified with a real FAM-USB - it answers the base id request through the bridge and forwards its radio telegrams into the container:
  * an ESP2 gateway over tcp was opened with the bare host name. `RS485SerialInterfaceV2` hands it to pyserial, which needs the url `socket://<host>:<port>` - nothing built that url, so `lan-gw-esp2` could not connect at all.
  * its baud rate is `-1` (meaningless for tcp), which pyserial rejects with "Not a valid baudrate" even for a socket url - the reader thread crashed and retried forever without a usable message.
  * `lan-gw-esp2` queries its base id now as well, so it does not have to be entered by hand
  * on a LINUX host the device is passed through instead (`devices:` in docker-compose.yml, documented there)
* Documentation for the standalone runtime: [docs/standalone](docs/standalone/readme.md) - why it exists next to Home Assistant (comparison table), install and start, configuration, the defaults it seeds, the CLI, the device tests incl. the actuator/sender arrays, importing an eo_man project, platform differences and what the shim does *not* provide.
* Documentation for the dev container: [docs/dev-container](docs/dev-container/readme.md) - quick start, what is seeded, which change needs which restart, using a real USB gateway per host platform, the Grafana dashboards and the host requirements.
* Dev container ([dev/](dev/README.md)): `cd dev && ./start.sh` starts a ready-to-use Home Assistant - onboarding done, admin user seeded (admin/admin), the ELTAKO config entry pre-provisioned, `ha.yaml` included as package (25 example devices over all platforms) and 24 h of example telegram history. `./start.sh analytics` adds InfluxDB + Grafana (datasource preconfigured) for the timeseries export. The integration code is mounted live from the repository. Tests keep the seed in sync with the integration (`tests/test_dev_container.py`).
* new test which statically detects undefined names (missing imports) in all modules of the integration
* Sensor values were written to the read-only property `native_value` instead of `_attr_native_value` in five places (`sensor.py`, `datetime.py`). Home Assistant entities expose their value as a property **without setter**, so the assignment raised `AttributeError: property 'native_value' has no setter` inside the event listeners - the affected sensors never updated. Two of them additionally swallowed it with `except AttributeError: pass` ("Home Assistant not ready yet"), which is why it stayed invisible; they log a warning now. Affected: last message received, received messages per session, base id of a gateway, the event driven info fields (e.g. repeater mode) and the datetime entity. A new static test (`tests/test_readonly_entity_properties.py`) walks the AST of every module and reports such an assignment with its line number - verified by re-introducing the original bug.
* The **Tests page was never shown in Home Assistant** although the setting `enable_test_page` said it was on: the page was marked `standaloneOnly` and got filtered out of the navigation, and its backend (`device_tests.py`) was registered by the standalone runtime only. The module has no dependency on that runtime - it drives the gateways of whichever runtime is running - so it moved into the integration (`custom_components/eltako/device_tests.py`) and registers its websocket commands there. The burst test and the cover travel time measurement are now available in Home Assistant as well, and the setting does what it says. Four tests guard it.
* New **[architecture documentation for developers](docs/architecture/readme.md)**: how the integration is built, in the order someone new needs it - the overall shape, what happens during startup and why the order of `async_setup()` is load-bearing, and the path a telegram takes from the wire to an entity (with mermaid diagrams for both). Then a reference part: every module with what it owns, the four `Store`s, the websocket api, the frontend structure and its "no domain knowledge in the frontend" rule, the standalone runtime and why the two test suites must not share a pytest process. Ends with recipes (adding a device type, a setting, a websocket command), the traps that cost time (the serial reader thread, the FAM14 base id lock, `_attr_*` versus read-only properties, timeseries timestamps) and a "where to look first" table.
  17 tests keep it from rotting: every module, symbol, storage key, platform, page and link it names is checked against the code, the mermaid blocks are checked for the html-like placeholders that silently break rendering, and the documented startup order is compared with the actual order of the calls in `async_setup()`.
* The **burst test** only offers gateways on the RS485 bus now. It sends with the fixed addresses `FF-00-00-01..` of the EnOcean Device Manager, which are not derived from any base id - and a wireless transceiver only transmits telegrams whose sender address lies inside its own base id range (base id .. base id + 127, valid base ids start at `FF-80-00-00`). A FAM-USB or USB300 therefore dropped them silently, and the test reported every single telegram as missing without a hint at the cause. The web ui leaves those gateways out of both dropdowns, explains what is missing when fewer than two wired ones are configured, and the backend refuses the run with the reason instead of producing a misleading failure. Whether a gateway counts as wired comes from the existing `GatewayDeviceType.is_bus_gateway()` - no second definition. The restriction belongs to this one test: it is declared by the test descriptor (`wired_gateways_only`), and the cover test keeps seeing every gateway, because its actuators may well be taught into a wireless one. 16 tests. The two-gateway fixture of the standalone tests had a FAM-USB as the receiving gateway - a constellation no real burst test could have used - and is a bus gateway now.
* **New page "Settings"**: the general settings moved out of the *About* page onto one of their own (`#/settings`). They were a section at the bottom of a page which is otherwise pure information - editing the live configuration deserves its own place.
* **New page "Help"** (`#/help`): the documentation and tutorials of the project, plus complete tables of everything supported - devices, EEP profiles, gateways and platforms. Nothing on it is a written-down list; the backend (`help_catalog.py`) compiles it from the sources which already exist:
  * devices from `DEVICE_CATALOG`, with the profiles of a device that speaks several EEPs collected into one row,
  * EEPs from the profile registry of `eltakobus`, described by the docstring of the profile class and cross-referenced with the platforms that accept them and the devices that use them,
  * gateways from `GatewayDeviceType` (its aliases collapse to one entry each) plus their catalog entry,
  * platforms and their EEPs by walking the voluptuous schemas. Reading a class attribute would have missed `binary_sensor` and `climate`, which keep their list elsewhere - the `vol.In` behind the `eep` key is unambiguous,
  * documentation from the `docs/` directory, each entry titled by the heading of its readme.
  A tutorial, a device or an EEP added to the project therefore appears on the page by itself. Since HACS installs `custom_components/eltako/` only and there is no `docs/` to scan there, the scan result is generated into `docs_index.json` which ships with the integration - a test compares it against a fresh scan so it cannot go stale (`python -m custom_components.eltako.help_catalog` regenerates it). 32 tests.
* The setting **"Web ui enabled"** was a trapdoor: switching it off in the web ui removed the page the switch is on, and there was no way back. The yaml cannot undo it - an override stored by the web ui wins over `configuration.yaml`, so `enable_frontend: true` has no effect against it; recovery meant deleting `.storage/eltako_general_settings` by hand. Its help text claimed the opposite.
  The field is still shown with its current value (greyed out, with a lock next to the label) but cannot be changed here anymore - `configuration.yaml` remains the place for it, where switching it back on works. Both ways into the trap are closed in the backend, not only in the ui: writing the override is dropped, and so is *resetting* it - the default of the setting is `False`, so "Reset all overrides" would have disabled the web ui just as effectively. Saving the form still works: the page sends every field back, and the locked one is skipped instead of rejecting the whole call. 17 tests; verified against the running dev container.
  `renderFields()` supports disabled fields for every input type now, driven by a `locked` flag on the setting descriptor - so a second setting can be protected the same way without touching the frontend.
* Web ui in the ELTAKO colours:
  * The **ELTAKO logo** sits at the right of the white bar and is noticeably larger (52 px, 40 px on a phone). The white bar is the header *and* the navigation below it, so the logo lives next to both and is centred over their combined height - inside the header it would sit in the upper half of the white area. Measured with a real layout engine at 340, 600, 900 and 1400 px: vertical offset 0 everywhere, 16 px to the right edge, and neither the title nor the navigation runs into it (the title truncates with an ellipsis instead).
  * **Lighter and bluer**, closer to eltako.com. Everything neutral - page background, borders, hover, table striping, code blocks - carries a light wash of the brand blue instead of plain grey (`#F0F4F7`, `#F0F6FA`, `#DEEBF5`, the same family as eltako.com's `#F8F9FA`/`#E9ECEF`/`#CCE5FF`). The wash is mixed into the *theme* colour with `color-mix`, so a custom or dark Home Assistant theme keeps working and only gains a blue cast.
  * The ui no longer reads as "orange": the strong amber of the Home Assistant badges marked plain counters as well, and a whole table of unknown devices sat in an amber wash. The counters next to the navigation entries are brand blue now and the unknown rows carry the blue wash - the amber is left for genuine warnings and goes through a single `--eltako-warn` token. All resulting contrasts are WCAG AA (6.1 for the blue, 7.6 for the amber).
  * 17 tests pin the branding: the logo's alignment and size, the palette tokens, and that no plain grey or a second hardcoded blue creeps back in. the accent of the whole panel (heading, icons, active navigation entry, links, primary buttons, sort indicators, highlighted rows) is **#0064AF** - taken from the official logo and confirmed as the dominant colour of eltako.com. On a dark theme it switches to a lightened variant, because the brand blue only reaches a contrast of 2.79:1 on the dark Home Assistant background while the lighter one reaches 5.89:1 (measured, AA needs 4.5).
* Web ui: the **official ELTAKO logo** sits at the right end of the header. `img/eltako-logo.svg` is ELTAKO's own vector file (from the theme of eltako.com), so it stays sharp at any size; the png next to it is the raster version Home Assistant shows for this integration in its settings and is used if the svg is missing.
* Web ui: the panel is called **ELTAKO - EnOcean** now - in the Home Assistant sidebar, as the heading of the web ui and as the browser tab of the standalone runtime. 'EnOcean' used to be a placeholder in the version field which vanished as soon as the version was loaded. The heading is bigger (1.05 -> 1.35 rem) and has real space to the navigation below it, and the **ELTAKO logo** sits at the right end of the header.
* Web ui: 'Possible devices' groups the models per EEP (`eep: model model ...`) in an aligned grid instead of one flat row of chips; at most six models per profile, the rest as '+N more' with the full list in the tooltip.
* Web ui: the periodic refresh keeps the scroll positions. Replacing the content clamped the vertical scroll of the page to the top and reset the horizontal scroll of every table - on pages which refresh every few seconds (device list 15 s, live telegrams on every telegram) a wide table could not be read. The panel captures and restores the scroll offset of the page, of every table/log/side panel and of the navigation (which scrolls horizontally on a smartphone). A deliberate jump still wins: opening the device form scrolls to it as before.
* Web ui changes were invisible until a hard reload: the frontend folder was served with `cache_headers=False`, which only means "do not add long lived cache headers" - the response carried `ETag`/`Last-Modified` only, and browsers cache ES modules heuristically from `Last-Modified` **without** revalidating. The integration serves the folder through its own view now (`EltakoFrontendView`) which sends `Cache-Control: no-cache, must-revalidate`; the standalone server does the same with a middleware. Requests are contained inside the folder (an escaping path is rejected).
* Device list: a device is everything which exists on the installation - the cards count **gateways plus sensors/actuators** and show the split, with an own card for the gateways and one for the addresses which are not configured yet. The radio block is named after what it contains (gateways / sensors / actuators) instead of "Radio devices".
* The separate page 'Unknown devices' is gone - its addresses are the last block of the device page (incl. its 'copy yaml' per address and 'copy all as yaml'), so everything which exists on the bus and in the air is in one place. A new test walks the import graph of the panel, because a missing module aborts the whole module graph instead of breaking one page.
* Unknown addresses get **EEP and device candidates** derived from their telegrams (new module `telegram_suggestions.py`), shown as two own columns of the block:
  * a 4BS teach-in telegram states the EEP - that is `confirmed`, not a guess
  * the message type is the hard limit (an RPS telegram never carries an A5 profile)
  * the **data bytes decide** between the remaining profiles: every candidate is decoded and its values are range checked, so a profile which yields a humidity of 300% drops out
  * a local bus address below 0x1500 identifies an FTS14EM input
  * the device suggestions are the models of the central device catalog which speak that EEP; profiles for which the catalog knows no device rank lower
* All of that logic lives in the **backend**: the statistics deliver a ready `unknown_devices` list (filtered, sorted, with candidates, the best suggestion and a pastable `configuration.yaml` snippet). The frontend module which used to guess the EEP from the message type in javascript is gone - the web ui only renders backend fields now, so the suggestions cannot drift away from the schemas and the catalog. Reusable by services and the CLI.
* Device list: addresses which send telegrams but are not configured yet are shown as their own block **Unknown devices** at the end of the hierarchy - everything which exists on the bus and in the air is visible in one place, with "+ add device" opening the form prefilled. Senders which were found in the memory of a bus actuator are not repeated there: they are listed at their bus position, where the key function reveals the EEP reliably instead of guessing it from the message type. The EEP suggestion is shared with the 'Unknown devices' page (new module `frontend/lib/unknown_devices.js`), so the prefilled form is identical wherever it is opened.
* Cover travel time test: the actuator addresses and the sender addresses can be passed as two arrays (`--covers` / `--senders`, or the two fields on the **Tests** page), used pairwise by position. Before, only configured covers could be tested - now a fresh FSB actuator can be calibrated before it is configured, an explicit sender overrides the configured one, and a single sender can be used for several channels. The result reports both arrays back.
* Documentation for the analysis: [docs/grafana](docs/grafana/readme.md) - which tags and fields land in the database (incl. the raw data bytes), which dashboard answers which question, how to see incoming telegrams (time range + auto refresh - Grafana is not a live view) and two query patterns for own questions.
* The raw ESP2 frame (`raw`) is exported to InfluxDB as well, and the *Product and test inspector* can filter by **data payload** - so the telegrams of one product can be analysed down to the single byte.
* Grafana: unconfigured devices are shown on the *Telegram overview* next to the configured ones - on a fresh installation they are usually the majority (576 of 683 telegrams in the test setup). New: *Configured vs. unconfigured addresses over time* and *Most active unconfigured addresses* incl. their last data payload. In *Telegrams per EEP* they appear as **not configured** instead of a nameless slice holding most of the traffic. The address column of both unconfigured tables links into the *Product and test inspector* with that address preselected, so one click shows all telegrams of a device.
  * fixed on the way: every chart labelled by device name showed **nameless bars** for unconfigured devices. They have no `device_name` tag, and `group()` turns that into an empty string - so `exists r.device_name` was true and the label stayed empty instead of falling back to the address.
* Grafana: five dashboards now ship **with the integration** (`custom_components/eltako/grafana/dashboards/`) instead of only with the dev container, so they are versioned together with the data model they query. New next to *Telegram overview* and *Device analysis*:
  * **Telegrams per device** - per device over time, totals, first/last telegram and the average interval between two telegrams (a battery sensor with a long interval may be empty, a very short one floods the bus)
  * **Errors and bus health** - telegrams whose configured EEP cannot decode them, unconfigured addresses, repeated telegrams and the signal strength per device
  * **Product and test inspector** - search for a device, product or test run (free text over address and name, plus device/address/EEP pickers) and look at its **raw telegrams**: direction, message type, data and status bytes, the round trip of command and answer, and which distinct payloads a product sent
* The dashboards can be **synced from the web ui**: the button *Sync dashboards* in the live telegram view pushes them through the Grafana HTTP API (new module `grafana_sync.py`, new setting `grafana_token`). It creates the folder *ELTAKO*, points every panel at the InfluxDB datasource which actually exists in that Grafana (by uid, falling back to the first InfluxDB datasource) and reports per dashboard what happened. The dev container mounts the very same files into its provisioning path, so a dashboard cannot drift between the two ways. Verified against Grafana 13.
* Telegrams whose **configured EEP cannot decode them** are marked per telegram now (`decode_error`) instead of only being counted globally - that is the basis of the error dashboard and makes a wrong EEP findable in the log file. The signal strength (`rssi_dbm`) is exported to InfluxDB as well.
* Two tests keep the dashboards honest: every field a panel queries must either be exported by `timeseries.py` or be a decodable property of an EEP class of the library, and every tag it filters on must be exported - a typo like `rssi_dbmm` fails with the panel name instead of showing an empty graph.
* Standalone runtime: telegram recording and the Grafana analysis are set up out of the box
  * on the **first** start of a config folder the standalone runtime seeds its own defaults (new module `eltako_standalone/defaults.py`): recording on, telegrams persisted into `enocean_telegrams.jsonl`, InfluxDB export on (`http://localhost:8086`, bucket `eltako`) and the Grafana url. Home Assistant keeps its opt-in defaults - the standalone runtime is a test/analysis tool, so the opposite makes sense there.
  * the defaults are seeded, not enforced: everything changed afterwards in the web ui is kept, and a value set explicitly in `configuration.yaml` is never seeded so it cannot be shadowed. Delete `.storage/eltako_general_settings` to get them back.
  * new setting `grafana_url`: the live telegram view shows a **Grafana** button linking to the dashboards as soon as the export is on
  * two Grafana dashboards are provisioned automatically (`dev/grafana/provisioning/dashboards/eltako/`): *Telegram overview* (rate by direction/gateway, most active addresses, distribution over message type and EEP, unconfigured addresses) and *Device analysis* (any decoded EEP value over time, switching states, silent devices, telegrams per hour and area, average repeater level). `dev/start-analytics.sh` starts InfluxDB + Grafana without Home Assistant.
  * **telegrams were lost in the InfluxDB export**: a point is identified by measurement + tags + timestamp, and the record timestamp had only millisecond resolution - a burst of telegrams with the same address and type (repeaters, a command repeated through several gateways) overwrote each other. Verified against a real InfluxDB: 20 telegrams became 2 points. Records carry microseconds now and the sequence number fills the nanoseconds below it, which keeps every telegram its own point (time error below one microsecond).
* FAM-USB fixed (found with real hardware on macOS)
  * the base id of a **FAM-USB** was never queried: it was excluded together with the FGW14-USB and the reverse network bridge, although it is a transceiver with its own base id and answers the normal ESP2 request (ORG 0x58). Since the gateway wizard offers `00-00-00-00` as base id, a FAM-USB created there stayed unusable - no sender and no device address of that gateway validated. It reports its base id automatically now, like a FAM14 and the ESP3 gateways.
  * `is_bus_gateway()` classified the FAM-USB as bus gateway: `EltakoFAMUSB` has the same enum value as `GatewayEltakoFAMUSB` and is therefore an *alias* of it, so the FAM-USB was a bus gateway and a transceiver at the same time - it was offered for the RS485 memory scan and labelled 'bus gateway (RS485)' in the wizard.
  * two `LOGGER.debug` calls in the gateway setup were missing their argument (`[Id: %d]` with only one value) and produced a logging error instead of the message on every start
  * the port scan explains the dual port of the FAM-USB (it registers as 'EnOcean Programmer' with if00/if01 - only if01 carries the telegrams) and suggests `fam-usb` before `enocean-usb300`, because the two need different baud rates (9600 vs. 57600)
* Bugfixes found on a live installation
  * the device page showed every channel of a multi channel device (e.g. the four positions of an FSR14-4x) as its own device instead of grouping them under their physical device. The whole bus member registry was only fed from the telegram logger, which is disabled by default (`log_enocean_telegrams`) - so `device_class` and `size` of the discovery replies, the only source of the channel layout, never arrived. The gateway feeds the registry directly now (`bus_members.note_telegram`), independently of the recording setting.
  * covers were not added at all (`Error adding entity cover...`, entity stayed unavailable) when the restored state had no `current_position` attribute ([#141](https://github.com/grimmpp/home-assistant-eltako/pull/141), thanks to [@stixif](https://github.com/stixif)). Restoring a state can no longer prevent an entity from being registered - it is now caught centrally in `device.py` and logged as a warning. A cover state which cannot be interpreted is reported with a warning instead of being ignored silently.
  * priority selection of climate devices got an entity id of the `climate` domain although it belongs to the `select` platform (collided with the climate entity of the same device, would break in HA 2027.5)
  * gateway entities without description key produced an invalid entity id ending with `_` (e.g. `select.eltako_gw_0_`). The entity id is sanitized now, the unique id (identity in the entity registry) stays unchanged.
  * devices which are declared for more than one gateway created entities with duplicated unique ids which Home Assistant rejected with `Platform eltako does not generate unique IDs`. Duplicates are now dropped deliberately (first declaration wins) and reported with a clear warning naming the address and the gateways.
  * the error paths of `async_setup_entry` returned `None` instead of `False`, so a handled configuration problem (missing gateway description, missing base id, missing serial path, no matching yaml section) ended up in the log as `eltako.async_setup_entry did not return boolean` instead of the readable warning of the integration ([#142](https://github.com/grimmpp/home-assistant-eltako/pull/142), thanks to [@stixif](https://github.com/stixif)). Three of those warnings printed a literal `{LOG_PREFIX}` because the f-string prefix was missing, and the wrong-domain warning mixed `%s` placeholders into an f-string, which made the log call fail. A new static test (`tests/test_setup_entry_return_values.py`) keeps the callbacks returning a bool.
* frontend/web ui is now part of the integration ([docs](docs/web-ui/readme.md))
  * removed dependency to the separate package `home_assistant_eltako_frontend`
  * frontend code (plain javascript modules, no build step) lives in `custom_components/eltako/frontend`, backend code stays in the python modules
  * panel with sub pages: overview (gateways, devices, entities), live telegrams, device statistics, unknown devices and about
  * `general_settings` cleaned up: `enable_frontend` is the only option for the web ui. Deprecated and ignored: `enable-frontend` (old name, still enables the frontend), `frontend-dev-url`, `enable_telegram_web_ui`
  * new websocket command `eltako/integration_info`
* added EnOcean telegram logging and analysis ([docs](docs/telegram-analysis/readme.md)) in own module `enocean_logger.py`
  * new general settings: `log_enocean_telegrams`, `telegram_log_filename`, `telegram_log_format` (jsonl/csv), `telegram_log_max_file_size_mb`, `telegram_log_backup_count`, `telegram_log_include_polling`, `telegram_log_decode_eep`, `telegram_log_buffer_size`
  * telegrams are recorded with EEP, decoded values, device name, area and references to the Home Assistant entities
  * rotating log file (JSON lines or CSV) written in a separate thread
  * per device statistics (counts, intervals, message types, first/last seen) and detection of devices which are not configured yet
  * live view, device statistics and detection of unconfigured devices are available in the web ui (see above)
  * new service `eltako.clear_telegram_log` and websocket api `eltako/telegram_log/*`

* The about page of the web ui lists the **features of the integration**: 33 entries in six areas (gateways and connection, devices and entities, insight into the RS485 bus, telegram analysis, automations, operation and development). Each entry links to its documentation, and features which depend on a general setting show whether they are switched on in this installation. Two tests keep the list honest: every documentation link has to point at an existing file and every referenced setting has to exist.
* Two new **device tests**, in the web ui and on the command line ([docs](docs/device-tests/readme.md)). Every test of the page is available as `python -m eltako_standalone devicetest <test>` - the page and the CLI call the same runners, `devicetest list` prints what exists, and the exit code says whether the test passed (0), failed (1) or could not start (2).
  * **Configuration check** (`config`, new module `config_check.py`) - the only test which sends nothing and the one to run first: it checks the configuration against everything the integration already knows. Address class against the gateway type (a local bus address cannot be reached by a wireless transceiver), a missing sender, a sender outside the base id range of its gateway (those telegrams are dropped **silently** - the most invisible mistake there is), duplicate addresses, a shared sender, the model which actually answered at that bus position against the configured EEP, whether the sender of Home Assistant is in the memory image of the actuator, whether the device was ever heard from, and covers without travel times. Every finding has a severity (error/warning/hint) and a sentence that says what to do; hints alone still count as success. On the command line with `--severity`, `--gateway` and `--json` for scripts.
  * **Actuator / teach-in test** (`actuator`) - the answer to "Home Assistant sends but nothing happens": it switches every selected switch or light with the sender of the configuration and waits for the status telegram of the actuator. An ELTAKO actuator only answers a command whose sender is taught into it, so an answer proves the whole chain (configuration, gateway, bus/radio, teach-in) and the round trip time comes along, which shows an overloaded bus. The telegrams are byte for byte the ones `light.py`/`switch.py` send - a test with its own encoding would prove something the integration never does. Devices without a sender are listed as not testable instead of failing the run.
  * Both tests read the devices of **configuration.yaml and of the web ui** (new `device_config.get_devices_of_gateway`). The cover test did the same thing wrong before: it only saw the yaml, so a cover created in the web ui was invisible to it.
  * Fixed on the way: `--command` of the actuator test overwrote `args.command` of argparse, which is the top level subcommand - the CLI would have stopped dispatching `devicetest` at all. Caught by the new CLI test.
* The **Tests page** got the look of the rest of the web ui: every test sits in a card with the same form grid as the settings (labels, help texts under the fields), the state is summarized in cards on top (connected gateways, running test, last result), and a running test is marked with a pulsing indicator while both start buttons are disabled - which they now also *look* like. The results are readable instead of raw: the burst test shows telegrams sent/received/lost with the loss rate, the cover test shows the measured travel times next to the configured `time_opens`/`time_closes` with a concrete suggestion, and every row carries an OK/problem badge. The log has a copy button, its colours follow the theme (a hardcoded green was unreadable on a dark theme), and the page tells you when the burst test cannot run because only one gateway is connected. New tests pin the contract between page and backend (websocket commands, parameter and result field names) and, for every page of the web ui, that no handler looks up an element id which is never rendered - the mistake a build-less frontend cannot report.
* Web ui fixes
  * The link "ELTAKO series 14" of the help page pointed at `eltako.com/en/product/professional-standard-en/`, which answers with 404 since the product pages moved into the catalog (`/en/catalog/categories/<id>`). It links to the catalog category "Professional Smart Home" now, which holds the series 14. All other external links of the help page were checked and still answer with 200.
  * Chips (the small rounded tags for EEPs, platforms and device models) overlapped each other as soon as they wrapped onto a second line, and a device name with a hyphen was broken in the middle - visible in the "Devices" column of the EEP table on the help page. They are `inline-block` with `white-space: nowrap` now: an inline element does not grow the line box by its vertical padding, which is what made the borders collide.
* Bugfixes for reported issues
  * Restoring the last value of a counter (`state_class: total_increasing`, e.g. an electricity meter) failed with `ValueError: invalid literal for int() with base 10: '36231.4'` and Home Assistant dropped the entity. States are strings and can contain decimals, so they are parsed as number now and only narrowed to int if there is no fractional part (`config_helpers.parse_number_state`). Applies to `measurement`, `total` and `total_increasing` alike. ([#175](https://github.com/grimmpp/home-assistant-eltako/issues/175))
  * No more false `Maybe have wrong device id configured!` warnings for gateway and metadata entities. Gateway diagnostics, info fields, event listeners and the repeater mode use the base id or `00-00-00-00` by design, but were validated as actuators (`_attr_is_actuator_entity = False` marks them now). In return the **sender ids of actuators are really validated**: light/switch/cover/climate store it as `_sender_id`, which the check never looked at - a sender id outside the base id range of a transceiver (the gateway silently drops those telegrams) went unnoticed. The warnings name the offending address, the gateway type and the expected format, and the sender id is not validated while the base id of the gateway is still unknown. ([#203](https://github.com/grimmpp/home-assistant-eltako/issues/203))
  * The `gateway_<id>_send_message` service accepts the sender address as `id`, `sender_id`, `sender` or `address` and as string (`FF-A7-96-82`) or number (`0xFFA79682`). Only `id` was read before, so the natural guess `sender_id` ended in `No valid sender id defined. (Given sender id: None)` and nothing was sent. A sender id outside the base id range of the gateway is reported as warning now (usual cause of "nothing happens"), a wrong eep no longer produces a misleading message about the sender id, and values which do not fit the eep are reported instead of crashing the service call. ([#194](https://github.com/grimmpp/home-assistant-eltako/issues/194))
  * Tilting slats does not block Home Assistant anymore: the wait between the move and the stop telegram used `time.sleep()` in a worker thread (up to 25 s per call) and crashed with a `TypeError` if the tilt position was unknown after a restart. It is `async_set_cover_tilt_position` with `asyncio.sleep()` now, and an unknown position is taken from the end position of the requested direction.
  * Covers: the runtime of a full travel (`time_opens`/`time_closes` + 1 s) is capped at 255, the maximum the telegram can carry - with a configured runtime of 255 s encoding the telegram failed. Setting an intermediate position while the position is unknown is rejected with a clear warning instead of a `TypeError`; 0 and 100 still work and recalibrate the cover. ([#103](https://github.com/grimmpp/home-assistant-eltako/issues/103))

TODO: improve performance of controlling groups. (send only one group telegram instead of many individual commands)

## Version 1.5.9
* Replaced deprecated log function warn through warning
* Fixed deprecation warning for async_forward_entry_setup

## Version 1.5.8
* Fixed dependency incompatibility with HA 2024.9

## Version 1.5.7
* Tested new devices: FB55EB, FWZ12
* Added EEP F6-01-01 and tested FMH1W

## Version 1.5.6 Added EEP A5-10-03 for current and target temperature
* Only for sensors available

## Version 1.5.5 Added message-delay for GWs as config parameter
* Added argument `message_delay` to config distance of bulk messages being translated in the gateway so that buffer overflows can be prevented.

## Version 1.5.4 Cover motion fixed
* changed min movement time from 0 to 1 so that covers won't move completely up or down.

## Version 1.5.3 Added auto-reconnect for GWs as config parameter
* Added argument `auto_reconnect` to disable auto-reconnect for all Gateways

## Version 1.5.2 BugFix for LAN Gateway Connection 
* Added argument port for LAN Gateway. Default port = 5100

## Version 1.5.1 Added into HACS list
* Added ELTAKO Intgration into list of HACS

## Version 1.5 MGW LAN Support
* Added support for [MGW Gateway](https://www.piotek.de/PioTek-MGW-POE) (ESP3 over LAN)

## Version 1.4.4 
* Thread sync clean up
* Lazy loading for ESP3 libs to prevent dependency issues

## Version 1.4.3 Compatibility to HA 2024.5
* 🐞 Incompatibility with HA 2024.5 fixed. (Cleaned up event loop synchronization)

## Version 1.4.2 Added EEPs A5-30-01 and A5-30-03
* Added EEPs (A5-30-01 preferred) for digital input which is used in water sensor (FSM60B)

## Version 1.4.1 Support for sending arbitrary messages
* Added Service for sending arbitrary EnOcean (ESP2) messages. Intended to be used in conjunction with [Home Assistant Automations](https://www.home-assistant.io/getting-started/automation/).
* 🐞 Fix for TargetTemperatureSensor (EEP: A5-10-06 and A5-10-12)
* 🐞 Fix for unknown cover positions and intermediate state + unit-tests added.
* Unit-Tests added and improved for EEP A5-04-01, A5-04-02, A5-10-06, A5-10-12, A5-13-01, and F6-10-00.
* EEP A5-04-03 added for ELTAKO FFT60 (temperature and humidity)
* EEP A5-06-01 added for light sensor (currently twilight and daylight are combined in one illumination sensor/entity)
* Bug fixes in EEPs (in [eltako14bus library](https://github.com/grimmpp/eltako14bus))

## Version 1.4.0 ESP3 Support (USB300)
* Docs about gateway usage added.
* Added EEPs F6-02-01 and F6-02-02 as sender EEP for lights so that regular switch commands can be sent from Home Assistant.
* &#x26A0; Changed default behavior of switches and lights to 'direct pushbutton top on' and 'left rocker' for sender EEP F6-02-01/-02
* Logging prettified.
* Added library for ESP3 (USB300 Support) => [esp2_gateway_adapter](https://github.com/grimmpp/esp2_gateway_adapter)
* Better support for Teach-In Button

## Version 1.3.8 Fixes and Smaller Improvements
* Fixed window handle F6-10-00 in binary sensor
* Added better tests for binary sensors
* Fixed covers which behaved differently after introducing recovery state feature.
* Added additional values (battery voltage, illumination, temperature) for A5-08-01 as sensor
* Occupancy Sensor of A5-08-01 added as binary sensor
* Improved ESP3 adapter for USB300 support. Sending telegrams works now but actuators are not accepting commands for e.g. lights - EEP: A5-38-08 😥
* Teach-In buttons for lights, covers, and climate are available.
* Static 'Event Id' of switches (EEP: F6-02-01 and F6-02-02) is displayed on entity page.
* Docs about how to use logging added.
* Updated docs about how to trigger automations with wall-mounted switches.

## Version 1.3.7 Restore Device States after HA Restart
* Trial to remove import warnings 
  Reported Issue: https://github.com/grimmpp/home-assistant-eltako/issues/61
* &#x1F41E; Removed entity_id bug from GatewayConnectionState &#x1F41E; => Requires removing and adding gateway again ❗
* Added state cache of device entities. When restarting HA entities like temperature sensors will show previous state/value after restart. 
  Reported Feature: https://github.com/grimmpp/home-assistant-eltako/issues/63

## Version 1.3.6 Dependencies fixed for 1.3.5
* &#x1F41E; Wrong dependency in manifest &#x1F41E; 

## Version 1.3.5 Prevent Message overflow for FGW14-USB
* Added info field for which button of a wall-mounted switch was pushed down
* Added static info filed for device id 
* Fixes for ESP3 to ESP2 messages converter (Still not stable)
* Message delay added to eltako14bus so that buffer overflow in FGW14-USB gets prevented. (When sending many messages, messages get lot.)

## Version 1.3.4 Improved FTS14EM and Gateway Support
*  &#x1F41E; ESP3 Serial Communicator bug fix  &#x1F41E; 
*  Support for FTS14EM sending switches (EEP: F6-02-01, F6-02-02) and contacts (EEP: D5-00-01) telegram. (There are different FTS14EM versions sending different message types. Depending on that you need to choose the correct EEP)
*  Added sender_eep A5-38-08 support for swtiches
*  Filter for EltakoPoll messages inserted so that those messages won't span the whole Home Assistant bus.
*  Gateway reconnect button added.
*  Info fields added for Gateway (Id, Base Id, Serialo Port Path, Connected State, Last Received Message Timestamp, Received Message Count)

## Version 1.3.3 Added Temp and Humidity (EEP A5-04-01) and Occupancy Sensor (EEP A5-07-01)
* Added support for EEP A5-04-01 and A5-07-01
* Wrapper for ESP3 serial communication added. (It can automatically reconnect as well.) (Experimental Support)
* Converter for ESP3 to ESP2 messages added

## Version 1.3.2 Correction of Window Handle Positions (EEP F6-10-00)
*  &#x1F41E; Fixed Bug &#x1F41E;: Window handle status was not evaluated correctly

## Version 1.3.0 Reliable Serial Communication
* Switched to new **serial communication which automatically reconnect** in case of temporary connection/serial port loss.
  E.g. USB cable can be disconnected and plugged back in again and it will automatically reconnect without manual HA restart.

## Version 1.2.4 GUI for Automatic Generation of Configuration
* Device and sensor discovery and automatic generation of configuration improved and GUI added (See [docs](https://github.com/grimmpp/enocean-device-manager))
* &#x1F41E; Fixed Bug &#x1F41E;: Device names fixed.
* Improved config flow
* Support for serial over ethernet added

## Version 1.2.3 Improvements in Device Discovery
* &#x1F41E; Fixed Bug &#x1F41E;: Entity grouping for devices were broken.
* ELTAKO FMZ14 is working and tested ([Multifunction Time Relay](https://www.eltako.com/fileadmin/downloads/en/_bedienung/FMZ14_30014009-2_gb.pdf))
* Adjusted and extended [device discovery](https://github.com/grimmpp/enocean-device-manager) to multi-gateway support
* Windows support for device discovery added
* Device discovery detects base id of FAM14 automatically
* Device discovery detects a few registered sensors and puts them into the auto generated configuration.

## Version 1.2.2 Support for Multiple Gateways
* Full support for gateway [ELTAKO FAM-USB](https://www.eltako.com/en/product/professional-standard-en/three-phase-energy-meters-and-one-phase-energy-meters/fam-usb/)
* Target temperature synchronization between climate panel in Home Assistant and thermostat implemented.
* BaseId validation for gateways introduced. It will show warnings as output logs.
* Device Id can be displayed in device name optionally.
* Home Assistant eventing prepared to support more than one gateway
* Introduced ids for gateways.
* Manual installation of multiple gateways/hubs implemented. 
* **&#x26A0; Breaking Changes &#x26A0;**
  * All devices get a new identifier. Unfortunately, all devices need to be deleted and recreated. History of data gets lost!!!
  * Configuration: 'id' in 'gateway' is mandatory. See [docs](./docs/update_home_assistant_configuration.md)
  * Events in Home Assistant for switch telegrams have got different event_ids. This affects automations reacting on old event ids. See [docs](./docs/rocker_switch/readme.md)

## Version 1.1.3
* Added read-only support for gateway [ELTAKO FAM-USB](https://www.eltako.com/en/product/professional-standard-en/three-phase-energy-meters-and-one-phase-energy-meters/fam-usb/)

## Version 1.1.2
* Docs for configuration added
* USB port for serial communication can be configured in gateway section.
* Configuration keys were made consistent. Replaced '-' through '_'. This change may require adaptation to existing configurations.

## version 1.1.1 - BugFix
* Problems with general-settings in configuration file.

## version 1.1.0 - Heating and Cooling
* Change file introduced
* **Climate Panel introduced** incl. support for actors like FAE14, FHK14, F4HK14, F2L14, FHK61, FME14 and EEP A5-10-06 as well as control panels like FTAF55ED.
* Docs for Climate Panel/Heating and Cooling
* Refactoring
  * Introduced many explicit types.
  * Logging improved
* Prepared config for other gateway types. (Currently supported ELTAKO fam14 and fgw14-usb)
* Support of different gateways e.g. enOcean USB300 with different protocol version (ESP3)
* Added teach-in buttons for climate and temperature controller
* Added Air Quality Sensor with EEP A5-09-0C for e.g. FLGTF
* Integrate ELTAKO FUTH ([Wireless thermo clock/hygrostat](https://www.eltako.com/fileadmin/downloads/en/_bedienung/FUTH65D_12-24VUC_30065741-1_gb.pdf))
  * Temperature synchronization with FUTH and Home Assistant Climate (temperature controller) not yet properly working.
* Fast status change added. You can set per configuration is you want to wait for actuator response or if you directly want to see the status change in HA.

## Version 1.0.0 Baseline

## Version 2.2.6

Patch release for upgrade recovery. Existing v2.2.4 migrations with duplicate
bus entities are repaired, the config-entry migration is rerun automatically,
and ESP3 gateways persist their reported base ID.

## Version 2.2.5

Patch release for the v1.x configuration migration. Existing bus and wireless
entities now keep the same runtime-compatible unique IDs after upgrading, and
the legacy gateway reconnect button ID is migrated as well.
