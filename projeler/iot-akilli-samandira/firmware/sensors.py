"""Drivers for one externally powered DS18B20 and two conditioned ADC outputs."""
import asyncio
from machine import ADC, Pin
import ds18x20
import onewire

from settings import PH_PIN, TEMP_PIN, TURBIDITY_PIN


def median_mv(adc):
    try:
        readings = sorted(adc.read_uv() // 1000 for _ in range(5))
        return readings[2]
    except (OSError, ValueError):
        return None


class Sensors:
    def __init__(self):
        self.thermometer = ds18x20.DS18X20(onewire.OneWire(Pin(TEMP_PIN)))
        self.ph = ADC(Pin(PH_PIN), atten=ADC.ATTN_11DB)
        self.turbidity = ADC(Pin(TURBIDITY_PIN), atten=ADC.ATTN_11DB)

    async def read(self):
        temp = None
        try:
            probes = [rom for rom in self.thermometer.scan() if rom[0] == 0x28]
            if len(probes) == 1:
                self.thermometer.convert_temp()
                await asyncio.sleep(0.75)
                temp = self.thermometer.read_temp(probes[0])
        except Exception as exc:
            # Some bundled ds18x20 releases raise a plain Exception on CRC failure.
            if not isinstance(exc, (OSError, ValueError, AssertionError, onewire.OneWireError)) and str(exc) != "CRC error":
                raise
        return temp, median_mv(self.ph), median_mv(self.turbidity)
