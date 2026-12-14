# Case FI-2933 — Warehouse Temperature Log Service (Farma Inc.)

## Вибір композиції та патерну Decorator
У сервісі журналу температур складу глибока ієрархія наслідування та вшиті повтори запитів і кешування заважали змінам під час міграції на нову ERP-систему.
Композиція дозволяє збирати потрібну поведінку з окремих об'єктів поверх спільного інтерфейсу `TemperatureLogService` (`ABC`), підключаючи або замінюючи обгортки без роздування ієрархії класів.
`BaseTemperatureLogService` виконує лише базову роботу з записами й не знає про існування обгорток. Кожен клас (`BaseTemperatureLogService`, `RetryTemperatureLogDecorator`, `CachingTemperatureLogDecorator`, `LoggingTemperatureLogDecorator`) наслідується лише одним рівнем безпосередньо від `TemperatureLogService`.

## Застосування принципів SOLID
- **SRP (Single Responsibility):** `BaseTemperatureLogService` відповідає лише за зберігання та отримання записів, `RetryTemperatureLogDecorator` — за повтори викликів при помилках, `CachingTemperatureLogDecorator` — за кешування та інвалідацію кешу, `LoggingTemperatureLogDecorator` — за логування.
- **OCP (Open/Closed):** Нову поведінку можна додати новим декоратором, не змінюючи існуючі класи та обгортки.
- **LSP (Liskov Substitution):** Усі обгортки та базовий сервіс реалізують `TemperatureLogService` і коректно замінюють одне одного за контрактом.
- **ISP (Interface Segregation):** Інтерфейс `TemperatureLogService` містить лише необхідні методи журналу температур.
- **DIP (Dependency Inversion):** Обгортки залежать від абстракції `TemperatureLogService`, а не від конкретних реалізацій.