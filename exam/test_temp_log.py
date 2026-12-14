from temp_log import (
    BaseTemperatureLogService,
    CachingTemperatureLogDecorator,
    LoggingTemperatureLogDecorator,
    RetryTemperatureLogDecorator,
    TemperatureLogService,
    TemperatureRecord,
)


def test_base_service_works_independently():
    base = BaseTemperatureLogService()
    rec = TemperatureRecord("SENS-1", 4.2, "2026-12-14T16:00:00")
    base.record_temperature(rec)
    assert base.get_readings("SENS-1") == [rec]


def test_retry_decorator_recovers_after_error():
    attempts = {"count": 0}

    class UnstableService(TemperatureLogService):
        def record_temperature(self, record: TemperatureRecord) -> None:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise ConnectionError("Temporary ERP failure")

        def get_readings(self, sensor_id: str) -> list[TemperatureRecord]:
            return []

    service = RetryTemperatureLogDecorator(UnstableService(), retries=2)
    service.record_temperature(TemperatureRecord("SENS-2", 3.5, "2026-12-14T16:05:00"))
    assert attempts["count"] == 2


def test_cache_invalidates_on_new_record():
    base = BaseTemperatureLogService()
    service = CachingTemperatureLogDecorator(base)
    r1 = TemperatureRecord("SENS-3", 5.0, "2026-12-14T16:10:00")
    r2 = TemperatureRecord("SENS-3", 6.5, "2026-12-14T16:15:00")

    service.record_temperature(r1)
    assert service.get_readings("SENS-3") == [r1]

    service.record_temperature(r2)
    assert service.get_readings("SENS-3") == [r1, r2]


def test_decorator_combination_and_order():
    logs: list[str] = []
    base = BaseTemperatureLogService()
    logged = LoggingTemperatureLogDecorator(base, logs=logs)
    service = CachingTemperatureLogDecorator(logged)

    rec = TemperatureRecord("SENS-4", 2.8, "2026-12-14T16:20:00")
    service.record_temperature(rec)
    assert service.get_readings("SENS-4") == [rec]
    assert service.get_readings("SENS-4") == [rec]
    assert logs == ["record:SENS-4:2.8", "get:SENS-4"]


def test_single_level_inheritance_from_abc():
    classes = (
        BaseTemperatureLogService,
        RetryTemperatureLogDecorator,
        CachingTemperatureLogDecorator,
        LoggingTemperatureLogDecorator,
    )
    for cls in classes:
        assert cls.__bases__ == (TemperatureLogService,)