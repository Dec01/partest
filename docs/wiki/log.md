---
title: Журнал операций над документацией
status: current
verified: 2026-09-13
sources: []
audience: maintainer
ships_in_wheel: false
allow_version_literals: true
---

# Журнал

Хронология: что сделано с документацией и почему. Новые записи сверху.
Формат строки: дата · операция (ingest / update / lint / restructure) · что затронуто.

## 2026-11-28 · update · публикация 3.0.0 на PyPI

После отказа automatic publish с `invalid-publisher` человек вручную загрузил проверенные wheel и
sdist `partest 3.0.0`. Simple index показывает latest 3.0.0; чистая установка без кеша прошла,
импорт вернул `3.0.0`, `python -m partest.docs list` показал 15 страниц. [[status]] обновлён:
3.0.0 указан текущим опубликованным релизом и убран из раздела «Что дальше». Тег `v3.0.0` и
опубликованные артефакты не изменялись.

## 2026-11-28 · update · fail-closed ранние ошибки Allure CLI

Malformed/duplicate selectors, ошибки snapshot glob и collision/snapshot-output проверок больше не
разрешают запись failure pair: CLI печатает диагностику, возвращает `1` и сохраняет входы и выходы.
Поздние baseline/id-map/Allure errors после полной output safety validation по-прежнему заменяют
stale pair на `ok: false`. [[components/allure-completeness]], [[howto/migration]],
`procedures/cover-api.md` и `CHANGELOG.md` 3.0.0 синхронизированы; J4 и dependencies не затронуты.

## 2026-11-27 · update · защита Allure inputs и двухрелизное окно generator

CLI полноты Allure отклоняет output `*-result.json` непосредственно в snapshot до чтения входов,
включая ещё отсутствующий файл и повторный вызов; collision-сравнение путей после `resolve` стало
универсально case-insensitive. [[components/allure-completeness]], [[howto/migration]] и
`CHANGELOG.md` 3.0.0 описывают оба правила. [[proposals]] J4 фиксирует спорную нижнюю границу
`partest-gen` без изменения extra или dependency policy.

## 2026-11-27 · update · случайный ID пары Allure-отчётов

Общий `report_id` теперь криптографически случайный и не зависит от содержимого отчётов, поэтому не
даёт offline dictionary oracle. [[components/allure-completeness]], [[howto/migration]], [[status]] и
`CHANGELOG.md` 3.0.0 синхронизированы; регрессии покрывают повтор одинакового отчёта и partial pair.

## 2026-11-27 · update · обещанные compatibility API удалены в 3.0.0

В коде удалены шесть плоских модулей методологии, мост `partest.project_gen` и пять aliases
`aqa_*`; поддерживаемые `partest.methodology.api.*`, отдельный `partest_gen` и marked-helpers
сохранены. Регрессии проверяют отсутствие старых imports в изолированном интерпретаторе и
работоспособность замен. [[howto/migration]] содержит полные таблицы breaking changes и
replacements; [[components/project-gen]], [[components/overview]], [[concepts/methodology]],
[[decisions/no-domain]], [[howto/contribute]], [[index]], [[status]], `docs/PYPI.md` и
`CHANGELOG.md` синхронизированы. Extra `gen` оставлена установочным удобством, а не мостом.
Раздел 3.0.0 дополнен наблюдаемыми контрактами Allure: общий `report_id` и lock, detectable
partial pair, strict JSON на входе/выходе и whitelist трёх counters при redaction. Исторические
записи прежних релизов не изменены.

## 2026-11-27 · update · major 3.0.0 и Python 3.14

По решению человека неопубликованный кандидат 2.10.0 заменён на 3.0.0: поддержка Python 3.10–3.13
прекращена, metadata/CI/PYPI/[[howto/migration]]/[[status]] переведены на Python >=3.14. Условная
уязвимая ветка Pillow удалена; [[components/allure-completeness]] описывает strict RFC JSON,
whitelist redacted metadata, общий lock и `report_id` пары отчётов. История прежних релизов сохранена.

## 2026-11-27 · update · подготовка 2.10.0

По явной просьбе человека `__version__` поднят до 2.10.0; `CHANGELOG.md` «Unreleased» →
«2.10.0 — 2026-11-27». [[status]] различает подготовленный релиз и последний публичный 2.9.0;
[[howto/migration]] описывает переход на Allure completeness и безопасные ошибки OpenAPI.
После независимых контрольных ролей усилен strict JSON, обработаны глубокая вложенность, неверная
UTF-8 и коллизии `--output` с входными файлами; добавлены регрессии реального текста ошибок и
сохранения YAML parser cause. [[howto/recipes]] и [[howto/enterprise]] уточняют sensitive caller
headers и chaining; [[proposals]] получил спорные J2/J3. По решению человека J3 закрыт двумя
отчётами: защищённым raw и отдельным redacted с однозначными псевдонимами IDs и snapshot names.
Полный набор на Python 3.14.4 — 1595 passed, 2 skipped, 2 warnings; строгие ворота, сборка и twine
пройдены. Публикация не выполнялась.

## 2026-11-26 · update · fail-closed полнота Allure-шардов

Добавлены [[components/allure-completeness]] и публичный `partest.allure_completeness`: явные
expected/actual IDs, raw snapshot reader без угадывания параметров, атомарный JSON и CLI.
[[components/overview]], [[status]], [[index]], `CHANGELOG.md` и `procedures/cover-api.md`
синхронизированы; [[proposals]] J1 закрыт решением человека о разделении валидатора и provenance.

## 2026-11-14 · update · публикация 2.9.0 на PyPI

`partest 2.9.0` вручную опубликован человеком на PyPI 2026-11-14 из чистого клона тега
`v2.9.0` (`7294294`). `python -m pip index versions partest --index-url https://pypi.org/simple`
показывает latest 2.9.0; установка этой версии из официального PyPI подтверждена. [[status]]
обновлён: 2.9.0 указан последним релизом на PyPI и убран из неопубликованных и раздела
«Что дальше»; факт отсутствия публикации 2.8.0 сохранён. Исторические записи о подготовке
не изменены.

## 2026-11-14 · update · кроссплатформенный индекс wiki и зависимости релизной сборки

`tools/docs_common.py` сортирует страницы по относительному POSIX-пути, поэтому `index.json`
не зависит от case semantics файловой системы; regression test добавлен в `tests/test_docs.py`.
В `release.yml` и [[howto/release]] добавлены `setuptools` и `wheel` для прямой сборки
`setup.py sdist bdist_wheel`. [[decisions/distribution]] и [[decisions/docs-architecture]]
актуализированы под перенос процедур в `procedures/`; даты сверки обновлены у страниц,
проверенных по изменённым источникам. Отложенное предложение по канонической сортировке
raw-источников зафиксировано в [[proposals]] (A16). Allowlist package job в `checks.yml` и
описание sdist в [[howto/release]] учитывают `docs/PYPI.md`, который `setup.py` читает для
`long_description`; состав артефакта не изменён.

## 2026-11-14 · update · подготовка 2.9.0 и уточнение публикации 2.8.0

`__version__` поднят до 2.9.0; `CHANGELOG.md` «Unreleased» → «2.9.0 — 2026-11-14»;
[[howto/migration]] называет раздел 2.9.0. [[status]] различает версию в коде 2.9.0,
подготовленный неопубликованный релиз и последний публичный релиз 2.7.0. Проверка
`python -m pip index versions partest --index-url https://pypi.org/simple` показала, что
2.8.0 в публичном индексе также отсутствует: прежнее утверждение о его публикации исправлено,
2.8.0 остаётся задокументированной версией кода. Публикация 2.9.0 не выполнялась.

## 2026-11-14 · update · OpenAPI Basic Auth: источники, HTTPS и безопасные ошибки

[[howto/quickstart]], [[howto/recipes]], [[howto/enterprise]], [[howto/migration]],
[[components/overview]] и `procedures/cover-api.md` описывают привязку учётных данных к
источнику, валидацию `swagger_auth` в coverage, обязательный HTTPS, очистку traceback locals и
`resolve_swagger(..., auth=...)`; `CHANGELOG.md` фиксирует публичный контракт без смены версии.
Даты сверки обновлены у изменённых страниц и у страниц, проверенных по затронутым модулям:
[[backlog-audit]], [[proposals]], [[concepts/methodology]] и [[concepts/coverage-honesty]].
[[status]] отражает работу в Unreleased без смены версии; в [[proposals]] добавлен раздел I
с четырьмя спорными вопросами, выявленными при ревью.

## 2026-11-13 · update · Basic Auth для загрузки спецификации

[[howto/quickstart]] и `procedures/cover-api.md` описывают `swagger_auth` с привязкой учётных
данных к именованному источнику; `CHANGELOG.md` фиксирует новый публичный контракт без смены
версии. Обновлена дата сверки quickstart с `partest/conf.py` и `partest/coverage.py`.

## 2026-11-10 · restructure · явные процедуры для Kimi

Локальные процедуры перенесены в `procedures/` и перечислены в его `README.md`; обновлены
[[index]], `docs/wiki/WIKI.md`, [[howto/contribute]], [[howto/release]], корневые `AGENTS.md`, `README.md`,
`MANIFEST.in` и `tests/test_docs.py`. Даты `verified` обновлены у изменённых страниц.

## 2026-10-26 · update · подготовка 2.8.0

`CHANGELOG.md` «Unreleased» → «2.8.0 — 2026-10-26»; [[howto/migration]] — раздел
«Unreleased» назван 2.8.0. Запись в [[status]] ошибочно объявила 2.8.0 опубликованным на
PyPI; это исправлено 2026-11-14 после проверки публичного индекса.

## 2026-10-26 · update · ревью кандидата 2.8.0: адреса, загрузка спецификации

[[howto/enterprise]] — строки таблицы про ошибки конфигурации и `resolve_swagger`, правило
закрытия `redact_url`, `***@host` для голого DSN, перечень того, что в свободном тексте не
покрыто (устаревшие `;jsessionid=` и фрагмент убраны); [[howto/recipes]] — редиректы,
кодировки тела, честная формулировка `total_timeout`, `resolve_entry_location`, грамматика
только в `partest.conf`; [[howto/migration]] — Unreleased по полной; [[proposals]] — раздел H.

## 2026-10-26 · update · публичные redact_url, грамматика swagger_files, пределы загрузки спецификации

[[howto/enterprise]] — `redact_url`, учётные данные адреса в `redact_text`, строки таблицы про
ошибки конфигурации и `resolve_swagger`; [[howto/recipes]] — публичные имена `partest.openapi`,
`max_bytes` / `total_timeout` / `max_redirects`, раздел о грамматике `swagger_files`;
[[howto/migration]] — раздел Unreleased; [[howto/quickstart]] — виды записи; [[components/overview]]
— строки модулей. `verified` обновлён у страниц, чьи `sources` менялись (`conf.py`, `coverage.py`,
`redact.py`, `openapi.py`).

## 2026-10-25 · update · выпуск 2.7.0

`CHANGELOG.md` «2.7.0 — unreleased» → «2.7.0 — 2026-10-25»; [[status]] — 2.7.0 на PyPI;
[[howto/migration]] — раздел без пометки «candidate».

## 2026-10-19 · update · 2.7.0-кандидат: маскировка — линейное время, без второго прохода

[[howto/enterprise]], [[howto/migration]], [[proposals]] §E2/§E3: скобки внутри строк в обеих
кавычках, маркер усечения только в конце текста, PEM, имена query вне URL и `jsessionid`, новые
окончания заголовков и `Access-Control-Allow-Credentials` видим, уже замаскированное не
маскируется повторно; таблица migration без разрыва, строка про `sig`/`code`/`key` по коду,
уточнение про некорректный шаблон пути. `verified` обновлён у [[howto/release]],
[[howto/contribute]], [[decisions/docs-architecture]] (их `sources` менялись).

## 2026-10-19 · update · 2.7.0-кандидат: маскировка «закрыто при сомнении»

[[howto/enterprise]], [[howto/migration]], [[proposals]] §E2: конец значения в тексте — без
эвристики кавычек, незакрытое значение — до конца отступленного блока; заголовок секретен по
окончанию имени (список), вариант настройки имён в §E2; query — `sig`, `X-Goog-Signature`,
`auth_token`, `session_id`. [[howto/security]]: `key` и `code` в URL не маскируются.

## 2026-10-19 · update · 2.7.0-кандидат: маскировка проще, `known_defect`, повтор ожидаемого статуса

[[howto/enterprise]], [[howto/migration]], [[proposals]] §E2: заголовок секретен по последнему
сегменту имени, query — только однозначные имена, что считается секретом — по видам (ключ тела,
заголовок, query); новые строки Known issues. [[components/overview]], [[proposals]] §G6:
`known_defect` — набор шлюза 502/503/504 (429 — поведение сервиса), пример обхода только для
своего статуса. Из журнала и [[proposals]] убраны слова о процессе разработки.

## 2026-10-19 · update · 2.7.0-кандидат: маскировка: пути, структура значений, каналы вне HTTP

[[howto/enterprise]] (нормализация ключей, заголовки по подстроке, query-параметры подписанных
URL и OAuth, циклы, пересериализация JSON, каналы вне HTTP; `sources` + `token_manager.py`,
`allure_ui.py`, `pytest_plugin.py`), [[howto/migration]] (2.7.0: пересериализация JSON,
`StatusMismatchError` из ветки HTTP-ошибки, провал схемы под набором статусов), [[proposals]]
§E2 (закрытое и остаток). `verified` обновлён у страниц, чьи
`sources` тронуты: [[howto/reporting]], [[backlog-audit]], [[components/overview]],
[[concepts/coverage-honesty]], [[howto/quickstart]], [[howto/upload]],
[[decisions/explicit-type]].

## 2026-10-18 · update · 2.7.0-кандидат: маскировка во всех каналах, уточнения

[[howto/enterprise]] (раздел о маскировке переписан под один обходчик; таблица каналов;
`sources` + `checks.py`, `sideeffects.py`), [[howto/reporting]] (`attach_response` снова не
маскирует по умолчанию), [[howto/recipes]] (`"token": "***"`, `validation_errors`),
[[howto/migration]] (2.7.0: `Data:` — JSON, строка httpx, URL, `StatusMismatchError`,
`validation_errors`, вывод `redact_text`), [[proposals]] §E2 (что сделано, остаток:
`attach_response` — перевернуть в 3.0, XML), `status.md` (строка 2.7.0). `verified` у
[[howto/security]] (тронут `sec_http.py`).

## 2026-10-19 · update · 2.7.0-кандидат: GET BY PARENT снято

Решение: правило GET BY PARENT в 2.7.0 не выпускается, выходы классификатора —
как в 2.6.0. Убрано из `CHANGELOG.md` (Changed), [[howto/migration]], `status.md`;
[[concepts/methodology]] и скилл `partest-cover-api`: GET BY PARENT только из
`subtype_overrides`; `backlog-audit.md`: строка «GET BY PARENT из формы пути — не делается».
[[proposals]] §G4 переписан: кандидатное правило, контрпримеры, вывод; §G6 дополнен (429,
дефект-502, `stand_statuses=`, Allure). [[concepts/coverage-honesty]]: старый `0.0` при нуле
эндпоинтов — «не измерено». [[components/overview]]: `known_defect` — 429, `xfail` во время
прогона. CHANGELOG: тип полей `compare_payloads`, `ErrorDesc.validate` — строка.

## 2026-10-19 · update · 2.7.0-кандидат: замечания к opt-in, округлению и known_defect

[[components/overview]]: `known_defect` — 502/503/504 не воспроизведение, вердикт виден
allure-pytest и rerunfailures, честная граница (`PollTimeout`, `expect`), `xfail` вместе —
ошибка. [[howto/layers]]: `"toward_zero"` для «округлено вниз», `"floor"` — к −∞, `ROUND_UP` /
`ROUND_05UP` не моделируются. [[concepts/methodology]]: стоп-лист префиксов сервиса.
[[howto/coverage-html]], [[howto/migration]]: старый `0.0` пустого прогона — «не измерено»,
`compare --strict` код 2, `null` в воротах jq/JS, ужесточение валидатора. [[proposals]] §G4–G7.
`status.md`: обоснование минора, правило veha. CHANGELOG: восстановлен заголовок
`### Changed` 2.7.0, ссылка «Unreleased → Changed» в 2.5.0 указывает на 2.7.0.

## 2026-10-18 · update · 2.7.0-кандидат: находки перехода потребителя на 2.5.0

[[howto/layers]]: `significant=`, `rounding=`, `assert_all_agree`, пункт про усечение в
ограничениях переписан. [[components/overview]] (`sources` + `known_defect.py`, `compare.py`):
`would_select` и публичное правило opt-in, `optin_comparable`, раздел о маркере `known_defect`.
[[concepts/methodology]]: какое GET BY PARENT классификатор читает и какое нет.
[[howto/coverage-html]]: `optin_comparable`. [[howto/enterprise]]: строка `Logger.warning`.
[[howto/quickstart]], [[howto/migration]], [[howto/release]]: `pip install --no-cache-dir`
сразу после выпуска. [[howto/migration]]: раздел Unreleased стал «2.7.0 (candidate)», строки
GET BY PARENT и `Logger.warning`, таблица «своя копия → имя из пакета». [[proposals]] §G
(отложенное: G1 `Rounded(None)`, G2 сверка модели со схемой, G3 GET BY PARENT без общего
слова). `status.md`: версия в коде 2.7.0 (кандидат), раздел 2.7.0 дополнен. Скилл
`partest-cover-api`: строка классификатора про `get_by_parent` исправлена по коду, пункт про
`known_defect` в чек-листе.

## 2026-10-18 · update · 2.7.0-кандидат: `summary.avg: null`, маскировка во всех каналах, строки 2.6.0

[[howto/coverage-html]] (раздел «A run with no endpoints», `sources` дополнены `payload.py`,
`badge.py`, `compare.py`), [[concepts/coverage-honesty]]: `summary.avg` — `null` без эндпоинтов.
[[howto/enterprise]] (таблица каналов переписана, `sources` + `templates.py`),
[[howto/reporting]], [[howto/recipes]]: маскировка во всех каналах, `attach_response`
маскирует по умолчанию. [[howto/migration]]: раздел Unreleased; в 2.6.0 — `load_confpartest`
без цепочки, какие вызовы поднимают `ConfpartestError`, отчёт не падает (`NOT COUNTED`).
[[proposals]] §E2 — исправлено, с остатком; `status.md` — раздел 2.7.0-кандидата вместо
«Следующий патч». `verified` обновлён у [[howto/upload]] и [[decisions/explicit-type]]
(тронут `partest/client.py`).

## 2026-10-18 · release · 2.6.0

`Unreleased` свёрнут в 2.6.0; `status.md` — 2.6.0 на PyPI; набор прогнан на 3.14 (838 passed, 2 skipped).

## 2026-10-18 · update · запрос спецификации без секретов в логе, остаток проверок

[[howto/enterprise]]: строки о загрузке спецификации (httpx — `auth=` и фильтр INFO-строки,
requests — DEBUG `urllib3` с query), ошибка разбора YAML вне очистки. [[howto/quickstart]] и
[[howto/migration]]: без ini-файла и с `--rootdir` ниже корня набора файл не найдётся.
[[proposals]] F2 d: нулевые ключи вложенной сессии в `call_storage`.

## 2026-10-18 · update · каталог ini вместо rootdir, ошибки без цепочки, остаток маскировки

[[components/overview]], [[howto/quickstart]], [[howto/migration]] (Unreleased; `verified`,
`sources` дополнены `coverage.py` и `analyzer.py`): поиск по месту — в каталоге ini-файла;
переключатели плагина не видят файл, загруженный по месту; состояние сессии восстанавливается
снимком; заметки воркеров xdist доходят до контроллера; относительный путь CA в `tls_verify`.
[[howto/enterprise]] и Known issues 2.5.0: `format_http_status_failure`, `params`/`path` в
`attach_request`, ветка HTTP-ошибки `make_request`, userinfo базового URL; что не покрывает
очистка текста ошибок. [[proposals]] F2: C1–C4, обновлён d.

## 2026-10-17 · update · поиск confpartest: границы, причины отказа, маскировка в Known issues

[[components/overview]], [[howto/migration]] (Unreleased), [[howto/quickstart]] §2 и §8,
[[concepts/coverage-honesty]]: поиск `confpartest.py` в корне pytest ограничен (`--noconftest`,
чужой корень, переключатели плагина), отказы называются в разделах сводки
`partest: confpartest` и `partest: coverage NOT COUNTED`, а не предупреждениями. `CHANGELOG.md`:
Unreleased разложен на Added / Changed / Fixed, утверждение об изоляции UI в pytest-сессии
снято и заменено точным; Known issues 2.5.0 дополнен (`ErrorDesc.status`,
`instrumented_make_request`, строка запроса), таблица каналов маскировки в [[howto/enterprise]]
сверена с ним. [[proposals]]: F1 — дефект методики (ось C, `exception` в среднем), F2 — спорное
по ленивой загрузке. [[howto/ui]]: пример снова через `BasePage`.

## 2026-10-16 · update · вики сверена с колесом 2.5.0: примеры — вызовом, методика — по коду

Вики сверена с колесом 2.5.0 с PyPI; каждый пример ниже запущен, прежде чем его поправить.
[[howto/permissions]], `docs/PYPI.md` и скилл `partest-cover-api`: шаблон пути
уходил в `endpoint` и на провод как `/items/{id}/5` — он идёт в `defining_url`; пример PyPI
дописан до запускаемого (модель, валидатор-экземпляр, фикстура, маркер). [[howto/quickstart]]:
сброс счётчиков после каждого теста обнулял отчёт — теперь раз за сессию, плюс `pytest.ini` с
`pythonpath = .` и строка запуска с записью отчёта. [[howto/reporting]] (`check_status_in` без
`field=`; `attach_response` не маскирует по умолчанию), [[howto/ui]] (`expect_text` нет, хелперы
берут локатор), [[howto/layers]] (`refresh_if_needed` нет — `get_token` сам обновляет
истёкший). [[concepts/methodology]] и [[concepts/coverage-honesty]]: отчёт не считает ось C, а
`exception` засчитывается как 100 %, не исключается — страницы описывают, что считает код.
[[howto/enterprise]]: таблица, какой канал что маскирует. Новый код (ленивая загрузка
спецификации, поиск `confpartest` в корне pytest, сигнал о пустом отчёте) — в
[[components/overview]], [[howto/migration]] (Unreleased), [[status]].

## 2026-10-09 · update · выпуск 2.5.0 подготовлен

По явной просьбе о выпуске раздел `Unreleased` в `CHANGELOG.md` закрыт как 2.5.0 от этой даты,
`__version__` поднят. В разделе первым идёт Known issues: тело ответа маскируется только в
сообщении о провале схемы и его ERROR-строке, остальные каналы — следующим патчем.
[[status]]: версия в коде 2.5.0, PyPI — 2.4.0 до публикации; «Не выпущено» стало разделом
2.5.0, в «что дальше» — маскировка во всех каналах ([[proposals]] §E2).
[[howto/migration]]: раздел «Unreleased» назван 2.5.0. [[backlog-audit]]: владелец ресурса —
2.5.0. Строка о Python 3.14 в `setup.py` передатирована по прогону на 2.5.0.

## 2026-10-07 · lint · ноль предупреждений для `--strict-docs`

`release.yml` гоняет `check_all.py --strict-docs`, и 22 предупреждения линтера сделали бы
выпуск невозможным. Каждая страница сверена с изменениями в своих `sources` с даты её
`verified`, а не только передатирована:

- [[status]] переписан в шапке: код и PyPI — 2.4.0 (проверено `pip index versions`), новые
  возможности помечены «не выпущено», добавлен раздел о них;
- [[howto/quickstart]] — `-p no:partest` снимает и opt-in-отбор; остальное (`partest.env`,
  `TokenManager`, `RiskProfile`, TLS) сверено с кодом;
- [[howto/migration]] — раздел «Unreleased» про httpx-фабрику на деле описывал 2.2.0 и
  переименован; новый «Unreleased» — две смены поведения и что можно удалить у себя;
- [[howto/release]] — пункты про перепрогон на 3.14 и сборку из того, что в git; сломанная
  однострочная команда листинга sdist исправлена;
- [[decisions/distribution]] — sdist содержит `docs/PYPI.md`, публикация идёт через
  `release.yml` с одобрением, урок `partest/env/`;
- [[howto/security]] — `SecHttp` в политике TLS; [[howto/enterprise]],
  [[concepts/coverage-honesty]], [[howto/coverage-html]] — `meta.selection.optin`;
- [[backlog-audit]] — волна 1.6 выпущена в 1.7.0 (было «не выпущена»), строка про владельцев;
- [[howto/contribute]] — проверка `.gitignore` для пакета;
- `components/project-gen`, `decisions/docs-in-wheel`, `howto/permissions`, `howto/ui` —
  сверены, расхождений нет, только дата;
- [[proposals]] — новый раздел D со спорным из ревью.

## 2026-10-07 · update · шесть возможностей, которые потребитель писал сам

Описаны вынесенные из потребителя обобщения (раздел `Unreleased` в `CHANGELOG.md`):
вывод типа для набора статусов — [[concepts/methodology]]; `poll_until` и сверка по
округлению (`partest.rounding`) — [[howto/layers]]; владелец ресурса в `CreatedRegistry` —
[[howto/recipes]]; детерминированные байты zip/xlsx — [[howto/upload]]; opt-in наборы
маркеров и карта новых модулей — [[components/overview]]. У `howto/layers` и
`components/overview` в `sources` добавлены новые модули.

*Поправка от того же дня (ревью):* здесь было написано «`verified` обновлён у страниц, чьи
`sources` затронуты». Это неточно в обе стороны. Дата поднималась у страниц, где правился
текст (`concepts/methodology`, `decisions/explicit-type`, `howto/layers`, `howto/recipes`,
`howto/upload`, `components/overview`), и сверены при этом были только изменённые разделы, а
не страницы целиком — у `howto/recipes` и `howto/upload` дата закрыла и старые расхождения,
которые никто не проверял. А страницы, чьи `sources` этот диапазон тоже задел
(`backlog-audit`, `proposals`, `howto/migration`, `howto/contribute`, `howto/enterprise`),
не правились вовсе. Полная сверка — в записи выше. [[status]] тогда не правился: он называл
версией в коде 2.1.0 при коде 2.4.0.

## 2026-09-23 · update · сверка перед 2.0.0 и даты `verified`

Запись `Unreleased` в `CHANGELOG.md` закрыта как выпуск 2.0.0 от этой даты, `__version__`
поднят. Два раздела `Removed` и два `Changed` внутри одного выпуска слиты: документ, который
и есть обещание потребителю, не должен рассказывать одно и то же в двух местах. Дописано то,
чего в записи не было: `CreatedRegistry.cleanup` среди клиентов со сменившимся умолчанием TLS
(расходилось с [[howto/migration]]), модуль `partest/flags.py`, функция `partest.conf.conf_attr`
и её новое поведение — `ConfpartestError` вместо проглоченного `ImportError`. Формулировка про
`SWAGGER_FETCH_TIMEOUT` («ничего из работавшего не меняется») заменена: раньше таймаута не было
вовсе, теперь 60 секунд, и ради этого правка делалась.

`verified` проставлен датой коммита там, где содержание сверено с кодом сейчас:
`decisions/explicit-type`, `howto/layers`, `backlog-audit`, `WIKI` (у них переписали `sources` на
`partest/methodology/api/*`, а дату не тронули) и `concepts/methodology`, `howto/migration`,
`components/overview`, `howto/ui` (у них дата стояла задним числом). Заодно `status` — версия
кода и последний релиз на PyPI теперь разные строки.

Исправлено по ходу расхождение кода и страницы: [[howto/ui]] обещала, что браузерный захват
слушается `tls_verify = False` из `confpartest`. Он его не читает и читать не должен —
UI-задача не импортирует `confpartest` (`tests/test_ui_isolation.py`); на этой дороге работает
только переменная окружения. Код прав, страница исправлена.

## 2026-09-13 · update · методология стала двумя областями

`concepts/methodology.md` переписана: раньше страница говорила, что методология про API, теперь
описывает две области — API и UI — с одинаковой формой из трёх осей и одной осознанной
асимметрией (у UI нет классификатора, тип поверхности объявляет потребитель). Таблица «было →
стало» для переехавших модулей — в [[howto/migration]], раздел мажорного релиза; дублировать её
на странице концепции не стали, чтобы копия не разъехалась.

Затронуто путями модулей (`partest/methodology/*` → `partest/methodology/api/*`): `index`,
`WIKI`, `backlog-audit`, `status`, `components/overview`, `components/project-gen`,
`decisions/explicit-type`, `howto/contribute`, `howto/layers`, `howto/ui`, `howto/migration`,
а также скилл `partest-cover-api`. В `howto/ui` добавлен раздел «какие проверки должен экран» —
точка входа из UI-практики в методологию.

Исправлено по ходу: страница методологии показывала несуществующий импорт
(`from partest.methodology import required_p1, priority_of`) — таких имён в коде не было ни
одного дня. Заменено на реальные `p1_test_cases` / `required_test_cases`.

## 2026-09-07 · update · 1.8.1 на PyPI

Первый релиз, прошедший через trusted publishing целиком: тег `v1.8.1` запустил прогон,
владелец подтвердил ревью на окружении `pypi`, артефакт уехал. Токена не существует.

Выпущено с ветки `release/1.8.1` — от коммита до выноса генератора, а не с `master`. Патч
состоит из багфиксов, и гнать их через мажорный `2.0.0`, который вдобавок потребует ставить
`partest-gen`, значило бы задержать починку ради несвязанного изменения.

Проверено установкой из PyPI в чистое окружение, а не по странице проекта: все пять находок
закрыты в опубликованном артефакте, включая `meta.selection` на настоящем прогоне
`pytest -m "not rbac"`.

**Замеченное по дороге, полезное на будущее.** Сразу после публикации JSON-API PyPI уже
отдавал `1.8.1`, а `pip index versions` — ещё нет: simple-index и JSON кэшируются отдельно,
плюс pip держит свою копию страницы. Проверять факт публикации надо по
`https://pypi.org/simple/<пакет>/` с `Cache-Control: no-cache`, а ставить — с
`--no-cache-dir`. Иначе выглядит как неудавшийся релиз при удавшемся.

## 2026-09-07 · ingest · отчёт консьюмера о переезде 1.5.0 → 1.8.0

Консьюмер выполнил переезд и прислал отчёт с замерами и двумя снимками покрытия. Источник
остаётся у него (`docs/partest/MIGRATION_1.8.0_REPORT.md`), сюда попали только выводы.

Пять находок разобраны в коде, каждая с тестом в `tests/test_report_comparability.py`;
выпускаются патчем `1.8.1` с ветки `release/1.8.1`, а не через мажорный `2.0.0`.
Корпус построен на числах из отчёта, а не выдуман: воспроизведение на присланных снимках
дало ровно то, что описано (14 ложных регрессий, `comparable: True`), и после правки —
`comparable: False` с объяснением.

Что затронуто в документации:

| Страница | Что стало |
|---|---|
| [[status]] | новый §6 — итог переезда, подтверждённое на живой спеке, пять находок |
| [[concepts/coverage-honesty]] | §2 дополнен: фильтр режет клетки, а не эндпоинты; `meta.selection`; почему потерянные клетки остаются в `regressed` |
| [[howto/migration]] | раздел `## 1.8.0` — планка Python 3.10 и то, что на 3.9 обновление проходит молча; чек-лист исправлен |

**Наблюдение, которое стоит держать в голове.** Отчёт показал, что цифра покрытия у
консьюмера не сдвинулась вообще — но не потому, что 1.7.0 ничего не дал: их overlay
навязывает `defining_url` каждому вызову, а он главнее `path_match`. То есть **починка
резолвера невидима под таким overlay**. Это не баг библиотеки, но это то, о чём стоит
предупреждать в инструкции по переезду.

**Не тронуто намеренно.** `partest/utils/checking.py` печатает диагностику валидации в
stdout по-русски — тот же класс, что F-3, но срабатывает только на упавшей проверке внутри
теста, а не на импорте, и вывод могут парсить. Отдельной задачей, не попутно.

## 2026-09-07 · restructure · генератор уехал в свой репозиторий

`partest.project_gen` выделен в дистрибутив `partest-gen` (соседний репозиторий
https://github.com/Dec01/partest-gen, заведён накануне вечером). Обоснование — ADR
`decisions/separate-package.md` **там**; здесь копии нет намеренно, копия протухает
в день правки оригинала.

Что изменилось в документации этого репозитория:

| Страница | Что стало |
|---|---|
| [[components/project-gen]] | из справочника по генератору — в указатель: мост, экстра, направление зависимости, что осталось здесь |
| [[components/overview]] | `project_gen/` в карте пакета описан как устаревший мост |
| [[howto/contribute]] | убран generator smoke; вместо него раздел «генератор — отдельный пакет» и кросс-репозиторная проверка методологии |
| [[howto/quickstart]], [[howto/ui]], [[howto/recipes]] | команды `partest-gen` снабжены `pip install partest-gen` — раньше CLI приезжал вместе с харнессом |
| [[status]] | новый §5 «Соседний пакет»: версия, нижняя граница, порядок релизов, хвост про мост |
| [[proposals]] | C2 (`partest-gen explain`) помечен как переданный; здесь остался только запрос на публичную «причину классификации» |
| [[decisions/no-domain]] | строка про `partest-gen` убрана из таблицы границы |
| `docs/PYPI.md`, `README.md` | генератор описан как отдельный пакет со своей установкой |
| `.claude/skills/partest-scaffold/` | удалён — переехал целиком, вместе с `references/post-gen-playbook.md` |
| `.grok/skills/partest/SKILL.md` | строка про скаффолд заменена ссылкой на соседний репозиторий |

Попутно починены три места, которые протухли раньше и всплыли при сверке:
`tools/check_all.py` ссылался на удалённый ADR `decisions/pypi-only.md` и утверждал, что
публичного CI нет; `MANIFEST.in` — на тот же ADR; docstring `partest/docs/__init__.py`
утверждал «distributed through PyPI only». Всё три — следы состояния до выхода в публичный
GitHub.

Тесты: `tests/test_project_gen_*.py` (6 файлов) уехали, вместо них
`tests/test_project_gen_bridge.py`. Из `tests/test_l1_tools.py` вынут единственный кейс про
CLI генератора. `tests/fixtures/sample_openapi.yaml` **скопирован**, а не перемещён: здесь его
читает `test_l1_tools.py`.

## 2026-09-06 · update · 1.8.0 на PyPI

Выпущена вручную владельцем: trusted publishing ещё не подключён на стороне PyPI и GitHub.
Проверено по индексу, а не по странице (у неё кэш): `1.8.0`, `requires_python='>=3.10'`.

Из этого следовала правка workflow. Тег `v1.8.0` запустил бы публикацию того, что уже
опубликовано, и релиз закончился бы красным прогоном на пустом месте. Теперь `release.yml`
сначала спрашивает у PyPI, есть ли эта версия, и пропускает публикацию, если есть; плюс
`skip-existing` как второй рубеж. Тег после ручной загрузки и повторный запуск прогона
больше не считаются ошибкой.

Инструкция консьюмера переведена на пин `1.8.0` с оговоркой про Python 3.10+ — aqa на 3.10,
подходит. Отмечено, что `1.5.0` и `1.7.x` ставятся и на 3.9, если понадобится откат.

## 2026-09-06 · restructure · публикация без токена

Владелец предложил передать мне токен PyPI, чтобы я выпускал релизы. Токен я не принимаю
и в файлы не сохраняю — это правило не снимается разрешением. Присланный отозван как
скомпрометированный: он побывал в переписке открытым текстом.

Вместо этого настроено **trusted publishing**: PyPI опознаёт workflow по его личности
через OIDC. Токена не существует вообще — нечего хранить, нечего ротировать, нечего терять.
`.github/workflows/release.yml` запускается тегом `v*`, перепроверяет всё со
`--strict-docs`, отказывается продолжать, если тег и `__version__` разошлись, и ждёт
ревью на окружении `pypi`. Это ревью и есть согласование: до клика человека на PyPI
ничего не уходит.

Разделение получилось честнее прежнего: я готовлю релиз и ставлю тег, владелец
подтверждает одним действием там, где это видно и записано.

Требует однократной настройки на стороне PyPI и GitHub — шаги в шапке workflow и в
[[howto/release]].

## 2026-09-06 · update · закрыты хвосты: CI, корпус ключей, минимальный Python

Появился публичный CI (`.github/workflows/checks.yml`) — то, что стало возможно после
перехода на открытый репозиторий. Гоняет `tools/check_all.py` и отдельно проверяет
содержимое собранных артефактов. Публикация осталась ручной.

Строгость линтера доков разделена: в CI протухшая страница — сигнал, на релизе
(`--strict-docs`) — повод не выпускать. Иначе CI краснел бы от нормального хода работы.

**CI сразу окупился, ещё до первого прогона на сервере.** Матрица включала 3.9 —
заявленный в классификаторах минимум. Проверил локально: 19 тестов падают,
`partest-gen` на 3.9 не работает вовсе, потому что `Path.write_text(newline=...)`
появился в 3.10. Поддержка 3.9 была написана в метаданных и никогда не проверялась.
По решению владельца минимум поднят до 3.10, а не залатан: держать заявление, которое
не выполняется, хуже, чем его снять. Проекты на 3.9 остаются на 1.7.1 — pip разрулит сам.

Закрыт B1 из [[proposals]]: `tests/test_coverage_keys.py` — корпус на 15 случаев для
функции, решающей, какому эндпоинту засчитан вызов. Проверяется настоящая точка входа
со спекой-заглушкой, а не чистый матчер: связка между ними и была местом, где прежняя
эвристика врала.

Инструкция консьюмера обновлена на пин `1.7.1`.

## 2026-09-06 · update · релиз 1.7.1

Патч: метаданные и документация, поведение кода не менялось. На страницу PyPI выведены
ссылки на репозиторий — `project_urls` (Source, Issues, Changelog, Documentation) и `url`,
переведённый с PyPI на GitHub. Без этого решение [[decisions/distribution]] существовало
только на бумаге: пользователь пакета не имел способа найти исходники.

Заодно поднят пол в шаблонах `partest-gen`: `partest>=1.5.0` → `>=1.7.0`. Проект,
сгенерированный сегодня, не должен стартовать на версии, где ключи покрытия и классификация
эндпоинтов заведомо неверны.

Артефакт проверен до публикации: 14 пользовательских страниц в колесе, в sdist только
`partest/**`, `CHANGELOG.md`, `LICENSE` и файлы сборки; сканирование обоих на имена
консьюмера и организации — ноль; установка в чистое окружение, `python -m partest.docs`
и импорт публичного API работают.

## 2026-09-06 · restructure · репозиторий стал публичным

Исходники выложены на GitHub. Прежнее решение «только PyPI, публичного GitHub не будет»
заменено на [[decisions/distribution]]: два канала с разными ролями — PyPI отвечает на
«как пользоваться», репозиторий на «как устроено и почему».

ADR переименован из `pypi-only` в `distribution`: имя, которое противоречит содержанию,
и есть та самая гниль, против которой вся эта конструкция.

Перед публикацией из дерева и из **всей** истории вычищены снапшоты бэклога консьюмера,
вытесненные внутренние документы, имя организации с полным локальным путём (он был публичен
в `v0.2.6` и `v0.2.16`) и название консьюмер-проекта в прозе и docstring. Проверено по
опубликованной истории после пуша: ноль вхождений.

Пересмотрены следствия, а не только сам ADR: `AGENTS.md` (запрет на публикацию дерева снят),
скилл релиза, чек-лист, [[decisions/docs-in-wheel]] — теперь документация едет в колесе не
из-за отсутствия зеркала, а ради чтения без сети. Публичный CI стал возможен и записан как
открытый вопрос, а не как решение.

В `setup.py` добавлены `project_urls` (Source, Issues, Changelog, Documentation), `url`
переведён с PyPI на репозиторий; `docs/PYPI.md` и корневой `README.md` теперь ведут на него.

## 2026-09-06 · update · 1.7.0 выпущена, инструкция консьюмеру

Версия опубликована на PyPI, `## Unreleased` в CHANGELOG стал `## 1.7.0`, [[status]]
переведён на выпущенный релиз.

Написана инструкция по переезду и передана в репозиторий консьюмера.
Писал не по памяти, а по фактам его репозитория — проверил, что там есть overlay
`resource_tracker.py`, autouse-дренаж `cleanup_tracked_after_test`, overlay
`coverage_report/` на ~2000 строк и что `-n 3` рекомендован в `run_safe.ps1`.

Главное, что вынесено в начало документа: **цифры покрытия изменятся**. Это результат
починки path-resolve и классификатора, а не регрессия. Если этого не ждать, отчёт после
бампа читается как поломка.

Полезная находка при разборе: 150 вызовов легаси-псевдонимов у консьюмера идут через один
шим, поэтому предупреждения снимаются правкой одного файла, а не 150.

## 2026-09-05 · update · лицензия и поправка про маркер

Добавлен `LICENSE` (MIT, `Copyright (c) 2024-2026 Parshin Ewgeniy`), едет и в колесо, и в
sdist; `license="MIT"` объявлена в метаданных. Год взят от первой публикации на PyPI —
`0.1.10`, 2 декабря 2024, а не от даты, которую я бы угадал.

**Поправка к вчерашнему аудиту.** Я записал дефолт `TEST_MARKER = "AQA"` как утечку имени
консьюмер-проекта. Это неверно: AQA — общепринятое сокращение для автоматизации
тестирования. Дефолт остаётся, формулировки в [[decisions/no-domain]], в коде и в тесте
исправлены: маркер описан как осознанный нейтральный выбор, от которого зависит очистка,
а не как долг.

Депрекация `aqa_*` при этом остаётся в силе, но по другой причине: это дубли к `marked_*`,
а одна сущность с двумя публичными именами — лишняя поверхность независимо от названия.

Тест переписан с «исключения из правила» на проверку по существу: маркер непустой,
попадает в сгенерированные имена и переопределяется через `TEST_DATA_MARKER` — последнее
проверяется запуском подпроцесса с этой переменной.

## 2026-09-04 · lint · аудит того, что реально уезжает в PyPI

Проверял не намерение, а содержимое собранных артефактов. Wiki, снапшоты `raw/`, архив,
`.claude` и `.grok` в пакет не попадали и раньше. А вот две вещи попадали:

`tests/` уезжали в sdist — с путём к внутреннему снапшоту в docstring и, отдельная ирония,
со списком названий сервисов консьюмера внутри теста, который защищает шаблон отчёта ровно
от этих названий. Плюс половина этих
тестов требует `tools/`, `docs/wiki/`, `.claude/` — из sdist они всё равно не прошли бы.
Вычищены через `prune`.

Корневой `README.md` тоже уезжал: он обращён к репозиторию и ссылается на `docs/wiki/`,
`AGENTS.md`, `.claude/skills/` — ничего из этого в пакете нет. Убран; описание для PyPI
берётся из `docs/PYPI.md`.

`CHANGELOG.md` остаётся (он полезен потребителю), но исторические записи 1.3–1.4 назывались
именем консьюмер-проекта — обезличены. Баннер сгенерированных страниц больше не указывает
на `docs/wiki/` и `tools/`, которых у пользователя нет.

Тест `test_nothing_published_names_the_consumer_project` нашёл больше, чем я искал: имя
консьюмер-проекта стояло в docstring и в `--help` самого пакета — 15 мест. Убрано.

Осталось два открытых вопроса владельцу, записаны в [[decisions/distribution]]: отсутствие
файла `LICENSE` при заявленном MIT и дефолт `TEST_MARKER = "AQA"` — последнее уже
поведение, а не проза, и меняется только мажорной версией.

## 2026-09-04 · update · витрина: задержки, ссылки на фильтр, markdown

Колонка p95 в матрице с порогами из методологии; эндпоинты без замеров уезжают вниз при
любом направлении сортировки — «неизвестно» не быстро и не медленно. Фильтр теперь в URL,
то есть отфильтрованный вид стал ссылкой. Экспорт markdown с оговоркой о качестве
прогона: таблицу унесут в тикет, значит предупреждение должно уехать вместе с ней.

Шаблон переведён целиком на английский — в странице, которая едет всем пользователям,
половина подписей была русской.

Проверял в браузере: значения и цвета колонки, обе сортировки, запись фильтра в hash,
содержимое markdown. **Не проверено в браузере** восстановление фильтра из ссылки при
загрузке: пане предпросмотра не передаёт фрагмент URL. Код пути закреплён структурным
тестом, но сквозного прогона не было.

По дороге поймал собственную ошибку: `python .tmp_preview/render.py` импортировал
установленный пакет вместо рабочего дерева, и часть проверок шла против старой версии.

Осталось от `LIB-COV-HTML`: палитра Ctrl+K и отдельный drawer вместо раскрывающейся
строки. Это удобство, а не честность отчёта.

## 2026-09-04 · update · бэклог закрыт, обслуживание пакета

`LIB-REC-UI-TICKET` — последний пункт cookbook-долга — закрыт разделом «Covering a
ticket item» в [[howto/ui]]: пять колонок пункта тикета и правило «проверяй значение,
а не факт видимости элемента». Бэклог консьюмера по коду и докам закрыт полностью,
кроме витрины HTML, где сделаны обязательные элементы.

Взято из [[proposals]]: `py.typed` (с честной оговоркой про частичное покрытие —
`__getattr__` у `TrackingApiClient` типизируется как `Any`), `DeprecationWarning` на
функции `aqa_*`, и `tools/check_all.py` как единственная команда перед релизом.

Атрибуты `TypesTestCases.type_*` намеренно оставлены без предупреждений: метакласс на
широко используемом типе ради переименования — непропорциональная цена, и модуль сам
обходит эти атрибуты через `dir()`.

## 2026-09-04 · update · наблюдение side-effect без кредов

`LIB-REC-SIDEEFFECT` числился на HOLD, но HOLD был блокером **консьюмера** — у него не
было доступа к стенду. Библиотечная часть от кредов не зависит: контракт наблюдения,
read-only пробы, фейки для разработки. Сделано.

Два решения, которые важнее кода:

Фейк не даёт притвориться. `InMemoryObjectStore` и `InMemoryBus` помечают всё, что
отдают, как simulated, а `Observation.require()` такое наблюдение отвергает. Иначе
получили бы ровно то фиктивное покрытие, против которого вся волна: зелёный тест,
за которым ничего не стоит.

Недоступная поверхность не отменяет тест. `observe_or_hold` записывает HOLD и идёт
дальше — проверки HTTP-контракта сохраняют силу, пропуск целого теста выбросил бы и их.

Read-only зашит, а не задокументирован: проба БД отвергает всё, кроме одиночного
SELECT, включая `WITH x AS (DELETE ... RETURNING *) SELECT * FROM x`, который
PostgreSQL выполнил бы. Перекос сознательный — заблокировать законное чтение стоит
переформулировки, пропустить запись стоит данных.

## 2026-09-04 · update · закрыт cookbook-долг

Три новые страницы в колесе: [[howto/upload]] (gate против pipeline, корпус мутаций),
[[howto/layers]] (слои L0–L4, классы сценариев, поверхности интеграции), таблица
«какой `type=` для какого вызова» в [[howto/recipes]].

Код к upload: `partest/files.py` — фабрики байт и корпус мутаций на одной stdlib.
Файлы генерируются, а не лежат в репозитории: настоящие книги несут настоящие данные.
В корпусе намеренно нет zip-бомб и эксплойтов, и ни один случай не превышает мегабайта.

Существенная деталь дизайна: у случая три возможных ожидания, а не два. Подделка
содержимого — `fact`, а не `reject`: гейт, проверяющий только расширение, это
законное решение, когда разбором занимается воркер. Библиотека не вправе называть это
багом.

Осталось из cookbook-долга: `LIB-REC-UI-TICKET`; `LIB-REC-SIDEEFFECT` на HOLD до
доступа к object store и шине.

## 2026-09-04 · update · витрина покрытия говорит о качестве прогона

Добавлены обязательные по спеке элементы: баннер частичного или неслитого прогона,
счётчик «не вызывали в этом прогоне» с кликом в фильтр, видимая кнопка сброса, KPI
задержек. Пресеты фильтров переписаны — в шаблоне, который едет всем пользователям,
были захардкожены названия сервисов консьюмера, а в подвале — имя проекта.

Проверял не чтением, а прогоном в браузере. Так нашлись две вещи: скрипт падал на
`localStorage` в песочнице и уносил с собой всю страницу (теперь каждый доступ
защищён), и подтвердилось, что клик по счётчику фильтрует ровно два невызванных
эндпоинта, а сброс возвращает все пять.

Не сделано и честно записано в [[status]]: drawer, состояние фильтров в hash URL,
экспорт CSV/markdown, палитра Ctrl+K, ms на клетке матрицы.

## 2026-09-04 · update · override подтипов и compare с учётом kind

`subtype_overrides` в confpartest — карта `(METHOD, шаблон) → подтип`, словарём или YAML.
Проверка живёт **внутри** `classify_endpoint`, а не подменяет ссылку: `coverage.py`
импортирует функцию по значению до чтения конфигурации проекта, поэтому патч модуля
декоратор бы не увидел. Спека отдельно предупреждала про эту ловушку.

`compare_payloads` перестал считать регрессией эндпоинт, который в этом прогоне просто
не вызывали: он уходит в `not_run`, его `missing` игнорируется. Добавлены `comparable`
и `warnings`, в CLI — `compare --strict` с кодом 2.

Документация: [[concepts/methodology]] (как объявить override), [[howto/coverage-html]]
(сравнение прогонов).

## 2026-09-04 · update · реализовано P0-ядро волны 1.7

Закрыты оба пункта, из-за которых цифра покрытия врала: слияние шардов между воркерами
xdist и таксономия `kind`. Плюс `meta.workers/merged/partialRun/unseenRatio`, замеры
`elapsed_ms` с агрегатами по типам и обрезка истории до двух прогонов.

Слияние проверено настоящим прогоном `-n 2` в подпроцессе — шесть эндпоинтов, два
воркера, контроллер видит все шесть. Мок здесь ничего бы не доказал.

Осознанное отклонение от спеки: вместо jsonl на каждый вызов воркер пишет один шард на
финише сессии. Контракт слияния тот же, зато нет поблочных локов и рваных строк на
Windows. Записано в [[backlog-audit]] §2.

Остаточное ограничение, которое честнее назвать, чем прятать: отчёт из теста слияния не
видит — `test_zorro` живёт на воркере, слияние на контроллере. Описано в
[[concepts/coverage-honesty]] §1 и [[howto/enterprise]], там же ключи
`PARTEST_COVERAGE_JSON` / `PARTEST_COVERAGE_HTML`.

Противоречие приоритетов из бэклога (P0, но стоят в 1.7) снято — сделано сразу после 1.6.

## 2026-09-04 · update · реализована волна 1.6

Кодовые пункты бэклога, которые аудит нашёл открытыми, закрыты: классификатор
(границы сегментов и порядок ACTION), резолвер путей `partest/path_match.py`,
трекинг до валидации через хук ответа, `_cleanup_fields`, хелперы четырёх клеток
доступа. Вердикты в [[backlog-audit]] перевёрнуты, план в [[status]] §3 переписан.

Новая страница в колесе: [[howto/permissions]]. Дополнены [[howto/recipes]]
(track-before-validate, `cleanup_since`, маркер в required-only) и
[[concepts/coverage-honesty]] §3 — эвристика ключей заменена описанием резолвера.

Попутно найден баг 1.5.0: обёртка Allure-шага превращала любое исключение внутри
блока в `RuntimeError: generator didn't stop after throw()`, из-за чего диагностика
несовпадения статуса и провала схемы не доходила до отчёта. Вынесено в
`partest/allure_step.py`.

Линтер сработал по назначению: поймал дефолтный маркер `AQA` в примере
[[howto/recipes]], уезжающем в колесо.

## 2026-09-04 · lint · сверка бэклога с кодом

Проверка каждого пункта снапшота бэклога против фактического кода: [[backlog-audit]].
Результат — документационные требования бэклога применены, **кодовые (1.6 и 1.7) не начаты**.
Два бага классификатора воспроизведены запуском (`/media-types` и `/mentions` определяются как
BY SELF), порядок трекинга в `TrackingApiClient` подтверждён чтением.

Идеи развития сверх бэклога вынесены отдельно: [[proposals]] (статус `draft`, не согласовано).

## 2026-09-04 · restructure · полная реорганизация документации

Разделили документацию на четыре слоя: границы (`AGENTS.md`), процедуры (`.claude/skills/`),
знание (`docs/wiki/`), источники (локально, вне git). Обоснование и замеры «как было»:
[[decisions/docs-architecture]].

Перенос — все файлы через `git mv`, ни один не удалён:

| Было | Стало |
|---|---|
| `docs/QUICKSTART.md` | [[howto/quickstart]] |
| `docs/MIGRATION.md` | [[howto/migration]] |
| `docs/REPORTING.md` | [[howto/reporting]] |
| `docs/COVERAGE_REPORT.md` | [[howto/coverage-html]] |
| `docs/SECURITY.md` | [[howto/security]] |
| `docs/UI_QUICKSTART.md` | [[howto/ui]] |
| `docs/RECIPES.md` | [[howto/recipes]] |
| `docs/ENTERPRISE.md` | [[howto/enterprise]] |
| `docs/DEVELOPMENT.md` | [[howto/contribute]] (переписан: таблицы волн ушли в [[status]]) |
| `docs/RELEASE_1.5.0.md` | [[howto/release]] (обезличен); исходный чек-лист вне репозитория |
| `docs/PROJECT_GEN_ROADMAP.md` | [[components/project-gen]] |
| `docs/IMPLEMENTATION_PLAN.md` | слито в [[status]], оригинал вне репозитория |
| `docs/LIBRARY_ROADMAP.md` | слито в [[status]], оригинал вне репозитория |
| `docs/MIGRATION_1.3.0_ISSUES.md` | слито в [[status]]; из колеса убран, оригинал вне репозитория |
| `docs/README.md` | `docs/PYPI.md` (самодостаточный `long_description`) |
| `partest/docs/*.md` (12 ручных копий) | генерируются `tools/docs_build_wheel.py` |

Новые страницы: [[status]], [[index]], этот журнал, [[concepts/methodology]],
[[concepts/coverage-honesty]], [[components/overview]], пять ADR в `decisions/`.

Разрешённые противоречия:

- репозиторная копия трекера миграции (2026-08-14) утверждала «роадмап библиотеки пуст»;
  источник (2026-09-04) описывает релизы 1.6 и 1.7. Принят более поздний источник;
- `LIB-11` и `LIB-15` числились «проверить в partest-repo» — закрыты, тесты в репозитории есть;
- `LIB-XDIST` помечен P0 во внешнем бэклоге, но стоит в 1.7 по порядку релизов; противоречие оставлено
  явным в [[status]] §3 с временной мерой «не гонять zorro под xdist».

Вычищено из страниц, уезжающих в колесо: имя консьюмер-проекта в прозе, внутренние ID волн
(`L5.3`, `LIB-16`, `LIB-REC-*`), баннеры версий. Идентификаторы кода (`aqa_*`, `_aqa_monitor`)
оставлены — это реальный публичный API, переименование потребует мажорной версии.

## 2026-09-04 · ingest · снапшот бэклога консьюмера

Снапшот бэклога консьюмера, 10 файлов, положен в локальный `docs/raw/` (вне git — он описывает
чужой продукт и инфраструктуру). Источник не редактируется; следующий снапшот кладётся в каталог
с новой датой, старый остаётся.

Что из него вошло в [[status]]: состав релизов 1.6 / 1.7, HOLD по Testing Atlas, cookbook-долг,
консьюмерский остаток (полный прогон на стенде, overlay трекинга).
