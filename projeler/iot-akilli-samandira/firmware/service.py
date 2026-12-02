"""Small read-only HTTP service for both MicroPython and desktop Python."""
import asyncio
import json


async def read_path(reader):
    header = b""
    while b"\r\n\r\n" not in header:
        part = await reader.read(256)
        if not part or len(header) + len(part) > 3072:
            return None
        header += part
    line = header.split(b"\r\n", 1)[0].split()
    if len(line) != 3 or line[0] != b"GET":
        return None
    return line[1].split(b"?", 1)[0]


async def write(writer, data):
    writer.write(data)
    await writer.drain()


def web_handler(monitor, clock_ms, panel_path):
    async def handle(reader, writer):
        try:
            path = await asyncio.wait_for(read_path(reader), 4)
            if path == b"/":
                content_type = "text/html; charset=utf-8"
            elif path == b"/api/readings":
                content_type = "application/json"
            else:
                await write(writer, b"HTTP/1.0 404 Not Found\r\nConnection: close\r\n\r\n")
                return
            header = "HTTP/1.0 200 OK\r\nContent-Type: %s\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n"
            await write(writer, (header % content_type).encode())
            if path == b"/":
                with open(panel_path, "rb") as panel:
                    while True:
                        part = panel.read(1024)
                        if not part:
                            break
                        await write(writer, part)
            else:
                rows = monitor.rows[:]
                meta = dict(device=monitor.device, source=monitor.source, session=monitor.session,
                            uptime_ms=clock_ms(), capacity=monitor.capacity)
                await write(writer, json.dumps(meta)[:-1].encode() + b',"readings":[')
                for i, row in enumerate(rows):
                    await write(writer, (b"," if i else b"") + json.dumps(row).encode())
                await write(writer, b"]}")
        except (OSError, asyncio.TimeoutError):
            pass
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass
    return handle


async def run(monitor, sensors, clock_ms, panel_path, host, port, period_s):
    server = await asyncio.start_server(web_handler(monitor, clock_ms, panel_path), host, port)
    try:
        while True:
            start = clock_ms()
            values = await sensors.read()
            monitor.add(clock_ms(), *values)
            delay = period_s - (clock_ms() - start) / 1000
            await asyncio.sleep(max(0, delay))
    finally:
        server.close()
        await server.wait_closed()
