"""Constants for the Eltako integration."""
from enum import Enum
from strenum import StrEnum
import logging
import os

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "eltako"

# Markers of a version which is **not** a finished release: 2.2.0rc1, 2.3.0b2, 2.2.0.dev3.
# A release candidate is installable through HACS (it has to be a github *pre-release*, and
# the user has to switch "show beta versions" on for this repository) and it is published to
# PyPI as a pre-release, which `pip install` skips unless it is asked for with --pre. Inside
# the running integration it must stay visible that this is not an official release - the web
# ui reads `prerelease` of eltako/integration_info for exactly that.
PRERELEASE_MARKERS: Final = ('a', 'b', 'rc', 'dev', 'alpha', 'beta', 'pre')


def is_prerelease(version: str | None) -> bool:
    """True for a version which carries a pre-release marker after its numbers.

    Only what comes *after* the version numbers counts - a plain '2.2.0' is a release, and the
    'b' of a hypothetical '2.2.0b' is not hidden by the digits before it.
    """
    if not version:
        return False
    tail = str(version).lower().lstrip('v')
    # everything up to the first character which is not a digit or a dot is the version itself
    index = 0
    while index < len(tail) and (tail[index].isdigit() or tail[index] == '.'):
        index += 1
    rest = tail[index:].lstrip('-_.+')
    return rest.startswith(PRERELEASE_MARKERS)


# custom_components/eltako/ - the directory this file sits in and the only thing HACS installs.
# Every module which has to find a shipped file (manifest.json, docs_index.json, frontend/,
# grafana/) resolves it from here instead of from its own __file__, which moves when a module
# moves into another subpackage.
INTEGRATION_DIR: Final = os.path.dirname(os.path.abspath(__file__))
DATA_ELTAKO: Final = "eltako"
DATA_ENTITIES: Final = "entities"
DATA_TELEGRAM_LOGGER: Final = "telegram_logger"
# ring buffer of the log records of this integration, read by the "Logs" page of the
# web ui (observation/integration_log.py)
DATA_INTEGRATION_LOG: Final = "integration_log"
DATA_DEVICE_ACTIVITY: Final = "device_activity"
DATA_SETTINGS_OVERRIDES: Final = "settings_overrides"
# {'entry_id': ..., 'pending': bool} of the one-time redirect into the web ui (core/onboarding.py)
DATA_ONBOARDING: Final = "onboarding"
# True if 'configuration.yaml' has an `eltako:` section - then the integration is configured by
# file and the web ui does not disappear with the last config entry (core/integration.py)
DATA_YAML_CONFIGURED: Final = "yaml_configured"
DATA_SETTINGS_STORE: Final = "settings_store"
# NOTE: keys must not start with "gateway" - the gateway objects themselves are stored under
# "gateway_<id>" and are collected by prefix in several places.
DATA_UI_GATEWAYS: Final = "ui_gateway_definitions"
DATA_GATEWAY_STORE: Final = "ui_gateway_store"
DATA_UNKNOWN_DEVICES: Final = "unknown_devices"
DATA_BUS_MEMBERS: Final = "bus_members"
# virtual devices of the simulator gateways (see simulator.py)
DATA_SIMULATOR: Final = "simulator_registry"
# senders of wireless devices which are taught into more than one gateway,
# (platform, device address) -> list of {id, eep, gateway_id}. See config_helpers.
DATA_ADDITIONAL_SENDERS: Final = "additional_senders"
DATA_PORT_FINGERPRINTS: Final = "port_fingerprints"
DATA_PORT_FINGERPRINT_STORE: Final = "port_fingerprint_store"
# ids a stick reported when it was last opened, keyed by its usb serial number:
# {'<usb serial>/<interface>': {'chip_id', 'base_id', 'device'}}. See tools/gateway_identity.py.
DATA_PORT_STICK_IDS: Final = "port_stick_ids"
# Gateway ids whose serial path was explicitly changed in the UI. The marker is consumed by
# the next config-entry reload so setup trusts the selected port once instead of probing
# every candidate port; normal startup/reconnect identity resolution remains enabled.
DATA_MANUAL_GATEWAY_PATHS: Final = "manual_gateway_paths"
# state of the plug & play detection: {'running', 'last_run', 'last_report', 'unsubscribe'}
DATA_PLUG_AND_PLAY: Final = "plug_and_play"
# entry ids whose reload was postponed because the bus of that gateway was being read - a
# reload closes the serial port under the running scan. See core/integration.async_reload_entry.
DATA_PENDING_RELOADS: Final = "pending_entry_reloads"
ELTAKO_GATEWAY: Final = "gateway"
ELTAKO_CONFIG: Final = "config"
MANUFACTURER: Final = "ELTAKO"

ERROR_INVALID_GATEWAY_PATH: Final = "Invalid gateway path"
ERROR_NO_SERIAL_PATH_AVAILABLE: Final = "No serial path available. Try to reconnect your usb plug."
ERROR_NO_GATEWAY_CONFIGURATION_AVAILABLE: Final = "No gateway configuration available. Enter gateway into '/homeassistant/configuration.yaml'."

SIGNAL_RECEIVE_MESSAGE: Final = "receive_message"
SIGNAL_SEND_MESSAGE: Final = "send_message"
SIGNAL_SEND_MESSAGE_SERVICE: Final = "send_message_service"
EVENT_BUTTON_PRESSED: Final = "btn_pressed"
EVENT_CONTACT_CLOSED: Final = "contact_closed"
ELTAKO_GLOBAL_EVENT_BUS_ID: Final = "eltako_global_event_bus"
EVENT_CLIMATE_PRIORITY_SELECTED: Final = "climate_priority_selected"
EVENT_CLIMATE_COOLING_SELECTED: Final = "climate_cooling_selected"
EVENT_CLIMATE_COOLING_STATE_CHANGED: Final = "climate_cooling_state_changed"

LOGGER: Final = logging.getLogger(DOMAIN)

CONF_UNKNOWN: Final = "unknown"
CONF_REGISTERED_IN: Final = "registered_in"
CONF_COMMENT: Final = "comment"
CONF_EEP: Final = "eep"
# Optional actuator-specific profile used for GFVS teach-in.  It is deliberately
# separate from the normal sender EEP because some actuators (FJ62/FJ62NP) use
# H5-3F-7F for operation but A5-3F-7F for GFVS teach-in.
CONF_GFVS_EEP: Final = "gfvs_eep"
CONF_SWITCH_BUTTON: Final = "switch_button"
CONF_SENDER: Final = "sender"
CONF_SENSOR: Final = "sensor"
CONF_GERNERAL_SETTINGS: Final = "general_settings"
CONF_SHOW_DEV_ID_IN_DEV_NAME: Final = "show_dev_id_in_dev_name"
CONF_ENABLE_FRONTEND: Final = "enable_frontend"
# Whether the web ui gets an entry in the Home Assistant sidebar. Independent of
# CONF_ENABLE_FRONTEND: hidden means the panel is still served under its url (and still
# reachable from the integration page), it just does not take up a place in the navigation.
CONF_SHOW_PANEL_IN_SIDEBAR: Final = "show_panel_in_sidebar"
CONF_ENABLE_TEST_PAGE: Final = "enable_test_page"
CONF_ENABLE_TEACH_IN_BUTTONS: Final = "enable_teach_in_buttons"

### Deprecated general settings. They are still accepted so that existing configurations
### keep working, but they are ignored. (See config_helpers.check_for_deprecated_settings)
CONF_DEPRECATED_ENABLE_FRONTEND: Final = "enable-frontend"      # replaced by CONF_ENABLE_FRONTEND
CONF_DEPRECATED_FRONTEND_DEV_URL: Final = "frontend-dev-url"    # frontend is part of the integration now
CONF_DEPRECATED_ENABLE_TELEGRAM_WEB_UI: Final = "enable_telegram_web_ui"    # part of the frontend now

CONF_FAST_STATUS_CHANGE: Final = "fast_status_change"

### Plug & play: newly connected gateways and their devices are detected and added
### automatically. (See plug_and_play.py)
CONF_PLUG_AND_PLAY: Final = "plug_and_play"
CONF_PLUG_AND_PLAY_INTERVAL: Final = "plug_and_play_interval"

### The core of the integration as a config entry, without any gateway: the web ui, the
### websocket api behind it and the automatic detection. It is what "Add integration" creates,
### it carries no hardware, and every gateway which is found gets its own entry next to it.
### Nothing has to be entered by hand. (See config_flow.async_step_auto)
###
### The two stored values keep their old wording on purpose - they sit in the config entries of
### every existing installation. Renaming them would turn the core entry of an upgraded system
### into an unrecognised one (no gateway description -> setup fails) or create a second one.
CONF_CORE_ENTRY: Final = "hub"                  # key in the entry data - do not rename
CORE_UNIQUE_ID: Final = "eltako_hub"            # unique id of that entry - do not rename
CORE_TITLE: Final = "ELTAKO Core"
# what the entry was called before it got a name of its own - it was simply the name of the
# integration. An installation which still shows one of these is renamed on the next start; a
# title the user picked themselves is left alone.
OLD_CORE_TITLES: Final = ("Eltako", "ELTAKO")
# set by the config flow, consumed once by async_setup_entry: run the detection right after
# the integration was added, but not again on every restart (reading a bus locks it)
DATA_INITIAL_DETECTION: Final = "run_initial_detection"

GATEWAY_DEFAULT_NAME: Final = "EnOcean Gateway"
OLD_GATEWAY_DEFAULT_NAME: Final = "EnOcean ESP2 Gateway"
CONF_GATEWAY: Final = "gateway"
CONF_GATEWAY_ID: Final = "gateway_id"
CONF_GATEWAY_DESCRIPTION: Final = "gateway_description"
CONF_BASE_ID: Final = "base_id"
# Local sender address offset used for commands to wired bus devices. This is deliberately
# separate from CONF_BASE_ID: 00-00-B0-00 is a local controller address, not a radio base id.
CONF_SENDER_ADDRESS_OFFSET: Final = "sender_address_offset"
DEFAULT_SENDER_ADDRESS_OFFSET: Final = "00-00-B0-00"
CONF_DEVICE_TYPE: Final = "device_type"
CONF_SERIAL_PATH: Final = "serial_path"
CONF_GATEWAY_ADDRESS: Final = "address"
CONF_GATEWAY_MESSAGE_DELAY: Final = "message_delay"
DEFAULT_GATEWAY_MESSAGE_DELAY: Final = 0.01
CONF_GATEWAY_RECONNECT_TIMEOUT: Final = "reconnect_timeout"
CONF_GATEWAY_BUS_ID: Final = "bus_gateway_id"

CONF_GATEWAY_AUTO_RECONNECT: Final = "auto_reconnect"
CONF_GATEWAY_PORT: Final = "port"
CONF_CUSTOM_SERIAL_PATH: Final = "custom_serial_path"
CONF_MAX_TARGET_TEMPERATURE: Final = "max_target_temperature"
CONF_MIN_TARGET_TEMPERATURE: Final = "min_target_temperature"
CONF_TEMPERATURE_OFFSET: Final = "temperature_offset"
CONF_H7_DEVICE_TYPE: Final = "h7_device_type"
CONF_ROOM_THERMOSTAT: Final = "thermostat"
CONF_COOLING_MODE: Final = "cooling_mode"
CONF_ROOM_SENSOR: Final = "room_sensor"
CONF_OFF_TEMPERATURE: Final = "off_temperature"

CONF_VIRTUAL_NETWORK_GATEWAY: Final = "Virtual ESP2 Reverse Network Bridge"

### Simulation (see simulator.py / simulator_core.py): a gateway of a normal type whose
### hardware does not exist - its devices are simulated in this process. The flag is part of
### the gateway configuration, so a simulated gateway can be of every supported type: a
### simulated FAM14 is a bus gateway, a simulated USB300 a wireless transceiver.
CONF_SIMULATED: Final = "simulated"
# The names, prefixes and address rules of the simulation are NOT defined here: they live in
# tools/simulator_core.py, which knows nothing about Home Assistant so that it can be moved
# into a library of its own. Whoever needs them imports them from there.

CONF_GATEWAY_DESCRIPTION_PATTERN: Final = ""

CONF_ID_REGEX: Final = "^([0-9a-fA-F]{2})-([0-9a-fA-F]{2})-([0-9a-fA-F]{2})-([0-9a-fA-F]{2})( (left|right))?$"
CONF_METER_TARIFFS: Final = "meter_tariffs"
CONF_TIME_CLOSES: Final = "time_closes"
CONF_TIME_OPENS: Final = "time_opens"
CONF_TIME_TILTS: Final = "time_tilts"
CONF_INVERT_SIGNAL: Final = "invert_signal"
CONF_INVERT_DIRECTION: Final = "invert_direction"
CONF_VOC_TYPE_INDEXES: Final = "voc_type_indexes"
CONF_AREA: Final = "area"

### EnOcean telegram logging and analysis (section 'general_settings')
CONF_LOG_ENOCEAN_TELEGRAMS: Final = "log_enocean_telegrams"
CONF_TELEGRAM_LOG_FILENAME: Final = "telegram_log_filename"
CONF_TELEGRAM_LOG_FORMAT: Final = "telegram_log_format"
CONF_TELEGRAM_LOG_MAX_FILE_SIZE_MB: Final = "telegram_log_max_file_size_mb"
CONF_TELEGRAM_LOG_ROTATE_DAYS: Final = "telegram_log_rotate_days"
CONF_TELEGRAM_LOG_BACKUP_COUNT: Final = "telegram_log_backup_count"
CONF_TELEGRAM_LOG_INCLUDE_POLLING: Final = "telegram_log_include_polling"
CONF_TELEGRAM_LOG_DECODE_EEP: Final = "telegram_log_decode_eep"
CONF_TELEGRAM_LOG_BUFFER_SIZE: Final = "telegram_log_buffer_size"

# export of the recorded telegrams into a timeseries database (InfluxDB, for Grafana)
CONF_TIMESERIES_ENABLED: Final = "timeseries_enabled"
CONF_TIMESERIES_URL: Final = "timeseries_url"
CONF_TIMESERIES_TOKEN: Final = "timeseries_token"
CONF_TIMESERIES_ORG: Final = "timeseries_org"
CONF_TIMESERIES_BUCKET: Final = "timeseries_bucket"
CONF_TIMESERIES_MEASUREMENT: Final = "timeseries_measurement"
# url of the Grafana which reads that bucket - only used to offer a link in the web ui
CONF_GRAFANA_URL: Final = "grafana_url"
# api token of that Grafana - only needed to push the dashboards from the web ui
CONF_GRAFANA_TOKEN: Final = "grafana_token"

### Log levels per telegram category. They control what ends up in the Home Assistant log
### (logger 'eltako.telegrams'), independent of the telegram log file.
# log level of the whole integration (logger 'eltako'). Empty/'inherit' leaves it to the
# `logger:` configuration of Home Assistant - see observation/integration_log.py
CONF_LOG_LEVEL: Final = "log_level"
CONF_LOG_LEVEL_INCOMING: Final = "log_level_incoming"
CONF_LOG_LEVEL_OUTGOING: Final = "log_level_outgoing"
CONF_LOG_LEVEL_UNKNOWN_DEVICES: Final = "log_level_unknown_devices"
CONF_LOG_LEVEL_BUS_MESSAGES: Final = "log_level_bus_messages"
CONF_LOG_LEVEL_POLLING: Final = "log_level_polling"
CONF_LOG_LEVEL_DECODE_ERRORS: Final = "log_level_decode_errors"

TELEGRAM_LOGGER_NAME: Final = f"{DOMAIN}.telegrams"


class TelegramLogLevel(StrEnum):
    """Log level of one telegram category. 'off' means: do not log this category."""
    OFF = 'off'
    DEBUG = 'debug'
    INFO = 'info'
    WARNING = 'warning'


### Groups of the general settings (used to structure the web ui)
SETTING_GROUPS: Final = [
    ('general', "General", "Behaviour of the integration and its entities."),
    ('plug_and_play', "Plug & Play", "Detects gateways which are plugged in (FAM14, FGW14-USB, "
     "FAM-USB, USB300), reads their bus and adds every device which can be identified without "
     "any doubt. The same run can be triggered by hand with the button on the overview page."),
    ('web_ui', "Web UI", "This user interface."),
    ('telegram_log', "Telegram recording", "Live view, statistics and the telegram log file."),
    ('timeseries', "Timeseries export (Grafana)", "Writes every recorded telegram with its meta data "
     "(device, EEP, area, decoded values) into an InfluxDB bucket - analyse the history with Grafana. "
     "Works with InfluxDB 2.x and 1.8+ (v2 compatibility api)."),
    ('log_levels', "Log levels", "What this integration writes into the log - the level of the "
     "integration itself (logger 'eltako', also changeable on the Logs page) and one level per "
     "telegram category (logger 'eltako.telegrams'), to follow specific telegrams without "
     "flooding the log."),
]


class TelegramLogFormat(StrEnum):
    """Serialization format of the telegram log file."""
    JSONL = 'jsonl'     # one json object per line, best suited for analysis
    CSV = 'csv'         # spreadsheet friendly


class TelegramDirection(StrEnum):
    """Direction of a recorded telegram seen from Home Assistant."""
    INCOMING = 'incoming'
    OUTGOING = 'outgoing'


### Web UI (panel) of the integration. The frontend is part of this integration
### (custom_components/eltako/frontend) and contains all sub pages (overview, telegram
### logging, device statistics, about, ...).
PANEL_URL_PATH: Final = "eltako"                    # sidebar/url path: /eltako
PANEL_TITLE: Final = "ELTAKO EnOcean Tool"    # sidebar entry and heading of the web ui
# The heading of the web ui is the same name (frontend/eltako-panel.js, .brand-title) - a
# test compares both, so the two places cannot drift apart.
PANEL_ICON: Final = "mdi:access-point-network"   # radio/telegrams fit EnOcean better than a bus
PANEL_WEBCOMPONENT: Final = "eltako-panel"
PANEL_STATIC_URL: Final = "/eltako_frontend"        # url the frontend folder is served under
PANEL_JS_FILE: Final = "eltako-panel.js"            # entry point of the frontend

### First start: right after the integration was installed the web ui is opened once, so that
### nobody has to find it in the sidebar first. The tiny module below is loaded into the Home
### Assistant frontend for exactly that one navigation and removed again. (See core/onboarding.py)
PANEL_ONBOARDING_JS_FILE: Final = "eltako-onboarding.js"
PANEL_ONBOARDING_JS_URL: Final = f"{PANEL_STATIC_URL}/{PANEL_ONBOARDING_JS_FILE}"
# stored in the data of the core entry: the web ui was opened once already
CONF_ONBOARDING_SHOWN: Final = "onboarding_shown"

### Devices which are created through the web ui (stored in the options of the config entry)
CONF_UI_DEVICES: Final = "ui_devices"

### Websocket commands
WS_INTEGRATION_INFO: Final = "eltako/integration_info"
WS_FRONTEND_VERSION: Final = "eltako/frontend/version"
# what the integration is busy with right now - polled by every page of the web ui
WS_ACTIVITY: Final = "eltako/activity"
WS_DEVICE_FORM: Final = "eltako/devices/form"
WS_DEVICE_LIST: Final = "eltako/devices/list"
WS_DEVICE_ADD: Final = "eltako/devices/add"
WS_DEVICE_ADD_UNKNOWN: Final = "eltako/devices/add_unknown"
WS_DEVICE_UPDATE: Final = "eltako/devices/update"
WS_DEVICE_REMOVE: Final = "eltako/devices/remove"
# drop every device created in the web ui - the counterpart of a fresh detection run
WS_DEVICE_REMOVE_ALL: Final = "eltako/devices/remove_all"
WS_CONFIG_EXPORT: Final = "eltako/config/export"
WS_CONFIG_REMOVE_ALL: Final = "eltako/config/remove_all"
WS_STANDALONE_CONFIG_LIST: Final = "eltako/standalone/configurations/list"
WS_STANDALONE_CONFIG_IMPORT: Final = "eltako/standalone/configurations/import"
WS_STANDALONE_CONFIG_EXPORT: Final = "eltako/standalone/configurations/export"
WS_STANDALONE_CONFIG_SWITCH: Final = "eltako/standalone/configurations/switch"
WS_STANDALONE_CONFIG_SAVE: Final = "eltako/standalone/configurations/save"
WS_STANDALONE_CONFIG_LOAD: Final = "eltako/standalone/configurations/load"
WS_STANDALONE_CONFIG_LOAD_CONTENT: Final = "eltako/standalone/configurations/load_content"
WS_STANDALONE_CONFIG_LOAD_EMPTY: Final = "eltako/standalone/configurations/load_empty"
WS_STANDALONE_CONFIG_DETAILS: Final = "eltako/standalone/configurations/details"
WS_STANDALONE_CONFIG_STORAGE: Final = "eltako/standalone/configurations/storage"
WS_STANDALONE_CONFIG_DELETE: Final = "eltako/standalone/configurations/delete"
WS_DEVICE_TEACH_IN: Final = "eltako/devices/teach_in"
# which gateway switches an actuator: writes the sender address of the chosen gateway into
# the actuator *and* stores it as the sender of the device in Home Assistant, for one device
# or for a whole bus (config/sender_gateway.async_assign_sender_gateway)
WS_DEVICE_SENDER_GATEWAY: Final = "eltako/devices/sender_gateway"
WS_DEVICE_ACTIVITY: Final = "eltako/devices/activity"
WS_DEVICE_ACTIVITY_CLEAR: Final = "eltako/devices/activity_clear"
WS_HELP_CATALOG: Final = "eltako/help/catalog"
WS_ONBOARDING_CONSUME: Final = "eltako/onboarding/consume"
WS_SETTINGS_GET: Final = "eltako/settings/get"
WS_SETTINGS_SET: Final = "eltako/settings/set"
WS_SETTINGS_RESET: Final = "eltako/settings/reset"
WS_GATEWAY_SCAN: Final = "eltako/gateways/scan"
WS_GATEWAY_FORM: Final = "eltako/gateways/form"
WS_GRAFANA_SYNC: Final = "eltako/grafana/sync"
WS_GATEWAY_ADD: Final = "eltako/gateways/add"
WS_GATEWAY_UPDATE: Final = "eltako/gateways/update"
WS_GATEWAY_REMOVE: Final = "eltako/gateways/remove"
WS_GATEWAY_REPAIR: Final = "eltako/gateways/repair"
WS_GATEWAY_READ_BASE_ID: Final = "eltako/gateways/read_base_id"
WS_GATEWAY_BUS_BASE_ID: Final = "eltako/gateways/bus_base_id"
WS_PLUG_AND_PLAY_STATUS: Final = "eltako/plug_and_play/status"
WS_PLUG_AND_PLAY_RUN: Final = "eltako/plug_and_play/run"
WS_PLUG_AND_PLAY_CANCEL: Final = "eltako/plug_and_play/cancel"
# only detects, and creates nothing - the counterpart of RUN for a test of the detection
WS_PLUG_AND_PLAY_PROBE: Final = "eltako/plug_and_play/probe"
# serial bridge: publish a serial port over tcp / attach a published port as a pty
WS_BRIDGE_LIST: Final = "eltako/bridge/list"
WS_BRIDGE_START: Final = "eltako/bridge/start"
WS_BRIDGE_STOP: Final = "eltako/bridge/stop"
WS_BUS_MEMBERS: Final = "eltako/bus/members"
WS_BUS_READ_MEMORY: Final = "eltako/bus/read_memory"
# stop the running bus operation and release the bus - also when nothing seems to run,
# because a hanging scan cannot be told apart from an idle bus (gateway.cancel_bus_operation)
WS_BUS_CANCEL: Final = "eltako/bus/cancel"
WS_BUS_TEACH_IN_SENDERS: Final = "eltako/bus/teach_in_senders"
# write the sender addresses of *another* gateway into the actuators of a bus - what makes
# it possible to operate an installation which was programmed with a FAM14 through a
# wireless gateway afterwards (observation/bus_members.async_program_gateway_senders)
WS_BUS_PROGRAM_GATEWAY: Final = "eltako/bus/program_gateway"
# clear one taught-in sender out of the memory of a bus device
WS_BUS_DELETE_MEMORY_LINE: Final = "eltako/bus/delete_memory_line"
WS_SEND_TELEGRAM: Final = "eltako/send_telegram"
WS_SEND_TELEGRAM_FORM: Final = "eltako/send_telegram_form"

### Simulation: gateways and devices without any hardware (simulator.py)
WS_SIMULATOR_FORM: Final = "eltako/simulator/form"
WS_SIMULATOR_PRESET: Final = "eltako/simulator/preset"
WS_SIMULATOR_GATEWAY_ADD: Final = "eltako/simulator/gateway_add"
WS_SIMULATOR_GATEWAY_REMOVE: Final = "eltako/simulator/gateway_remove"
WS_SIMULATOR_BASE_ID: Final = "eltako/simulator/base_id"
WS_SIMULATOR_TEACH_IN: Final = "eltako/simulator/teach_in"
WS_SIMULATOR_ACTIVATE: Final = "eltako/simulator/activate"
WS_SIMULATOR_DEVICE_ADD: Final = "eltako/simulator/device_add"
WS_SIMULATOR_DEVICE_UPDATE: Final = "eltako/simulator/device_update"
WS_SIMULATOR_DEVICE_REMOVE: Final = "eltako/simulator/device_remove"
WS_SIMULATOR_TRIGGER: Final = "eltako/simulator/trigger"
WS_SIMULATOR_IMPORT: Final = "eltako/simulator/import"

### source of a config flow which was started from the web ui
SOURCE_UI_GATEWAY: Final = "ui_gateway"
WS_TELEGRAM_LOG_INFO: Final = "eltako/telegram_log/info"
WS_TELEGRAM_LOG_STATISTICS: Final = "eltako/telegram_log/statistics"
WS_TELEGRAM_LOG_RECENT: Final = "eltako/telegram_log/recent"
# which profiles fit *one* telegram, incl. what each of them makes of its data
WS_TELEGRAM_LOG_SUGGESTIONS: Final = "eltako/telegram_log/suggestions"
# Decode the most recent telegram for an address with the EEP selected in a device form.
WS_TELEGRAM_LOG_PREVIEW: Final = "eltako/telegram_log/preview"
# site survey: how well the radio gateways hear, and what arrives via a repeater
WS_RECEPTION_SURVEY: Final = "eltako/reception/survey"
WS_TELEGRAM_LOG_SUBSCRIBE: Final = "eltako/telegram_log/subscribe"
WS_TELEGRAM_LOG_CLEAR: Final = "eltako/telegram_log/clear"
WS_TELEGRAM_LOG_IMPORT: Final = "eltako/telegram_log/import"
WS_TELEGRAM_LOG_REFRESH_DEVICES: Final = "eltako/telegram_log/refresh_devices"
# one radio telegram as *every* gateway received it: who heard it, where the bytes differ and
# how strong the signal was (observation/radio_comparison.py)
WS_RADIO_COMPARISON: Final = "eltako/radio_comparison/report"
WS_RADIO_COMPARISON_CLEAR: Final = "eltako/radio_comparison/clear"

### Log of the integration itself (observation/integration_log.py)
WS_LOGS_RECENT: Final = "eltako/logs/recent"
WS_LOGS_LEVEL: Final = "eltako/logs/level"
WS_LOGS_CLEAR: Final = "eltako/logs/clear"

### Services of the telegram logger
SERVICE_CLEAR_TELEGRAM_LOG: Final = "clear_telegram_log"
SERVICE_EXPORT_TELEGRAM_LOG: Final = "export_telegram_log_to_timeseries"
SERVICE_INVALIDATE_COVER_POSITION: Final = "invalidate_cover_position"

class LANGUAGE_ABBREVIATION(StrEnum):
    LANG_ENGLISH = 'en'
    LANG_GERMAN = 'de'


PLATFORMS: Final = [
    Platform.LIGHT,
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.COVER,
    Platform.CLIMATE,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.FAN,
]


class GatewayDeviceType(str, Enum):
    GatewayEltakoFAM14 = 'fam14'
    GatewayEltakoFGW14USB = 'fgw14usb'
    GatewayEltakoFAMUSB = 'fam-usb'     # ESP2 transceiver: https://www.eltako.com/en/product/professional-standard-en/three-phase-energy-meters-and-one-phase-energy-meters/fam-usb/
    EltakoFTD14 = 'ftd14'
    EnOceanUSB300 = 'enocean-usb300'
    EltakoFAM14 = 'fam14'
    EltakoFGW14USB = 'fgw14usb'
    EltakoFAMUSB = 'fam-usb'
    USB300 = 'enocean-usb300'
    ESP3 = 'esp3-gateway'
    LAN = 'lan'
    MGW_LAN = 'mgw-lan'
    EUL_LAN = 'eul_lan'
    LAN_ESP2 = "lan-gw-esp2"
    VirtualNetworkAdapter = 'esp2-network-reverse-bridge'   # subtype of LAN_ESP2

    @classmethod
    def indexOf(cls, value):
        return list(cls).index(value)

    @classmethod
    def get_by_index(cls, index):
        return list(cls)[index]

    @classmethod
    def find(cls, value):
        for t in GatewayDeviceType:
            if t.value.lower() == value.lower():
                return t
        return None

    @classmethod
    def is_transceiver(cls, dev_type) -> bool:
        return dev_type in [GatewayDeviceType.GatewayEltakoFAMUSB, GatewayDeviceType.EnOceanUSB300, GatewayDeviceType.USB300, GatewayDeviceType.ESP3, GatewayDeviceType.LAN,
                            GatewayDeviceType.LAN_ESP2, GatewayDeviceType.MGW_LAN, GatewayDeviceType.EUL_LAN]

    @classmethod
    def is_bus_gateway(cls, dev_type) -> bool:
        # EltakoFAM14/EltakoFGW14USB are aliases of the Gateway* members above (same enum
        # value) and only listed for readability. EltakoFAMUSB used to be in this list, which
        # made the FAM-USB a bus gateway AND a transceiver at the same time - it is a wireless
        # transceiver, it sits on no RS485 bus.
        return dev_type in [GatewayDeviceType.GatewayEltakoFAM14, GatewayDeviceType.GatewayEltakoFGW14USB,
                            GatewayDeviceType.EltakoFAM14, GatewayDeviceType.EltakoFGW14USB]

    @classmethod
    def can_access_bus_memory(cls, dev_type) -> bool:
        """True only for the FAM14: the one bus gateway which may lock the bus and read or write
        the memories of the actuators (bus scan, teach-in, deleting a memory line).

        An FGW14-USB sits on the same RS485 bus but is not allowed to access the memories
        (docs/gateways/readme.md). Treating it like a FAM14 locked the bus and ran a scan of up
        to 64 positions through it which nothing answered - issue #248.
        """
        return dev_type in [GatewayDeviceType.GatewayEltakoFAM14, GatewayDeviceType.EltakoFAM14]

    @classmethod
    def is_esp2_gateway(cls, dev_type) -> bool:
        return dev_type in [GatewayDeviceType.GatewayEltakoFAM14, GatewayDeviceType.GatewayEltakoFGW14USB, GatewayDeviceType.GatewayEltakoFAMUSB,
                            GatewayDeviceType.EltakoFAM14, GatewayDeviceType.EltakoFAMUSB, GatewayDeviceType.EltakoFGW14USB, GatewayDeviceType.LAN_ESP2,
                            GatewayDeviceType.VirtualNetworkAdapter]

    @classmethod
    def is_lan_gateway(cls, dev_type) -> bool:
        return dev_type in [GatewayDeviceType.LAN, GatewayDeviceType.LAN_ESP2, GatewayDeviceType.MGW_LAN, GatewayDeviceType.EUL_LAN, GatewayDeviceType.VirtualNetworkAdapter]

BAUD_RATE_DEVICE_TYPE_MAPPING: dict = {
    GatewayDeviceType.GatewayEltakoFAM14: 57600,
    GatewayDeviceType.GatewayEltakoFGW14USB: 57600,
    GatewayDeviceType.GatewayEltakoFAMUSB: 9600,
    GatewayDeviceType.EnOceanUSB300: 57600,
    GatewayDeviceType.EltakoFAM14: 57600,
    GatewayDeviceType.EltakoFGW14USB: 57600,
    GatewayDeviceType.EltakoFAMUSB: 9600,
    GatewayDeviceType.USB300: 57600,
    GatewayDeviceType.ESP3: 57600,
    GatewayDeviceType.LAN: -1,
    GatewayDeviceType.LAN_ESP2: -1,
    GatewayDeviceType.MGW_LAN: -1,
    GatewayDeviceType.EUL_LAN: -1,
    GatewayDeviceType.VirtualNetworkAdapter: -1,
}
