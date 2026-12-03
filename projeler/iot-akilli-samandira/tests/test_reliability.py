import asyncio
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "firmware")]
from demo import DemoSensors, PH, TURBIDITY
from main import serve_on_wifi
from measurements import Monitor, check_period
from service import collect, web_handler
from tools.record import TABLE, save


def monitor(capacity=3, limits=None):
    return Monitor("test", "device", "session", capacity, PH, TURBIDITY, limits or {})


def packet(m):
    return dict(source=m.source, session=m.session, device=m.device,
                uptime_ms=m.rows[-1]["uptime_ms"], readings=m.rows[:])


class ConfigurationTests(unittest.TestCase):
    def test_capacity_is_a_positive_integer(self):
        for value in (0, -1, 2.5, True, float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                monitor(value)

    def test_empty_device_name_is_rejected_before_collecting(self):
        with self.assertRaises(ValueError):
            Monitor(" ", "device", "session", 3, (), (), {})

    def test_period_is_finite(self):
        for value in ("10", 0, True, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_period(value)
        check_period(1.5)

    def test_thresholds_are_finite(self):
        for value in ("7", float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                monitor(limits={"ph": (None, value)})
        monitor(limits={"ph": (6.5, None)})

    def test_failed_readings_can_be_serialized_as_standard_json(self):
        row = monitor().add(100, float("nan"), float("nan"), float("inf"))
        json.dumps(row, allow_nan=False)
        self.assertEqual([row[k] for k in ("temp_state", "ph_state", "turbidity_state")], ["read_error"] * 3)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute(TABLE)
        self.m = monitor()
        self.m.add(0, 20, 1300, 1500)

    def test_missed_samples_reported_once_across_polls(self):
        self.assertIsNone(save(self.db, packet(self.m), 2000))
        for i in range(1, 8):
            self.m.add(i * 1000, 20, 1300, 1500)
        self.assertEqual(save(self.db, packet(self.m), 2010), (2, 5))
        self.assertIsNone(save(self.db, packet(self.m), 2011))
        self.assertEqual(self.db.execute("SELECT seq FROM readings ORDER BY seq").fetchall(),
                         [(1,), (6,), (7,), (8,)])

    def test_partial_packet_is_not_committed(self):
        self.m.add(1000, 20, 1400, 1650)
        valid = packet(self.m)
        for key, bad in [("uptime_ms", 1200), ("seq", True), ("ph_mv", "err"), ("alerts", None)]:
            data = deepcopy(valid)
            data["readings"][1][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                save(self.db, data, 2000)
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM readings").fetchone(), (0,))
        self.assertIsNone(save(self.db, valid, 2001))

    def test_first_poll_after_rollover_and_new_session(self):
        for i in range(1, 5):
            self.m.add(i * 1000, 21, 1300, 1500)
        self.assertEqual(save(self.db, packet(self.m), 2000), (1, 2))
        self.m = monitor()
        self.m.session = "reboot"
        self.m.add(0, 21, 1300, 1500)
        self.assertIsNone(save(self.db, packet(self.m), 2001))

    def test_bad_envelopes_rejected_and_empty_boot_accepted(self):
        data = packet(self.m)
        for bad in (None, [], dict(data, readings=None), dict(data, session=None)):
            with self.assertRaises(ValueError):
                save(self.db, bad, 2000)
        self.assertIsNone(save(self.db, dict(data, readings=[]), 2000))


class DeviceFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_probe_crc_missing_and_recovery(self):
        drivers = dict(machine=Mock(), onewire=SimpleNamespace(OneWireError=OSError), ds18x20=Mock())
        spec = importlib.util.spec_from_file_location("board_sensors", ROOT / "firmware/sensors.py")
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, drivers):
            spec.loader.exec_module(module)
        sensors = module.Sensors.__new__(module.Sensors)
        sensors.ph, sensors.turbidity = Mock(), Mock()
        sensors.ph.read_uv.return_value = 1_400_000
        sensors.turbidity.read_uv.return_value = 1_750_000
        sensors.thermometer = Mock()
        rom = bytes([0x28]) + bytes(7)
        sensors.thermometer.scan.side_effect = [[], [rom], [rom]]
        sensors.thermometer.read_temp.side_effect = [Exception("CRC error"), 19.25]
        with patch.object(module.asyncio, "sleep", new_callable=AsyncMock):
            results = [await sensors.read() for _ in range(3)]
        self.assertEqual(results, [(None, 1400, 1750), (None, 1400, 1750), (19.25, 1400, 1750)])

    async def test_soft_reset_switches_from_previous_wifi_before_serving(self):
        wlan = Mock()
        wlan.active.return_value = wlan.isconnected.return_value = True
        wlan.ifconfig.return_value = ("192.0.2.7",)
        wlan.config.return_value = "previous-ssid"
        with patch.object(asyncio, "sleep", side_effect=asyncio.CancelledError), \
             patch.object(asyncio, "start_server", new_callable=AsyncMock) as listen:
            with self.assertRaises(asyncio.CancelledError):
                await serve_on_wifi(wlan, 1, "selected-ssid", "password", None)
        listen.assert_not_awaited()
        wlan.disconnect.assert_called_once()
        wlan.connect.assert_called_once_with("selected-ssid", "password")

    async def test_offline_samples_survive_bind_failure_and_ip_change(self):
        # Advance both tasks without a physical board or wall-clock sleeps.
        original_sleep = asyncio.sleep
        wlan = Mock()
        wlan.active.return_value = True
        wlan.config.return_value = "ssid"
        wlan.status.return_value = 0
        wlan.connect.side_effect = OSError("access point unavailable")
        addresses = iter([None, "192.0.2.1", "192.0.2.1", None, "192.0.2.2"])
        address = None
        def connected():
            nonlocal address
            address = next(addresses, None)
            return address is not None
        wlan.isconnected.side_effect = connected
        wlan.ifconfig.side_effect = lambda: (address,)
        server_a, server_b = Mock(), Mock()
        server_a.wait_closed = AsyncMock()
        server_b.wait_closed = AsyncMock()
        listen = AsyncMock(side_effect=[OSError("bind"), server_a, server_b])
        m = monitor(20)
        async def yield_once(_):
            await original_sleep(0)
        with patch.object(asyncio, "sleep", yield_once), patch.object(asyncio, "start_server", listen):
            wifi = asyncio.create_task(serve_on_wifi(wlan, 1, "ssid", "password", None))
            sampling = asyncio.create_task(collect(m, DemoSensors("event"), lambda: m.sequence * 1000, 10))
            try:
                for _ in range(5):
                    await original_sleep(0)
                self.assertEqual(listen.await_count, 3)
                self.assertEqual(listen.await_args.args[1], "192.0.2.2")
                self.assertGreaterEqual(m.sequence, 5)
                server_a.close.assert_called_once()
            finally:
                wifi.cancel()
                sampling.cancel()
                await asyncio.gather(wifi, sampling, return_exceptions=True)
        server_b.close.assert_called_once()


class HttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_panel_error_while_api_remains_available(self):
        handler = web_handler(monitor(), lambda: 0, "/missing-panel-test.html", 10)
        server = await asyncio.start_server(handler, "127.0.0.1", 0)
        async with server:
            for path, status in (("GET /", 500), ("POST /", 405), ("GET /api/readings", 200)):
                reader, writer = await asyncio.open_connection("127.0.0.1", server.sockets[0].getsockname()[1])
                writer.write((path + " HTTP/1.0\r\n\r\n").encode())
                await writer.drain()
                response = await reader.read()
                writer.close()
                await writer.wait_closed()
                self.assertEqual(int(response.split()[1]), status)
                if status == 200:
                    self.assertEqual(json.loads(response.split(b"\r\n\r\n", 1)[1])["sample_period_s"], 10)


if __name__ == "__main__":
    unittest.main()
