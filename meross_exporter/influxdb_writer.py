from __future__ import annotations

import logging

from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

from meross_exporter.config import InfluxDBConfig
from meross_exporter.meross_client import DeviceMetrics

logger = logging.getLogger(__name__)

MEASUREMENT = "home"


class InfluxDBWriter:
    def __init__(self, config: InfluxDBConfig) -> None:
        self._config = config
        self._client: InfluxDBClient | None = None
        self._write_api = None

    def connect(self) -> None:
        self._client = InfluxDBClient(
            url=self._config.url,
            token=self._config.token,
            org=self._config.org,
        )
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
        logger.info("Connected to InfluxDB at %s", self._config.url)

    def write_device_metrics(
        self,
        metrics: DeviceMetrics,
        home_name: str,
        room_name: str,
    ) -> None:
        base_tags = {
            "Home": home_name,
            "Room": room_name,
            "Accessory": metrics.device_name,
            "AccessoryId": metrics.device_uuid,
            "AccessoryType": "Outlet",
        }

        points: list[Point] = []

        # Reachable point — uses base tags only (no ServiceType), matching
        # HomekitDataExporter's HomeService.swift line 52
        reachable_point = Point(MEASUREMENT)
        for k, v in base_tags.items():
            reachable_point = reachable_point.tag(k, v)
        reachable_point = reachable_point.field(
            "Reachable", 1.0 if metrics.reachable else 0.0
        )
        points.append(reachable_point)

        if metrics.reachable:
            # Power/voltage/current points use extended tags (with ServiceType),
            # matching HomekitDataExporter's HomeService.swift line 56
            extended_tags = {**base_tags, "ServiceType": "Outlet"}

            for field_key, value in [
                ("Current Power", metrics.power),
                ("Voltage", metrics.voltage),
                ("Current", metrics.current),
            ]:
                point = Point(MEASUREMENT)
                for k, v in extended_tags.items():
                    point = point.tag(k, v)
                point = point.field(field_key, float(value))
                points.append(point)

        self._write_api.write(bucket=self._config.bucket, record=points)
        logger.debug(
            "Wrote %d point(s) for %s", len(points), metrics.device_name
        )

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
        logger.info("InfluxDB writer closed")
