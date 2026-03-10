from __future__ import annotations

import asyncio
import logging
import signal
import sys

from dotenv import load_dotenv

load_dotenv()

from meross_exporter.config import load_config  # noqa: E402
from meross_exporter.influxdb_writer import InfluxDBWriter  # noqa: E402
from meross_exporter.meross_client import MerossClient  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("meross_exporter")


async def poll_loop(
    meross: MerossClient,
    writer: InfluxDBWriter,
    home_name: str,
    room_name: str,
    interval: int,
    shutdown_event: asyncio.Event,
) -> None:
    while not shutdown_event.is_set():
        try:
            logger.info("Collecting metrics...")
            device_metrics = await meross.collect_metrics()

            for dm in device_metrics:
                writer.write_device_metrics(dm, home_name, room_name)

            logger.info("Wrote metrics for %d device(s)", len(device_metrics))
        except Exception:
            logger.error("Error during poll cycle", exc_info=True)

        try:
            await asyncio.wait_for(shutdown_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            pass


async def async_main() -> None:
    config = load_config()

    shutdown_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown_event.set)

    meross = MerossClient(config.meross)
    writer = InfluxDBWriter(config.influxdb)

    try:
        writer.connect()
        await meross.connect()

        logger.info("Starting poll loop (interval=%ds)", config.poll_interval_seconds)
        await poll_loop(
            meross=meross,
            writer=writer,
            home_name=config.home_name,
            room_name=config.room_name,
            interval=config.poll_interval_seconds,
            shutdown_event=shutdown_event,
        )
    except Exception:
        logger.error("Fatal error", exc_info=True)
    finally:
        logger.info("Shutting down...")
        await meross.close()
        writer.close()


def run() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    run()
