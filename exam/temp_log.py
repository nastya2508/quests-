from abc import ABC, abstractmethod
from dataclasses import dataclass
import time


@dataclass(frozen=True)
class TemperatureRecord:
    sensor_id: str
    celsius: float
    timestamp: str


class TemperatureLogService(ABC):
    @abstractmethod
    def record_temperature(self, record: TemperatureRecord) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        raise NotImplementedError


class BaseTemperatureLogService(TemperatureLogService):
    def __init__(self) -> None:
        self._records: list[TemperatureRecord] = []

    def record_temperature(self, record: TemperatureRecord) -> None:
        self._records.append(record)

    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        return [r for r in self._records if r.sensor_id == sensor_id]


class TemperatureLogDecorator(TemperatureLogService):
    def __init__(self, inner: TemperatureLogService) -> None:
        self._inner = inner

    def record_temperature(self, record: TemperatureRecord) -> None:
        self._inner.record_temperature(record)

    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        return self._inner.get_readings(sensor_id)


class RetryTemperatureLogDecorator(TemperatureLogDecorator):
    def __init__(
        self, inner: TemperatureLogService, retries: int = 2, delay: float = 0.0
    ) -> None:
        super().__init__(inner)
        self.retries = retries
        self.delay = delay

    def record_temperature(self, record: TemperatureRecord) -> None:
        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                self._inner.record_temperature(record)
                return
            except Exception as exc:
                last_exc = exc
                if attempt < self.retries and self.delay > 0:
                    time.sleep(self.delay)
        if last_exc is not None:
            raise last_exc

    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                return self._inner.get_readings(sensor_id)
            except Exception as exc:
                last_exc = exc
                if attempt < self.retries and self.delay > 0:
                    time.sleep(self.delay)
        assert last_exc is not None
        raise last_exc


class CachingTemperatureLogDecorator(TemperatureLogDecorator):
    def __init__(self, inner: TemperatureLogService) -> None:
        super().__init__(inner)
        self._cache: dict[str, list[TemperatureRecord]] = {}

    def record_temperature(self, record: TemperatureRecord) -> None:
        self._inner.record_temperature(record)
        self._cache.pop(record.sensor_id, None)

    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        if sensor_id not in self._cache:
            self._cache[sensor_id] = list(self._inner.get_readings(sensor_id))
        return list(self._cache[sensor_id])


class LoggingTemperatureLogDecorator(TemperatureLogDecorator):
    def __init__(
        self, inner: TemperatureLogService, logs: list[str] | None = None
    ) -> None:
        super().__init__(inner)
        self.logs: list[str] = logs if logs is not None else []

    def record_temperature(self, record: TemperatureRecord) -> None:
        self.logs.append(f"record:{record.sensor_id}:{record.celsius}")
        self._inner.record_temperature(record)

    def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
        self.logs.append(f"get:{sensor_id}")
        return self._inner.get_readings(sensor_id)