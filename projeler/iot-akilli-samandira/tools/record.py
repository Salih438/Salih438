"""Archive the buoy's recent samples to SQLite from a computer on the same LAN."""
import argparse
from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
import sqlite3
import time
from urllib.error import URLError
from urllib.request import urlopen

TABLE = """CREATE TABLE IF NOT EXISTS readings (
    source TEXT, device TEXT, session TEXT, seq INTEGER, estimated_utc TEXT,
    uptime_ms INTEGER, temp_c REAL, ph REAL, turbidity_ntu REAL,
    ph_mv INTEGER, turbidity_mv INTEGER, temp_state TEXT, ph_state TEXT,
    turbidity_state TEXT, alerts TEXT, PRIMARY KEY (source, device, session, seq)
)"""


FIELDS = ("temp_c", "ph", "turbidity_ntu", "ph_mv", "turbidity_mv")
STATES = ("temp_state", "ph_state", "turbidity_state")


def validate_snapshot(data):
    if not isinstance(data, dict):
        raise ValueError("Geçersiz veri paketi")
    identifiers = (data.get("source"), data.get("device"), data.get("session"))
    if not all(isinstance(key, str) and key.strip() for key in identifiers):
        raise ValueError("Cihaz veya oturum bilgisi eksik")
    uptime = data.get("uptime_ms")
    if type(uptime) is not int or uptime < 0 or not isinstance(data.get("readings"), list):
        raise ValueError("Geçersiz ölçüm listesi veya cihaz süresi")
    last_seq, last_time = None, 0
    for row in data["readings"]:
        if not isinstance(row, dict):
            raise ValueError("Geçersiz ölçüm satırı")
        seq, timestamp = row.get("seq"), row.get("uptime_ms")
        if type(seq) is not int or seq < 1 or (last_seq is not None and seq != last_seq + 1):
            raise ValueError("Ölçüm sıra numaraları tutarsız")
        if type(timestamp) is not int or not last_time <= timestamp <= uptime:
            raise ValueError("Ölçüm zamanı cihaz süresiyle tutarsız")
        for field in FIELDS:
            if field not in row:
                raise ValueError("Eksik sensör değeri: " + field)
            value = row[field]
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
                raise ValueError("Geçersiz sensör değeri: " + field)
        if not all(isinstance(row.get(k), str) and row[k] for k in STATES):
            raise ValueError("Sensör durum kodu eksik")
        if not isinstance(row.get("alerts"), list) or not all(isinstance(k, str) for k in row["alerts"]):
            raise ValueError("Geçersiz uyarı listesi")
        last_seq, last_time = seq, timestamp


def save(connection, data, received_s):
    validate_snapshot(data)
    rows = data["readings"]
    if not rows:
        return None
    identity = (data["source"], data["device"], data["session"])
    anchor = received_s - data["uptime_ms"] / 1000
    with connection:
        previous, = connection.execute(
            "SELECT MAX(seq) FROM readings WHERE source=? AND device=? AND session=?", identity
        ).fetchone()
        for row in rows:
            estimated = datetime.fromtimestamp(anchor + row["uptime_ms"] / 1000, timezone.utc)
            connection.execute(
                "INSERT INTO readings (source,device,session,seq,estimated_utc,uptime_ms,"
                "temp_c,ph,turbidity_ntu,ph_mv,turbidity_mv,temp_state,ph_state,turbidity_state,alerts) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source,device,session,seq) DO NOTHING",
                (*identity, row["seq"], estimated.isoformat(), row["uptime_ms"],
                 *(row[k] for k in FIELDS), *(row[k] for k in STATES), json.dumps(row["alerts"])),
            )
    expected = (previous or 0) + 1
    if rows[0]["seq"] > expected:
        return expected, rows[0]["seq"] - 1
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Panel address, e.g. http://127.0.0.1:8080")
    parser.add_argument("--db", default="samandira.sqlite3")
    parser.add_argument("--once", action="store_true", help="Archive one snapshot, then exit")
    args = parser.parse_args()
    connection = sqlite3.connect(args.db)
    try:
        connection.execute(TABLE)
        while True:
            try:
                with urlopen(args.url.rstrip("/") + "/api/readings", timeout=5) as response:
                    data = json.load(response)
                gap = save(connection, data, time.time())
                if gap:
                    print("%s / %s: arşivde eksik sıra numaraları %d–%d" %
                          (data["device"], data["session"], *gap), flush=True)
            except (URLError, HTTPException, OSError, ValueError, OverflowError) as exc:
                if args.once:
                    raise SystemExit(str(exc))
                print("Veri alınamadı:", exc, flush=True)
            if args.once:
                break
            time.sleep(5)
    except KeyboardInterrupt:
        pass
    finally:
        connection.close()


if __name__ == "__main__":
    main()
