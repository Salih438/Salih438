"""Run the buoy panel locally with generated probe signals (Python 3.9+)."""
import argparse
import asyncio
import math
import secrets
import sys
import time
from pathlib import Path

FIRMWARE = Path(__file__).resolve().parent / "firmware"
sys.path.insert(0, str(FIRMWARE))
from measurements import Monitor
from service import run

# Simulator-only transfer curves. Never copy these values to a probe.
PH = ((900, 10), (1500, 7), (2100, 4))
TURBIDITY = ((800, 30), (1400, 12), (2000, 0))
PERIOD_S = 5
HISTORY = 24


class DemoSensors:
    def __init__(self, scenario):
        self.scenario = scenario
        self.index = 0

    def sample(self):
        t = self.index
        self.index += 1
        temp = round(18.7 + 0.55 * math.sin(t / 5), 2)
        ph_mv = round(1440 + 35 * math.sin(t / 7))
        turb_mv = round(1860 + 55 * math.cos(t / 5))
        if self.scenario == "event" and 12 <= t % 36 <= 22:
            turb_mv -= 660
        if self.scenario == "probe-offline":
            temp = None
        return temp, ph_mv, turb_mv

    async def read(self):
        return self.sample()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="Dinlenecek adres (varsayılan: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--scenario", choices=["event", "uncalibrated", "probe-offline"], default="event")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port 1 ile 65535 arasında olmalı")
    sensors = DemoSensors(args.scenario)
    ph, turb = ((), ()) if args.scenario == "uncalibrated" else (PH, TURBIDITY)
    monitor = Monitor("DEMO-01", "simulation", secrets.token_hex(8), 60, ph, turb,
                      {"turbidity_ntu": (None, 10)})
    for i in range(HISTORY):
        monitor.add(i * PERIOD_S * 1000, *sensors.sample())
    start = time.monotonic() - HISTORY * PERIOD_S
    def clock_ms():
        return round((time.monotonic() - start) * 1000)
    try:
        asyncio.run(run(monitor, sensors, clock_ms, str(FIRMWARE / "panel.html"),
                        args.host, args.port, PERIOD_S))
    except OSError as exc:
        parser.exit(1, "Panel açılamadı: %s\n" % exc)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
