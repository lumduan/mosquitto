#!/usr/bin/env python3
"""Publish a message to an MQTT topic."""

import argparse
import os
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt

# ── ANSI ─────────────────────────────────────────────────────────────────────
RST = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREY = "\033[90m"
B_GREEN = "\033[92m"


# ── helpers ───────────────────────────────────────────────────────────────────
def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def _box(title: str, width: int = 52) -> str:
    pad = width - len(title) - 2
    return (
        f"  ┌{'─' * width}┐\n"
        f"  │  {BOLD}{title}{RST}{' ' * pad}│\n"
        f"  └{'─' * width}┘"
    )


def _row(label: str, value: str) -> str:
    return f"  {DIM}{label:<12}{RST} {value}"


# ── main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    _load_dotenv(Path(__file__).parent.parent / ".env")

    p = argparse.ArgumentParser(description="MQTT publisher")
    p.add_argument("topic", help="topic to publish to")
    p.add_argument("message", help="message payload")
    p.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    p.add_argument("--username", default=os.environ.get("MQTT_USERNAME", ""))
    p.add_argument("--password", default=os.environ.get("MQTT_PASSWORD", ""))
    p.add_argument("--qos", type=int, choices=[0, 1, 2], default=0, help="QoS level (default: 0)")
    p.add_argument("--retain", action="store_true", help="set the retain flag")
    args = p.parse_args()

    print()
    print(_box("MQTT Publisher"))
    print()
    print(_row("Broker", f"{BOLD}{args.host}{RST}:{CYAN}{args.port}{RST}"))
    if args.username:
        print(_row("User", args.username))
    print()
    print(_row("Topic", f"{CYAN}{args.topic}{RST}"))
    print(_row("Payload", f"{YELLOW}{args.message}{RST}"))
    flags = []
    if args.qos:
        flags.append(f"QoS {args.qos}")
    if args.retain:
        flags.append("retain")
    if flags:
        print(_row("Flags", f"{DIM}{', '.join(flags)}{RST}"))
    print()

    connected = False

    def on_connect(client, userdata, connect_flags, reason_code, properties):
        nonlocal connected
        if reason_code.is_failure:
            print(f"  {RED}✗{RST}  Connection failed — {reason_code!s}\n")
            sys.exit(1)
        connected = True

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if args.username:
        client.username_pw_set(args.username, args.password)
    client.on_connect = on_connect

    try:
        print(f"  {DIM}Connecting…{RST}", end="", flush=True)
        client.connect(args.host, args.port, keepalive=10)
        client.loop_start()

        deadline = time.monotonic() + 5
        while not connected and time.monotonic() < deadline:
            time.sleep(0.05)

        if not connected:
            print(f"\r  {RED}✗{RST}  Timed out waiting for connection.\n")
            sys.exit(1)

        print(f"\r  {DIM}Publishing…{RST}", end="", flush=True)
        result = client.publish(args.topic, args.message, qos=args.qos, retain=args.retain)
        result.wait_for_publish(timeout=5)

        client.loop_stop()
        client.disconnect()

        ts = time.strftime("%H:%M:%S")
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"\r  {B_GREEN}✓{RST}  Published.  {GREY}{ts}{RST}\n")
        else:
            print(f"\r  {RED}✗{RST}  Publish failed (rc={result.rc})\n")
            sys.exit(1)

    except ConnectionRefusedError:
        print(f"\r  {RED}✗{RST}  Connection refused — is the broker running?\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print(f"\n  {DIM}Cancelled.{RST}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
