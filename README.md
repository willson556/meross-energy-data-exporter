# Meross Energy Data Exporter

Polls electricity metrics (power, voltage, current) from Meross smart plugs via the Meross cloud API and writes them to InfluxDB in the same format used by [HomekitDataExporter](https://github.com/brewingcode/HomekitDataExporter), so energy data shows up seamlessly in existing Grafana dashboards.

Tested with the **MSS315** smart plug. Any Meross device that exposes `ElectricityMixin` should work.

## How it works

1. Authenticates with the Meross cloud API
2. Discovers all devices that support electricity monitoring
3. Reads instant power/voltage/current from each device
4. Writes four InfluxDB points per device per poll: `Reachable`, `Current Power`, `Voltage`, `Current`
5. Repeats on a configurable interval (default 5 minutes)

## Prerequisites

- Docker + Docker Compose (for production)
- Python 3.12+ and [uv](https://docs.astral.sh/uv/) (for local development)
- A running InfluxDB v2 instance
- A Meross account with at least one energy-monitoring plug

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```
MEROSS_EMAIL=your@email.com
MEROSS_PASSWORD=your-password
MEROSS_API_BASE_URL=https://iotx-us.meross.com   # change region if needed

INFLUXDB_URL=http://192.168.1.x:8086
INFLUXDB_TOKEN=your-token
INFLUXDB_ORG=your-org
INFLUXDB_BUCKET=homekit

HOME_NAME=My Home    # should match your HomekitDataExporter Home tag
ROOM_NAME=Office     # should match your HomekitDataExporter Room tag

POLL_INTERVAL_SECONDS=300
```

`HOME_NAME` and `ROOM_NAME` must match the tag values used in your existing HomekitDataExporter data so the devices appear in the same Grafana dashboards.

## Running with Docker

```bash
docker compose up --build -d
docker compose logs -f
```

The container restarts automatically unless explicitly stopped.

## Running locally

```bash
uv sync
uv run meross-exporter
```

## InfluxDB data format

All points use measurement `home`. Tags and fields match the HomekitDataExporter schema:

| Point | Tags | Field |
|---|---|---|
| Reachable | Home, Room, Accessory, AccessoryId, AccessoryType | `Reachable` = 1.0 / 0.0 |
| Power | + ServiceType | `Current Power` = watts |
| Voltage | + ServiceType | `Voltage` = volts |
| Current | + ServiceType | `Current` = amps |

`AccessoryType` and `ServiceType` are both set to `"Outlet"`.

## Integration test

Connects to the real Meross API and verifies device discovery and metric collection:

```bash
uv run python -m pytest tests/test_meross_integration.py -v -s
```

Requires a populated `.env` file. The test asserts that at least one device is reachable and that voltage is in the 100–140 V range (North American mains).
