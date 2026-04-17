#!/usr/bin/env python3
"""
Run a subscriber and publisher in the same process to demo the full MQTT flow.

Usage:
    python examples/demo.py
    python examples/demo.py --host localhost --port 1883 --username admin --password secret
"""

import argparse
import os
import sys
import time
import threading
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
MAGENTA = "\033[35m"
B_YELLOW = "\033[93m"

DEMO_MESSAGES = [
    ("demo/status",      "online"),
    ("demo/sensor/temp", "22.4"),
    ("demo/sensor/hum",  "58.1"),
    ("demo/alert",       "all systems normal"),
    ("demo/status",      "offline"),
]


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


def _hr(width: int = 56) -> str:
    return f"  {DIM}{'─' * width}{RST}"


def _box(title: str, subtitle: str = "", width: int = 56) -> str:
    pad = width - len(title) - 2
    lines = [
        f"  ┌{'─' * width}┐",
        f"  │  {BOLD}{title}{RST}{' ' * pad}│",
    ]
    if subtitle:
        sub_pad = width - len(subtitle) - 2
        lines.append(f"  │  {DIM}{subtitle}{RST}{' ' * sub_pad}│")
    lines.append(f"  └{'─' * width}┘")
    return "\n".join(lines)


def _row(label: str, value: str) -> str:
    return f"  {DIM}{label:<12}{RST} {value}"


def _tag(text: str, color: str) -> str:
    return f"{color}{BOLD} {text} {RST}"


# ── demo ──────────────────────────────────────────────────────────────────────
def main() -> None:
    _load_dotenv(Path(__file__).parent.parent / ".env")

    p = argparse.ArgumentParser(description="MQTT publish/subscribe demo")
    p.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    p.add_argument("--username", default=os.environ.get("MQTT_USERNAME", ""))
    p.add_argument("--password", default=os.environ.get("MQTT_PASSWORD", ""))
    args = p.parse_args()

    print()
    print(_box("MQTT Demo", f"broker: {args.host}:{args.port}"))
    print()
    print(_row("Broker", f"{BOLD}{args.host}{RST}:{CYAN}{args.port}{RST}"))
    if args.username:
        print(_row("User", args.username))
    print(_row("Topic", f"{CYAN}demo/#  {RST}{DIM}(subscriber){RST}"))
    print()

    received: list[tuple[str, str, str]] = []
    sub_ready = threading.Event()
    sub_done = threading.Event()

    # ── subscriber client ─────────────────────────────────────────────────────
    def on_sub_connect(client, userdata, connect_flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"  {RED}✗{RST}  Subscriber connect failed — {reason_code!s}\n")
            sys.exit(1)
        client.subscribe("demo/#")
        sub_ready.set()

    def on_message(client, userdata, msg):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        received.append((ts, msg.topic, msg.payload.decode(errors="replace")))

    sub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="demo-sub")
    if args.username:
        sub.username_pw_set(args.username, args.password)
    sub.on_connect = on_sub_connect
    sub.on_message = on_message

    # ── publisher client ──────────────────────────────────────────────────────
    pub_ready = threading.Event()

    def on_pub_connect(client, userdata, connect_flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"  {RED}✗{RST}  Publisher connect failed — {reason_code!s}\n")
            sys.exit(1)
        pub_ready.set()

    pub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="demo-pub")
    if args.username:
        pub.username_pw_set(args.username, args.password)
    pub.on_connect = on_pub_connect

    # ── connect both ──────────────────────────────────────────────────────────
    try:
        print(f"  {DIM}Connecting…{RST}", end="", flush=True)
        sub.connect(args.host, args.port, keepalive=30)
        pub.connect(args.host, args.port, keepalive=30)
    except ConnectionRefusedError:
        print(f"\r  {RED}✗{RST}  Connection refused — is the broker running?\n")
        sys.exit(1)

    sub.loop_start()
    pub.loop_start()

    if not sub_ready.wait(timeout=5) or not pub_ready.wait(timeout=5):
        print(f"\r  {RED}✗{RST}  Timed out waiting for connections.\n")
        sys.exit(1)

    print(f"\r  {B_GREEN}✓{RST}  Connected.\n")

    # ── publish messages ───────────────────────────────────────────────────────
    print(_hr())
    print(
        f"  {DIM}{'time':<14}{'direction':<14}{'topic':<28}payload{RST}"
    )
    print(_hr())

    for topic, message in DEMO_MESSAGES:
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        label = _tag("PUB", f"\033[41m")   # red bg
        print(f"  {GREY}{ts:<14}{RST}{label:<24}{CYAN}{topic:<28}{RST}{YELLOW}{message}{RST}")
        pub.publish(topic, message, qos=1)
        time.sleep(0.35)

    # wait a moment for all messages to arrive
    time.sleep(0.5)

    sub.loop_stop()
    pub.loop_stop()
    sub.disconnect()
    pub.disconnect()

    # ── received summary ──────────────────────────────────────────────────────
    print(_hr())
    print()
    print(f"  {BOLD}Received{RST}  {DIM}({len(received)} of {len(DEMO_MESSAGES)} messages){RST}\n")
    print(_hr())
    print(
        f"  {DIM}{'time':<14}{'direction':<14}{'topic':<28}payload{RST}"
    )
    print(_hr())

    for ts, topic, payload in received:
        label = _tag("SUB", f"\033[42m")   # green bg
        print(f"  {GREY}{ts:<14}{RST}{label:<24}{B_CYAN}{topic:<28}{RST}{payload}")

    print(_hr())
    print()

    if len(received) == len(DEMO_MESSAGES):
        print(f"  {B_GREEN}✓{RST}  All {len(DEMO_MESSAGES)} messages delivered successfully.\n")
    else:
        missed = len(DEMO_MESSAGES) - len(received)
        print(f"  {YELLOW}!{RST}  {missed} message(s) not received.\n")


if __name__ == "__main__":
    main()
