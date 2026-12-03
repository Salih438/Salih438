"""Small read-only HTTP service for both MicroPython and desktop Python."""
import asyncio
import json

from measurements import check_period


async def read_request(reader):
    header = b""
    while b"\r\n\r\n" not in header:
        part = await reader.read(256)
        if not part or len(header) + len(part) > 3072:
            return None, None
        header += part
    fields = header.split(b"\r\n", 1)[0].split()
    if len(fields) != 3:
        return None, None
    return fields[0], fields[1].split(b"?", 1)[0]


async def write(writer, data):
    writer.write(data)
    await writer.drain()


def web_handler(monitor, clock_ms, panel_path, period_s=None):
    async def respond(reader, writer):
        method, path = await read_request(reader)
        if method is None:
            await write(writer, b"HTTP/1.0 400 Bad Request\r\n\r\n")
        elif method != b"GET":
            await write(writer, b"HTTP/1.0 405 Method Not Allowed\r\nAllow: GET\r\n\r\n")
        elif path == b"/":
            try:
                panel = open(panel_path, "rb")
            except OSError:
                await write(writer, b"HTTP/1.0 500 Internal Server Error\r\n\r\nPanel unavailable")
                return
            with panel:
                await write(writer, b"HTTP/1.0 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\n\r\n")
                while True:
                    part = panel.read(1024)
                    if not part:
                        break
                    await write(writer, part)
        elif path == b"/api/readings":
            rows = monitor.rows[:]
            meta = dict(device=monitor.device, source=monitor.source, session=monitor.session,
                        uptime_ms=clock_ms(), capacity=monitor.capacity)
            if period_s is not None:
                meta["sample_period_s"] = period_s
            await write(writer, b"HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nCache-Control: no-store\r\n\r\n")
            await write(writer, json.dumps(meta)[:-1].encode() + b',"readings":[')
            for i, row in enumerate(rows):
                await write(writer, (b"," if i else b"") + json.dumps(row).encode())
            await write(writer, b"]}")
        else:
            await write(writer, b"HTTP/1.0 404 Not Found\r\n\r\n")

    async def handle(reader, writer):
        try:
            await asyncio.wait_for(respond(reader, writer), 10)
        except (OSError, asyncio.TimeoutError):
            pass
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass
    return handle


async def collect(monitor, sensors, clock_ms, period_s):
    check_period(period_s)
    while True:
        start = clock_ms()
        values = await sensors.read()
        monitor.add(clock_ms(), *values)
        delay = period_s - (clock_ms() - start) / 1000
        await asyncio.sleep(max(0, delay))


async def run(monitor, sensors, clock_ms, panel_path, host, port, period_s):
    check_period(period_s)
    handler = web_handler(monitor, clock_ms, panel_path, period_s)
    server = await asyncio.start_server(handler, host, port)
    try:
        print("Panel: http://%s:%d" % (host, port))
        await collect(monitor, sensors, clock_ms, period_s)
    finally:
        server.close()
        await server.wait_closed()
