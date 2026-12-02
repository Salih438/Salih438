"""Deneyap Kart startup. Copy this file to the board as /main.py."""
import asyncio
import binascii
import network
import os
import time

import settings
from measurements import Monitor
from sensors import Sensors
from service import run
from wifi import PASSWORD, SSID


class Clock:
    def __init__(self):
        self.last = time.ticks_ms()
        self.elapsed = 0

    def ms(self):
        current = time.ticks_ms()
        self.elapsed += time.ticks_diff(current, self.last)
        self.last = current
        return self.elapsed


async def show_address(wlan):
    previous = None
    while True:
        address = wlan.ifconfig()[0] if wlan.isconnected() else None
        if address != previous:
            print("Panel:", "http://" + address if address else "Wi-Fi offline")
            previous = address
        await asyncio.sleep(2)


async def main():
    if settings.PERIOD_S < 1:
        raise ValueError("PERIOD_S must be at least 1")
    wlan = network.WLAN(network.WLAN.IF_STA)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    asyncio.create_task(show_address(wlan))
    session = binascii.hexlify(os.urandom(8)).decode()
    monitor = Monitor(settings.DEVICE, "device", session, settings.CAPACITY,
                      settings.PH_CURVE, settings.TURBIDITY_CURVE, settings.LIMITS)
    await run(monitor, Sensors(), Clock().ms, "panel.html", "0.0.0.0", 80, settings.PERIOD_S)


asyncio.run(main())
