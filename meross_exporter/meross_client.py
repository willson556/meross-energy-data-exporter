from __future__ import annotations

import logging
from dataclasses import dataclass

from meross_iot.controller.mixins.electricity import ElectricityMixin
from meross_iot.http_api import MerossHttpClient
from meross_iot.manager import MerossManager

from meross_exporter.config import MerossConfig

logger = logging.getLogger(__name__)


@dataclass
class DeviceMetrics:
    device_name: str
    device_uuid: str
    power: float
    voltage: float
    current: float
    reachable: bool


class MerossClient:
    def __init__(self, config: MerossConfig) -> None:
        self._config = config
        self._http_client: MerossHttpClient | None = None
        self._manager: MerossManager | None = None
        self._devices: list[ElectricityMixin] = []
        self._first_reading_logged: set[str] = set()

    async def connect(self) -> None:
        logger.info(
            "Connecting to Meross cloud API at %s ...", self._config.api_base_url
        )
        self._http_client = await MerossHttpClient.async_from_user_password(
            api_base_url=self._config.api_base_url,
            email=self._config.email,
            password=self._config.password,
        )
        self._manager = MerossManager(http_client=self._http_client)
        await self._manager.async_init()
        await self._manager.async_device_discovery()

        all_devices = self._manager.find_devices()
        logger.info("Discovered %d device(s) total:", len(all_devices))
        for dev in all_devices:
            has_electricity = isinstance(dev, ElectricityMixin)
            logger.info(
                "  - %s (type=%s, uuid=%s, electricity=%s)",
                dev.name,
                dev.type,
                dev.uuid,
                has_electricity,
            )

        electricity_devices = self._manager.find_devices(device_class=ElectricityMixin)
        self._devices = electricity_devices
        logger.info(
            "%d device(s) support electricity monitoring",
            len(electricity_devices),
        )

    async def collect_metrics(self) -> list[DeviceMetrics]:
        if self._manager is None:
            raise RuntimeError("MerossClient not connected")

        devices = self._devices

        results: list[DeviceMetrics] = []
        for dev in devices:
            try:
                await dev.async_update()
                instant = await dev.async_get_instant_metrics()

                if dev.uuid not in self._first_reading_logged:
                    logger.info(
                        "First reading from %s: power=%s, voltage=%s, current=%s "
                        "(raw ElectricityMixin values — verify units are correct)",
                        dev.name,
                        instant.power,
                        instant.voltage,
                        instant.current,
                    )
                    self._first_reading_logged.add(dev.uuid)

                results.append(
                    DeviceMetrics(
                        device_name=dev.name,
                        device_uuid=dev.uuid,
                        power=instant.power,
                        voltage=instant.voltage,
                        current=instant.current,
                        reachable=True,
                    )
                )
            except Exception:
                logger.warning(
                    "Failed to read metrics from %s", dev.name, exc_info=True
                )
                results.append(
                    DeviceMetrics(
                        device_name=dev.name,
                        device_uuid=dev.uuid,
                        power=0.0,
                        voltage=0.0,
                        current=0.0,
                        reachable=False,
                    )
                )

        return results

    async def close(self) -> None:
        if self._manager is not None:
            self._manager.close()
            self._manager = None
        if self._http_client is not None:
            await self._http_client.async_logout()
            self._http_client = None
        logger.info("Meross client closed")
