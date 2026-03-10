"""Integration test for Meross energy data collection.

Connects to the real Meross cloud API using credentials from .env,
discovers devices, and verifies that energy metrics can be read.

Run with:  uv run python -m pytest tests/test_meross_integration.py -v -s
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import pytest_asyncio

# Load .env before importing app modules so config picks up the vars
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from meross_exporter.config import load_config  # noqa: E402
from meross_exporter.meross_client import MerossClient  # noqa: E402


@pytest.fixture()
def config():
    return load_config()


@pytest_asyncio.fixture()
async def meross_client(config):
    client = MerossClient(config.meross)
    await client.connect()
    yield client
    await client.close()


@pytest.mark.asyncio
async def test_collect_metrics_returns_data(meross_client):
    """Verify we can connect, discover devices, and read energy metrics."""
    metrics = await meross_client.collect_metrics()

    assert len(metrics) > 0, "Expected at least one device with electricity monitoring"

    for m in metrics:
        print(
            f"\n  Device: {m.device_name}"
            f"\n    UUID:      {m.device_uuid}"
            f"\n    Power:     {m.power} W"
            f"\n    Voltage:   {m.voltage} V"
            f"\n    Current:   {m.current} A"
            f"\n    Reachable: {m.reachable}"
        )

        assert m.device_name, "device_name should not be empty"
        assert m.device_uuid, "device_uuid should not be empty"
        assert m.reachable, f"Device {m.device_name} is not reachable"

        # Sanity-check value ranges for North American mains
        assert 0 <= m.power <= 5000, f"Power {m.power}W out of range"
        assert 100 <= m.voltage <= 140, f"Voltage {m.voltage}V out of range"
        assert 0 <= m.current <= 50, f"Current {m.current}A out of range"
