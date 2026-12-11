# Query construction / Построение запросов

## English

### Discover the actual schema

Read `$metadata` before building queries. Preserve exact `EntitySet`, property names, types and key definitions. Do not invent an author field, a registration journal or a table part because a similarly named object exists elsewhere. The examples below use **illustrative** entity and property names; replace them with names confirmed in the target publication.

```text
GET https://erp.example.invalid/demo/odata/standard.odata/$metadata
GET https://erp.example.invalid/demo/odata/standard.odata/Catalog_Items(guid'00000000-0000-0000-0000-000000000001')?$select=Ref_Key,Code
GET https://erp.example.invalid/demo/odata/standard.odata/Document_Order?$filter=Date%20ge%20datetime'2031-11-01T00:00:00'%20and%20Date%20lt%20datetime'2031-12-01T00:00:00'&$select=Ref_Key,Date&$orderby=Date,Ref_Key&$top=20
```

The single GUID key form is valid only when the metadata defines that key shape. Composite keys require all actual key components with their exact names and typed literals.

### Dates and literals

- Inspect the protocol and metadata types. OData v3 `Edm.DateTime` uses a `datetime'…'` literal; `Edm.DateTimeOffset` uses `datetimeoffset'…'`. Do not substitute OData v4 syntax without confirming the interface version.
- Distinguish a document's business date, actual creation time, register `Period` and execution date. A property named `Date` does not prove when a user created the object.
- Use half-open intervals: `>= 2031-11-01` and `< 2031-12-01`. Avoid end-of-day `23:59:59`, which can miss fractional seconds.
- Confirm the business timezone, server conventions and offset handling. A timestamp without an offset is not automatically UTC.
- Escape a string apostrophe by doubling it: the value `O'Brien` becomes the OData string literal `'O''Brien'`. Percent-encode the resulting query as UTF-8, preserving Unicode values.
- Encode spaces as `%20`, not `+`; some 1C implementations reject plus-encoded spaces. Use a query builder that avoids both raw concatenation and double encoding.
- Parse quantities with decimal arithmetic (`Decimal` or an equivalent), not binary floating point. Use the literal format required by the property's EDM type and the negotiated OData version.

### Select and interpret records

Request only necessary fields. Apply `Posted`, `DeletionMark` and business-status filters only when their exact names, types and meanings are confirmed. A posted document and a completed business operation need not be equivalent.

Read table parts through the structure exposed by the actual schema: `$select`, navigation properties and `$expand` are not interchangeable. Inspect the returned structure before depending on an array or related entity.

Match catalog objects by GUID or exact code, checking the group flag where available. Names are unsuitable as stable keys. Do not silently replace Cyrillic letters with visually similar Latin letters or merge same-named entries.

For registers, discover the real composite key, including recorder type when it is part of the key. Do not drop key components during deduplication. For balances and turnovers, use published functions and parameters supported by the metadata/interface; do not invent a SQL-like endpoint.

Keep measures independent: recipe ingredient quantity, gross quantity, root output/yield, package count and base quantity may have different units and meanings. A conversion needs explicit source units, a conversion factor and an applicability interval. Matching arithmetic does not establish an approved recipe or a successor relationship.

If author or creation history is absent from the publication, request the native 1C audit log and its coverage from an authorized administrator. A recipe link, document date or first saved version does not prove creation time or creator. Join historical facts by stable object/user identifiers and state coverage gaps.

### References

- [OData v3 URL conventions](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
- [1C:Enterprise REST interface](https://1c-dn.com/1c_enterprise/rest_interface/)
- [Official 1C publication guide](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)

## Русский

### Изучить фактическую схему

До построения запросов прочитайте `$metadata`. Сохраняйте точные имена `EntitySet`, свойств, их типы и определения ключей. Не придумывайте поле автора, журнал регистрации или табличную часть по аналогии с другим объектом. В примерах ниже имена сущностей и свойств **условные**: замените их именами, подтверждёнными в нужной публикации.

```text
GET https://erp.example.invalid/demo/odata/standard.odata/$metadata
GET https://erp.example.invalid/demo/odata/standard.odata/Catalog_Items(guid'00000000-0000-0000-0000-000000000001')?$select=Ref_Key,Code
GET https://erp.example.invalid/demo/odata/standard.odata/Document_Order?$filter=Date%20ge%20datetime'2031-11-01T00:00:00'%20and%20Date%20lt%20datetime'2031-12-01T00:00:00'&$select=Ref_Key,Date&$orderby=Date,Ref_Key&$top=20
```

Форма с единственным GUID допустима, только если метаданные определяют именно такой ключ. Для составного ключа нужны все фактические компоненты с точными именами и литералами соответствующих типов.

### Даты и литералы

- Проверьте версию протокола и типы в метаданных. Для OData v3 тип `Edm.DateTime` использует литерал `datetime'…'`, а `Edm.DateTimeOffset` — `datetimeoffset'…'`. Не подставляйте синтаксис OData v4 без проверки версии интерфейса.
- Различайте хозяйственную дату документа, фактическое время создания, `Period` регистра и дату исполнения. Свойство `Date` само по себе не показывает, когда пользователь создал объект.
- Используйте полуоткрытые интервалы: `>= 2031-11-01` и `< 2031-12-01`. Граница `23:59:59` может пропустить доли секунды в конце дня.
- Подтвердите рабочий часовой пояс, правила сервера и обработку смещения. Время без смещения нельзя автоматически считать UTC.
- Удваивайте апостроф внутри строки: значение `O'Brien` превращается в литерал OData `'O''Brien'`. Затем кодируйте запрос в UTF-8 с процентным кодированием, сохраняя значения Unicode.
- Кодируйте пробел как `%20`, а не `+`: некоторые реализации 1С отвергают такое кодирование плюсом. Используйте построитель запроса, который исключает склейку необработанных значений и двойное кодирование.
- Обрабатывайте количества десятичной арифметикой (`Decimal` или аналогом), а не двоичной плавающей точкой. Формат литерала должен соответствовать EDM-типу свойства и согласованной версии OData.

### Выбирать и понимать записи

Запрашивайте только нужные поля. Применяйте фильтры `Posted`, `DeletionMark` и хозяйственного статуса, только если подтверждены их точные имена, типы и смысл. Проведённый документ не обязательно означает завершённую хозяйственную операцию.

Читайте табличные части в структуре, которую действительно публикует схема: `$select`, навигационные свойства и `$expand` не взаимозаменяемы. Изучите ответ, прежде чем рассчитывать на массив или связанную сущность.

Сопоставляйте элементы справочника по GUID или точному коду, проверяя признак группы, если он доступен. Наименование не подходит как устойчивый ключ. Не заменяйте молча кириллические буквы похожими латинскими и не объединяйте одноимённые записи.

Для регистров установите настоящий составной ключ, включая тип регистратора, если он входит в ключ. При удалении дублей нельзя отбрасывать компоненты ключа. Для остатков и оборотов используйте опубликованные функции и параметры, поддерживаемые метаданными и интерфейсом; не придумывайте адрес, похожий на SQL-запрос.

Храните меры раздельно: количество ингредиента рецептуры, брутто, выход корневой продукции, количество упаковок и базовое количество могут иметь разные единицы и смысл. Для пересчёта нужны явные исходные единицы, коэффициент и период применимости. Арифметическое совпадение не подтверждает утверждение рецептуры или связь с преемником.

Если автор или история создания не опубликованы, запросите у уполномоченного администратора нативный журнал 1С и сведения о его покрытии. Связь с рецептурой, дата документа или первая сохранённая версия не доказывают время создания и автора. Соединяйте исторические факты по устойчивым идентификаторам объектов и пользователей, указывайте разрывы покрытия.

### Источники

- [Правила URL OData v3](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
- [REST-интерфейс «1С:Предприятия»](https://1c-dn.com/1c_enterprise/rest_interface/)
- [Официальное руководство 1С по публикации](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)
