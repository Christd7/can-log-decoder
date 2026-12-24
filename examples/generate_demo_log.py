"""Create the demo logs: a simulated 60 s drive with some typical log problems.

All data is synthetic. Usage: python examples/generate_demo_log.py
"""

import math
from pathlib import Path

import can
import cantools

HERE = Path(__file__).parent
GEAR_RATIO = [0, 120, 70, 48, 36, 29, 24]  # engine rpm per km/h, index = gear
SHIFT_UP_AT = [0, 20, 40, 65, 90, 120]  # km/h


def speed_at(t: float) -> float:
    """Stand still, accelerate to 100 km/h, cruise, brake to a stop."""
    if t < 5:
        return 0.0
    if t < 25:
        return 100 * math.sin((t - 5) / 20 * math.pi / 2)
    if t < 45:
        return 100 + 2 * math.sin(t)
    if t < 55:
        return (100 + 2 * math.sin(45)) * (1 - (t - 45) / 10)
    return 0.0


def build_frames() -> list[can.Message]:
    db = cantools.database.load_file(HERE / "demo.dbc")
    frames: list[can.Message] = []

    def send(t: float, name: str, signals: dict[str, float]) -> None:
        message = db.get_message_by_name(name)
        frames.append(
            can.Message(
                timestamp=t,
                arbitration_id=message.frame_id,
                is_extended_id=message.is_extended_frame,
                data=message.encode(signals),
                channel="can0",
            )
        )

    for step in range(600):  # one step = 100 ms
        t = step / 10
        speed = speed_at(t)
        driving = 3 <= t < 57
        braking = t < 3 or t >= 45
        gear = sum(speed >= limit for limit in SHIFT_UP_AT) if driving else 0
        rpm = max(800.0, speed * GEAR_RATIO[gear])
        throttle = 60 if 5 <= t < 25 else 20 if 25 <= t < 45 else 0

        send(
            t,
            "EngineData",
            {
                "EngineSpeed": rpm,
                "CoolantTemp": 20 + 60 * (1 - math.exp(-t / 25)),
                "ThrottlePosition": throttle,
            },
        )
        send(t + 0.002, "VehicleMotion", {"VehicleSpeed": speed, "BrakePressed": braking})
        if step % 5 == 0:
            send(
                t + 0.004,
                "GearboxStatus",
                {
                    "GearSelector": 3 if driving else 0,
                    "CurrentGear": gear,
                },
            )
        if step % 10 == 0:
            send(
                t + 0.006,
                "BatteryStatus",
                {
                    "BatteryVoltage": 14.2 + 0.1 * math.sin(t),
                    "BatteryCurrent": -12.5 if t < 1 else 8.0,
                },
            )
            # A control unit that is missing in the DBC file.
            frames.append(
                can.Message(
                    timestamp=t + 0.008,
                    arbitration_id=0x7A0,
                    is_extended_id=False,
                    data=[step % 256],
                    channel="can0",
                )
            )

    # A frame that is shorter than the DBC says, and an error frame.
    frames.append(
        can.Message(
            timestamp=30.05,
            arbitration_id=0x100,
            is_extended_id=False,
            data=[0x10, 0x27],
            channel="can0",
        )
    )
    frames.append(
        can.Message(timestamp=30.06, is_error_frame=True, dlc=8, data=[0] * 8, channel="can0")
    )
    return sorted(frames, key=lambda frame: frame.timestamp)


def main() -> None:
    frames = build_frames()
    for name in ("demo.log", "demo.asc"):
        with can.Logger(HERE / name) as logger:
            for frame in frames:
                logger(frame)
        print(f"Wrote {len(frames)} frames to {HERE / name}")


if __name__ == "__main__":
    main()
