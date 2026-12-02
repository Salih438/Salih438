import asyncio
import json
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "firmware")]
from demo import DemoSensors, PH, TURBIDITY
from measurements import Monitor, check_curve, convert
from service import web_handler
from tools.record import TABLE, save


def monitor(capacity=4):
    return Monitor("DEMO-01", "simulation", "session-a", capacity, PH, TURBIDITY,
                   {"turbidity_ntu": (None, 10)})


class MeasurementTests(unittest.TestCase):
    def test_piecewise_conversion(self):
        self.assertEqual(convert(1700, TURBIDITY), (6, "ok"))
        self.assertEqual(convert(1200, PH), (8.5, "ok"))
        self.assertEqual(convert(2000, TURBIDITY), (0, "ok"))

    def test_invalid_and_uncalibrated(self):
        for mv, curve, state in [(None, PH, "read_error"), (0, PH, "adc_range"),
                                 (1000, (), "uncalibrated"), (2400, PH, "outside_calibration")]:
            self.assertEqual(convert(mv, curve), (None, state))

    def test_invalid_reference_data(self):
        for curve in [((500, 5),), ((500, 5), (500, 4)), ((500, 7), (800, 4), (1700, 8)),
                      ((300, 7), (800, 15)), ((0, 7), (800, 4))]:
            with self.assertRaises(ValueError):
                check_curve(curve, 0, 14)

    def test_sensor_failure_does_not_hide_other_channels(self):
        row = monitor().add(10, -127, 1500, None)
        self.assertIsNone(row["temp_c"])
        self.assertEqual(row["ph"], 7)
        self.assertEqual(row["turbidity_state"], "read_error")
        self.assertFalse(row["alerts"])

    def test_buffer_rollover_and_alert(self):
        m = monitor(2)
        for i, mv in enumerate([1900, 1850, 1200]):
            m.add(1000*i, 19, 1500, mv)
        self.assertEqual([r["seq"] for r in m.rows], [2, 3])
        self.assertEqual(m.rows[-1]["alerts"], ["turbidity_ntu"])

    def test_archive_retry_and_restart(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute(TABLE)
        m = monitor()
        m.add(250, 18.5, 100, 1760)
        data = dict(source=m.source, session=m.session, device=m.device, readings=m.rows, uptime_ms=1250)
        save(db, data, 2)
        save(db, data, 3)
        data["session"] = "session-b"
        save(db, data, 10)
        rows = db.execute("SELECT estimated_utc,ph,ph_mv,source FROM readings ORDER BY session").fetchall()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ("1970-01-01T00:00:01+00:00", None, 100, "simulation"))


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.monitor = monitor()
        handler = web_handler(self.monitor, lambda: 6000, str(ROOT / "firmware" / "panel.html"))
        self.server = await asyncio.start_server(handler, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()

    async def get(self, path):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        writer.write(("GET " + path + " HTTP/1.1\r\nHost: localhost\r\n\r\n").encode())
        await writer.drain()
        raw = await reader.read()
        writer.close()
        await writer.wait_closed()
        return raw.split(b"\r\n\r\n", 1)

    async def test_empty_history(self):
        _, body = await self.get("/api/readings")
        self.assertEqual(json.loads(body)["readings"], [])

    async def test_api_roundtrip(self):
        values = await DemoSensors("probe-offline").read()
        self.monitor.add(5000, *values)
        _, body = await self.get("/api/readings")
        payload = json.loads(body)
        self.assertEqual(payload["source"], "simulation")
        self.assertEqual(payload["readings"][0]["temp_state"], "read_error")
        self.assertEqual(payload["uptime_ms"], 6000)

    async def test_serves_panel_and_rejects_unknown_path(self):
        header, html = await self.get("/")
        self.assertIn(b"200 OK", header)
        self.assertEqual(html, (ROOT / "firmware" / "panel.html").read_bytes())
        header, _ = await self.get("/other")
        self.assertIn(b"404", header)


if __name__ == "__main__":
    unittest.main()
