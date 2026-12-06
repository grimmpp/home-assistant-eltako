"""EnOcean profile for the bidirectional MD15 heating actuator."""

from eltakobus.eep import EEP, EEPMetadata
from eltakobus.error import WrongOrgError
from eltakobus.message import Regular4BSMessage


class MD15Reply(Regular4BSMessage):
    """An outgoing telegram that retains the sender learned by the FTD14."""

    def __init__(self, address, data, status=0):
        super().__init__(address=address, data=data, status=status, outgoing=True)


class A5_20_01(EEP):
    """Battery-powered heating valve actuator, actuator-to-controller data."""

    metadata = EEPMetadata(
        "", "MD15 heating actuator", "Battery-powered bidirectional heating valve", 0x07
    )
    ENCODABLE = False

    @classmethod
    def decode_message(cls, msg):
        if msg.org != 0x07:
            raise WrongOrgError

        db3, db2, db1, db0 = msg.data
        return cls(
            valve_position=min(db3, 100),
            current_temperature=db1 * 40.0 / 255.0,
            service_mode=bool(db2 & 0x80),
            battery_ok=bool(db2 & 0x10),
            temperature_sensor_failure=bool(db2 & 0x04),
            window_open=bool(db2 & 0x02),
            learn_button=bool(db0 & 0x08),
        )

    @classmethod
    def encode_teach_in_response(cls, address, *, status=0):
        """Encode the MD15-FTL-HE bidirectional 4BS teach-in acknowledgement."""
        return MD15Reply(
            address, bytes.fromhex("80 08 0A F0"), status=status,
        )

    @classmethod
    def encode_control_message(
        cls,
        address,
        target_temperature,
        room_temperature,
        *,
        valve_closed=False,
        summer_mode=False,
        run_init=False,
        learn_button=True,
    ):
        """Encode the controller-to-actuator response telegram."""
        target_temperature = max(0.0, min(40.0, float(target_temperature)))
        room_temperature = max(0.0, min(40.0, float(room_temperature)))

        db3 = round(target_temperature / 40.0 * 255.0)
        db2 = round((40.0 - room_temperature) / 40.0 * 255.0)

        db1 = 0x04  # Temperature setpoint / internal PI controller.
        if run_init:
            db1 |= 0x80
        if valve_closed:
            db1 |= 0x10
        if summer_mode:
            db1 |= 0x08

        db0 = 0x08 if learn_button else 0x00
        return MD15Reply(
            address, bytes((db3, db2, db1, db0)),
        )

    def __init__(
        self,
        valve_position=0,
        current_temperature=0.0,
        service_mode=False,
        battery_ok=True,
        temperature_sensor_failure=False,
        window_open=False,
        learn_button=True,
    ):
        self.valve_position = valve_position
        self.current_temperature = current_temperature
        self.service_mode = service_mode
        self.battery_ok = battery_ok
        self.low_battery = not battery_ok
        self.temperature_sensor_failure = temperature_sensor_failure
        self.window_open = window_open
        self.learn_button = learn_button
