import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MerossConfig:
    email: str
    password: str
    api_base_url: str


@dataclass(frozen=True)
class InfluxDBConfig:
    url: str
    token: str
    org: str
    bucket: str


@dataclass(frozen=True)
class AppConfig:
    meross: MerossConfig
    influxdb: InfluxDBConfig
    home_name: str
    room_name: str
    poll_interval_seconds: int


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise ValueError(f"Required environment variable {name} is not set")
    return value


def load_config() -> AppConfig:
    return AppConfig(
        meross=MerossConfig(
            email=_require_env("MEROSS_EMAIL"),
            password=_require_env("MEROSS_PASSWORD"),
            api_base_url=os.environ.get(
                "MEROSS_API_BASE_URL", "https://iotx-us.meross.com"
            ),
        ),
        influxdb=InfluxDBConfig(
            url=_require_env("INFLUXDB_URL"),
            token=_require_env("INFLUXDB_TOKEN"),
            org=_require_env("INFLUXDB_ORG"),
            bucket=_require_env("INFLUXDB_BUCKET"),
        ),
        home_name=_require_env("HOME_NAME"),
        room_name=_require_env("ROOM_NAME"),
        poll_interval_seconds=int(
            os.environ.get("POLL_INTERVAL_SECONDS", "300")
        ),
    )
