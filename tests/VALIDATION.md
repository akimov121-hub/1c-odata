# Validation / Проверка

Validated on 2026-12-11 using Python 3.9 and synthetic inputs only.

- 21 standard-library unit tests passed, including URL encoding, GET/header authentication, redirect refusal (301/302/303/307/308), bounded responses, decimal precision, metadata validation, malformed envelopes, entity identity and POSIX file output permissions.
- Skill frontmatter validation passed.
- Independent agent exercise with an explicitly read skill: 5/5 scenarios met the stated criteria (month/date uncertainty, incomplete pages, missing authorship evidence, 404 recovery and host access boundaries).
- Baseline without the skill already handled the 4 shared scenarios correctly. These exercises demonstrate compatibility with the intended workflow, not a measured improvement over baseline.
- Automatic skill selection, real 1C publications and native integrations with each named host were not tested. Timing/token comparison was unavailable. No live business records or credentials were used.

Проверено 11.12.2026 на Python 3.9, только на выдуманных данных.

- 21 модульный тест пройден: URL, GET и авторизация в заголовке, запрет переадресаций, ограничения ответа, десятичная точность, метаданные, структура JSON, личность сущности и права файла результата на POSIX.
- Проверка формата SKILL.md пройдена.
- Независимый прогон агента с явно прочитанным скиллом: 5 из 5 сценариев соответствуют критериям.
- Без скилла агент также правильно выполнил 4 общих сценария. Улучшение относительно исходного результата не доказано.
- Автовыбор скилла, живые публикации 1С и интеграция каждого агента не проверялись. Сравнение времени и токенов недоступно. Рабочие данные и учётные записи не использовались.
