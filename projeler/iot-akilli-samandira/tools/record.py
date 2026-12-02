"""Archive the buoy's recent samples to SQLite from a computer on the same LAN."""
import argparse
from datetime import datetime, timezone
import json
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


def save(connection, data, received_s):
    anchor = received_s - data["uptime_ms"] / 1000
    with connection:
        for row in data["readings"]:
            estimated = datetime.fromtimestamp(anchor + row["uptime_ms"] / 1000, timezone.utc)
            connection.execute(
                "INSERT INTO readings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(source,device,session,seq) DO NOTHING",
                (data["source"], data["device"], data["session"], row["seq"], estimated.isoformat(),
                 row["uptime_ms"], row["temp_c"], row["ph"], row["turbidity_ntu"],
                 row["ph_mv"], row["turbidity_mv"], row["temp_state"], row["ph_state"],
                 row["turbidity_state"], json.dumps(row["alerts"])),
            )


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
                save(connection, data, time.time())
            except (URLError, OSError, ValueError, KeyError) as exc:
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
