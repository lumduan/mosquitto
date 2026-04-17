#!/usr/bin/env python3
"""Subscribe to MQTT topics and stream messages to the terminal."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

# ── ANSI ─────────────────────────────────────────────────────────────────────
RST = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREY = "\033[90m"
B_GREEN = "\033[92m"
B_CYAN = "\033[96m"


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


def _sep(width: int = 54) -> str:
    return f"  {DIM}{'─' * width}{RST}"


# ── main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    _load_dotenv(Path(__file__).parent.parent / ".env")

    p = argparse.ArgumentParser(description="MQTT subscriber")
    p.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    p.add_argument("--topic", default=os.environ.get("MQTT_TOPIC", "test/#"))
    p.add_argument("--username", default=os.environ.get("MQTT_USERNAME", ""))
    p.add_argument("--password", default=os.environ.get("MQTT_PASSWORD", ""))
    args = p.parse_args()

    print()
    print(_box("MQTT Subscriber"))
    print()
    print(_row("Broker", f"{BOLD}{args.host}{RST}:{CYAN}{args.port}{RST}"))
    print(_row("Topic", f"{YELLOW}{args.topic}{RST}"))
    if args.username:
        print(_row("User", args.username))
    print()

    def on_connect(client, userdata, connect_flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"  {RED}✗{RST}  Connection failed — {reason_code!s}\n")
            sys.exit(1)
        print(f"  {B_GREEN}✓{RST}  Connected.  Listening for messages  {DIM}(Ctrl+C to exit){RST}\n")
        print(_sep())
        print(
            f"  {DIM}{'time':<14}{'topic':<34}payload{RST}"
        )
        print(_sep())
        client.subscribe(args.topic)

    def on_message(client, userdata, msg):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        topic = msg.topic
        payload = msg.payload.decode(errors="replace")
        print(f"  {GREY}{ts:<14}{RST}{B_CYAN}{topic:<34}{RST}{payload}")

    def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"\n  {YELLOW}!{RST}  Disconnected unexpectedly — {reason_code!s}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if args.username:
        client.username_pw_set(args.username, args.password)

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    try:
        client.connect(args.host, args.port, keepalive=60)
        client.loop_forever()
    except KeyboardInterrupt:
        print(f"\n\n  {DIM}Stopped.{RST}\n")
        client.disconnect()
    except ConnectionRefusedError:
        print(f"  {RED}✗{RST}  Connection refused — is the broker running?\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
