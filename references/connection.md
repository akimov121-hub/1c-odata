# Connection and publication / Подключение и публикация

## English

### Establish the source

The standard 1C:Enterprise REST interface uses OData. An administrator publishes the infobase through a supported web server, commonly Apache or IIS, enables the interface, and selects the objects exposed by that publication. Do not assume that every configuration object is published.

Use this synthetic base URL throughout these references:

```text
https://erp.example.invalid/demo/odata/standard.odata/
```

Obtain the approved base URL, authentication method, entity selection and expected network route from the administrator. ERP and payroll/HR configurations can be separate infobases: give each its own endpoint, credentials and metadata discovery. Similar object names do not establish a shared schema.

### Verify access before querying

1. Connect through the approved network path. Verify HTTPS certificates. Use plain HTTP only inside an explicitly trusted segment approved for that connection; do not disable certificate verification to repair HTTPS.
2. Send `GET` to the service root, then `$metadata`. Confirm the intended publication and actual entity sets. A reachable web server is not sufficient.
3. Request a small selection from the exact target entity set. Record the status, response format and non-sensitive diagnostic details.
4. Confirm the account's server-side permissions with the administrator. Use a dedicated account with the least rights needed; administration and publication setup belong to an administrator.

A GET-only client prevents that client from writing. It does **not** prove that the account cannot write through another client. Server-enforced write denial requires permission evidence or an administrator's confirmation. Do not test it by creating or changing production objects.

### Interpret failures precisely

| Result | Interpretation and next check |
| --- | --- |
| `400` | Check syntax, literal types, escaping and supported query options against metadata. |
| `401` | Check the approved authentication method and credential validity. |
| `403` | Access is denied; resolve the specific required permission with the owner. |
| `404` | Check the publication path, exact resource name and entity selection; permission masking may also need administrator diagnosis. Never treat it as an empty collection. |
| `429` | Respect server guidance, including `Retry-After` when present; use bounded backoff. |
| `5xx` or timeout | Diagnose availability and request cost; a failed read is not evidence that no records exist. |

A `200` response from a control endpoint proves only that control request succeeded. After repair, first retry the exact failed resource, then the original filters, interval and paging. Do not declare recovery from an unrelated successful request.

Keep bounded, redacted evidence: time, resource, query shape, status, duration and error category. Never print passwords, authorization headers or connection strings. Do not guess ports, brute-force credentials or send source data to an external model by default. Keep business data within the destinations authorized for that task.

### References

- [Official 1C publication guide](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)
- [1C:Enterprise REST interface](https://1c-dn.com/1c_enterprise/rest_interface/)
- [OData v3 URL conventions](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)

## Русский

### Установить источник

Стандартный REST-интерфейс «1С:Предприятия» использует OData. Администратор публикует информационную базу через поддерживаемый веб-сервер, обычно Apache или IIS, включает интерфейс и выбирает доступные через публикацию объекты. Не следует считать, что опубликованы все объекты конфигурации.

Во всех справочных материалах используется условный базовый URL:

```text
https://erp.example.invalid/demo/odata/standard.odata/
```

Получите у администратора согласованные базовый URL, способ аутентификации, состав публикации и сетевой маршрут. ERP и зарплатная/кадровая конфигурация могут находиться в разных информационных базах: для каждой нужны свой адрес, учётные данные и изучение метаданных. Похожие имена объектов не доказывают совпадение схемы.

### Проверить доступ до выборки

1. Подключитесь по согласованному сетевому маршруту. Проверяйте сертификаты HTTPS. Обычный HTTP допустим только внутри явно доверенного сегмента, согласованного для этого подключения; не отключайте проверку сертификата ради исправления HTTPS.
2. Выполните `GET` к корню сервиса, затем к `$metadata`. Подтвердите нужную публикацию и фактические наборы сущностей. Доступность веб-сервера сама по себе недостаточна.
3. Запросите небольшую выборку из точного целевого набора сущностей. Зафиксируйте статус, формат ответа и диагностические сведения без секретов.
4. Подтвердите с администратором права учётной записи на стороне сервера. Используйте отдельную запись с минимальными необходимыми правами; администрирование и настройка публикации относятся к администратору.

Клиент, который выполняет только GET, исключает запись этим клиентом. Он **не доказывает**, что учётная запись не может писать через другой клиент. Запрет записи на сервере подтверждается сведениями о правах или ответом администратора. Не проверяйте его созданием или изменением рабочих объектов.

### Точно различать ошибки

| Результат | Значение и следующая проверка |
| --- | --- |
| `400` | Сверьте синтаксис, типы литералов, экранирование и поддерживаемые параметры с метаданными. |
| `401` | Проверьте согласованный способ аутентификации и действительность учётных данных. |
| `403` | Доступ запрещён; согласуйте с владельцем конкретное необходимое право. |
| `404` | Проверьте путь публикации, точное имя ресурса и состав публикации; возможное сокрытие ресурса из-за прав также требует диагностики администратора. Это не пустая коллекция. |
| `429` | Следуйте указаниям сервера, включая `Retry-After`, если он есть; повторы с задержкой должны иметь предел. |
| `5xx` или таймаут | Проверьте доступность и стоимость запроса; неудачное чтение не доказывает отсутствие записей. |

Ответ `200` от контрольного адреса подтверждает только этот контрольный запрос. После исправления сначала повторите обращение к точному проблемному ресурсу, затем исходные фильтры, интервал и постраничное чтение. Успех другого запроса не подтверждает восстановление.

Сохраняйте ограниченные диагностические сведения без секретов: время, ресурс, структуру запроса, статус, длительность и категорию ошибки. Не выводите пароли, заголовки авторизации и строки подключения. Не подбирайте порты и учётные данные; не передавайте данные источника во внешнюю модель по умолчанию. Рабочие данные должны оставаться в местах, разрешённых для конкретной задачи.

### Источники

- [Официальное руководство 1С по публикации](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)
- [REST-интерфейс «1С:Предприятия»](https://1c-dn.com/1c_enterprise/rest_interface/)
- [Правила URL OData v3](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
