# mosquitto

Eclipse Mosquitto MQTT broker running in Docker Compose, with persistent storage, WebSocket support, and password-based authentication.

## Requirements

- [Docker](https://docs.docker.com/get-docker/) with Compose plugin

## Quickstart

### 1. Clone the repository

```bash
git clone https://github.com/lumduan/mosquitto.git
cd mosquitto
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` if you need to change ports or the image version. Defaults work out of the box.

### 3. Set up a password file

Mosquitto requires a password file before it will accept connections. Create one with:

```bash
docker compose run --rm mosquitto \
  mosquitto_passwd -c /mosquitto/config/passwd <your-username>
```

You will be prompted to enter and confirm a password. To add more users later (without `-c`, which overwrites the file):

```bash
docker compose run --rm mosquitto \
  mosquitto_passwd /mosquitto/config/passwd <another-username>
```

### 4. Start the broker

```bash
docker compose up -d
```

### 5. Verify it is running

```bash
docker compose ps
docker compose logs mosquitto
```

## Connecting

| Protocol  | Default port |
|-----------|--------------|
| MQTT      | 1883         |
| WebSocket | 9001         |

### mosquitto_sub / mosquitto_pub (CLI)

```bash
# Subscribe
mosquitto_sub -h localhost -p 1883 -t "test/#" -u <username> -P <password>

# Publish
mosquitto_pub -h localhost -p 1883 -t "test/hello" -m "world" -u <username> -P <password>
```

### Python (paho-mqtt)

```python
import paho.mqtt.client as mqtt

client = mqtt.Client()
client.username_pw_set("username", "password")
client.connect("localhost", 1883)

client.publish("test/hello", "world")
client.disconnect()
```

## Configuration

| File                              | Purpose                                        |
|-----------------------------------|------------------------------------------------|
| `mosquitto/config/mosquitto.conf` | Broker settings (ports, persistence, auth)     |
| `mosquitto/config/passwd`         | Password file (created by you, not committed)  |
| `.env`                            | Docker Compose overrides (ports, image version)|

To allow anonymous connections (no password required), edit `mosquitto/config/mosquitto.conf`:

```conf
allow_anonymous true
# password_file /mosquitto/config/passwd
```

Then restart: `docker compose restart mosquitto`

## Directory structure

```text
mosquitto/
├── mosquitto/
│   ├── config/
│   │   ├── mosquitto.conf   # broker configuration
│   │   └── passwd           # password file (not committed)
│   ├── data/                # persistent message store
│   └── log/                 # broker logs
├── docker-compose.yml
├── .env                     # your local config (not committed)
└── .env.example             # template
```

## Troubleshooting

**Broker exits immediately on startup**
The password file does not exist. Run step 3 above to create it, or set `allow_anonymous true` in `mosquitto.conf`.

**Connection refused**
Check that the container is running (`docker compose ps`) and that the port in your client matches `MQTT_PORT` in `.env`.

**Permission denied on data or log directories**
Mosquitto runs as UID 1883 inside the container. Fix ownership on the host:

```bash
sudo chown -R 1883:1883 mosquitto/data mosquitto/log
```

## License

MIT
