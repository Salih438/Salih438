"""Deneyap Kart startup. Copy this file to the board as /main.py."""
import asyncio
import binascii
import os
import time

import settings
from measurements import Monitor, check_period
from service import collect, web_handler


class Clock:
    def __init__(self):
        self.last = time.ticks_ms()
        self.elapsed = 0

    def ms(self):
        current = time.ticks_ms()
        self.elapsed += time.ticks_diff(current, self.last)
        self.last = current
        return self.elapsed


async def serve_on_wifi(wlan, connecting, ssid, password, handler):
    """Let the ESP32 reconnect while the independent measurement loop keeps running."""
    server = None
    bound_address = None
    requested = False
    try:
        while True:
            try:
                if not wlan.active():
                    wlan.active(True)
                address = wlan.ifconfig()[0] if wlan.isconnected() else None
                if address and wlan.config("ssid") != ssid:
                    # A soft reset may leave the station associated with its previous network.
                    wlan.disconnect()
                    address = None
                    requested = False
                if server is not None and address != bound_address:
                    server.close()
                    await server.wait_closed()
                    server = None
                if address and server is None:
                    server = await asyncio.start_server(handler, address, 80)
                    bound_address = address
                    print("Panel: http://" + address)
                elif not address and (not requested or wlan.status() != connecting):
                    wlan.connect(ssid, password)
                    requested = True
            except OSError as exc:
                print("Wi-Fi / panel:", exc)
            await asyncio.sleep(5)
    finally:
        if server is not None:
            server.close()
            await server.wait_closed()


async def main():
    import network
    from sensors import Sensors
    from wifi import PASSWORD, SSID

    check_period(settings.PERIOD_S)
    clock = Clock()
    session = binascii.hexlify(os.urandom(8)).decode()
    monitor = Monitor(settings.DEVICE, "device", session, settings.CAPACITY,
                      settings.PH_CURVE, settings.TURBIDITY_CURVE, settings.LIMITS)
    sensors = Sensors()
    handler = web_handler(monitor, clock.ms, "panel.html", settings.PERIOD_S)
    wlan = network.WLAN(network.WLAN.IF_STA)
    panel_task = asyncio.create_task(serve_on_wifi(wlan, network.STAT_CONNECTING, SSID, PASSWORD, handler))
    try:
        await collect(monitor, sensors, clock.ms, settings.PERIOD_S)
    finally:
        panel_task.cancel()
        try:
            await panel_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    asyncio.run(main())
