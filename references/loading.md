# Complete reads and safe loads / Полное чтение и безопасная загрузка

## English

### Read a verifiable set

Use a total, unique ordering derived from actual metadata keys. A date alone is usually not unique. For composite keys, preserve every component. Follow the continuation mechanism actually returned by the server; validate the expected response envelope and reject unknown or malformed structures rather than interpreting them as an empty result.

`$skip` pages can overlap or change while source records change. The same total count and the same number of unique keys do not prove that all pages describe one coherent source snapshot. Do not claim snapshot isolation unless the interface actually supplies it.

For a synthetic monthly query, partition by half-open intervals such as `[2031-11-01, 2031-11-15)` and `[2031-11-15, 2031-12-01)`. Preserve the same filters and timezone convention. Compare partitions, boundary records, document membership and available version evidence. Recheck counts or versions after reading, but treat these as supporting checks: repeated equal counts alone cannot prove consistency.

Use independent document-level evidence when correctness depends on movements or table parts. A stable document header does not automatically prove that all associated movements were read.

### Retry without concealing failures

Retry only a classified transient GET failure, with bounded attempts, bounded delay and a final visible error. Honor server backoff guidance. Restart the entire affected logical read after instability; do not append later pages to an earlier partial result and mark it complete.

Never turn `404`, timeout, unknown envelopes or incomplete pagination into an empty successful source. Do not disable completeness checks or add a “force complete” mode to recover an alert. Retain the previous confirmed snapshot while the new read is unresolved.

Missing movements can reflect genuine reposting, cancellation, publication instability or a broken read. Before accepting disappearance, confirm the missing records' document state and, for reposting, the replacement movements for each affected document. A single lower count does not establish legitimate mass removal. If evidence cannot distinguish the cases, retain the last good snapshot and report an incomplete read.

### Promote only a validated load

1. Read into staging with a batch identifier, source interval and diagnostics. Keep source reading and destination writing permissions separate.
2. Validate schema, key uniqueness, required fields, measures, referential coverage and completeness evidence. Reconcile both positive additions and significant disappearances.
3. Promote the complete batch atomically in a destination transaction. Preserve the previous good snapshot; never truncate the live dataset before fetching and validating its replacement.
4. Commit, then advance the checkpoint. Record success and completeness separately from freshness; a recent attempt can have failed and a successful derived calculation can still use an older source.

An operational status should expose a snapshot identifier, source interval, successful completion time, completeness, freshness and last error/attempt. Define the freshness threshold for the consumer rather than inferring freshness from a file timestamp.

For reference data, upsert by stable key. Apply soft deletion or absence-based removal only when the source semantics and a complete authoritative comparison prove it. Documents can be edited with backdated business dates: reconcile a rolling overlap window and periodically reconcile older data as needed. Treat `DataVersion`, when available, as opaque change evidence, not a timestamp. Use CDC/change feeds only if the platform and publication actually provide them with known deletion and retention semantics.

### Fit the existing operating contract

A request to query data does not authorize an ad hoc broad loader execution. Use the existing approved job or an explicitly scoped recovery route, with validation, backup and rollback appropriate to its destination. There is no universal special filename: inspect the actual deployment and permissions.

Keep business data in its authorized destination. Give consumers narrowly scoped read-only views or functions instead of global raw-table access. Test loads in an isolated destination; do not insert sandbox test rows into production. Rehearse changes and rollback before an authorized production promotion.

### References

- [1C:Enterprise REST interface](https://1c-dn.com/1c_enterprise/rest_interface/)
- [OData v3 URL conventions](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
- [Official 1C publication guide](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)

## Русский

### Прочитать проверяемый набор

Задайте полный уникальный порядок по фактическим ключам из метаданных. Одна дата обычно не уникальна. Для составного ключа сохраняйте каждый компонент. Используйте механизм продолжения, который действительно возвращает сервер; проверяйте ожидаемую структуру ответа и отклоняйте неизвестную или повреждённую структуру, а не считайте её пустым результатом.

Страницы с `$skip` могут пересекаться и меняться при изменении источника. Одинаковое общее число записей и такое же число уникальных ключей не доказывают, что все страницы относятся к одному согласованному снимку. Не заявляйте изоляцию снимка, если интерфейс её не предоставляет.

Условную месячную выборку можно разбить на полуоткрытые интервалы `[2031-11-01, 2031-11-15)` и `[2031-11-15, 2031-12-01)`. Сохраните одинаковые фильтры и правила часового пояса. Сравните части, пограничные записи, принадлежность документам и доступные признаки версий. Перепроверьте счётчики или версии после чтения, но считайте их вспомогательной проверкой: повторное совпадение счётчиков само по себе не доказывает согласованность.

Когда результат зависит от движений или табличных частей, нужна независимая проверка по документам. Неизменившаяся шапка документа сама по себе не доказывает, что прочитаны все связанные движения.

### Повторять без сокрытия ошибки

Повторяйте только GET с установленной временной причиной ошибки, с пределом числа попыток, задержки и явным итоговым отказом. Соблюдайте указания сервера о задержке. После нестабильности начинайте затронутую логическую выборку целиком; нельзя дописать поздние страницы к старому неполному результату и назвать его полным.

Не превращайте `404`, таймаут, неизвестную структуру ответа или незавершённую пагинацию в успешный пустой источник. Не отключайте проверки полноты и не добавляйте режим «считать полным принудительно» ради снятия тревоги. Пока новое чтение не подтверждено, сохраняйте предыдущий проверенный снимок.

Исчезновение движений может означать реальное перепроведение, отмену, нестабильность публикации или ошибку чтения. До принятия исчезновения подтвердите состояние документов пропавших записей, а при перепроведении — заменяющие движения каждого затронутого документа. Один уменьшившийся счётчик не доказывает правомерность массового удаления. Если причины нельзя различить, сохраните последний хороший снимок и сообщите о неполном чтении.

### Публиковать только проверенную загрузку

1. Читайте в промежуточный набор с идентификатором пакета, интервалом источника и диагностикой. Разделяйте права чтения источника и записи в получателя.
2. Проверьте схему, уникальность ключей, обязательные поля, меры, покрытие связей и доказательства полноты. Сверьте как добавления, так и существенные исчезновения.
3. Заменяйте рабочий набор полным пакетом атомарно, в транзакции получателя. Сохраняйте предыдущий хороший снимок; не очищайте рабочие данные до получения и проверки замены.
4. Подтвердите транзакцию, затем передвиньте контрольную отметку. Учитывайте успех и полноту отдельно от свежести: недавняя попытка могла завершиться ошибкой, а успешный производный расчёт — использовать старый источник.

Рабочий статус должен показывать идентификатор снимка, интервал источника, время успешного завершения, полноту, свежесть и последнюю ошибку/попытку. Порог свежести задаётся для потребителя; время файла его не заменяет.

Для справочников выполняйте upsert по устойчивому ключу. Мягкое удаление или удаление по отсутствию допустимо, только если это подтверждают смысл источника и полное авторитетное сравнение. Документы могут исправляться задним числом: повторно сверяйте скользящее окно с перекрытием и при необходимости старые периоды. `DataVersion`, если доступен, — непрозрачный признак изменения, а не время. Используйте CDC или потоки изменений только при их фактической поддержке платформой и публикацией, с известными правилами удаления и хранения.

### Соблюдать действующий порядок работы

Запрос на чтение данных не разрешает произвольный запуск общего загрузчика. Используйте действующее согласованное задание или отдельно ограниченный путь восстановления с проверкой, резервом и откатом для нужного получателя. Универсального особого имени файла нет: изучите реальную установку и права.

Храните рабочие данные в разрешённом месте. Давайте потребителям узкие представления или функции только для чтения вместо общего доступа к сырым таблицам. Проверяйте загрузки в изолированном получателе; не вставляйте тестовые строки стенда в рабочие данные. До разрешённой рабочей публикации проверьте изменения и откат.

### Источники

- [REST-интерфейс «1С:Предприятия»](https://1c-dn.com/1c_enterprise/rest_interface/)
- [Правила URL OData v3](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
- [Официальное руководство 1С по публикации](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)
