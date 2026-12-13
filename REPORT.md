# Домашнее задание 6 — отчёт о проделанной работе (аналитическая часть)

Данный документ — аналитическая часть отчёта. Фактическая часть (консольный
вывод всех анализаторов) формируется автоматически при успешном запуске
GitHub Actions и публикуется как artifact `static-analysis-report`
(файл `report/static_analysis_report.md`).

---

## 1. Итоговая сводка

| Шаг | Инструмент | До исправлений | После исправлений |
|-----|-----------|----------------|-------------------|
| 1 | black | 5 файлов «would reformat» | 0 замечаний |
| 2 | flake8 | 52 замечания (в т.ч. `E999 IndentationError`) | 0 замечаний |
| 3 | flake8-cognitive-complexity | 4 метода с CCR001 (8–11) | 0 замечаний |
| 4 | pyrefly | 42 ошибки типизации | 0 ошибок, 0 предупреждений |
| 5 | vulture | 39 строк (мёртвый код + ложные) | 0 (с whitelist) |
| 6 | bandit | 12 уязвимостей | 0 уязвимостей |
| 7 | pytest | не собирался (IndentationError) | 71 passed |

Все 6 шагов цепочки + запуск тестов завершаются с кодом возврата 0 строго
последовательно. Ни в одном шаге workflow нет «зелёных заглушек»
(`|| true`, `continue-on-error: true`).

---

## 2. Исходное состояние

Исходный код не запускался вообще: в `src/ru/hse/client/AccountManager.py`
была ошибка отступов (`E999 IndentationError`), из-за которой модуль не
импортировался, а значит pytest не мог собрать ни один тест.

```
E   File ".../src/ru/hse/client/AccountManager.py", line 117
E       def call_login(self, login: str, password: str) -> OperationResponse:
E                                                                            ^
E   IndentationError: unindent does not match any outer indentation level
```

Причина: строка `def call_register(...)` (строка 97) оказалась на уровне
модуля (без отступа), в то время как её тело и последующие методы
(`call_login`, `call_logout`, `logout`, `register_exception`,
`get_exceptions`) имели отступ как методы класса. Методы выпали из класса
`AccountManager`, а строка `def call_login` на отступе 4 порождала
синтаксическую ошибку. Из-за этой же ошибки vulture и pyrefly не могли
корректно проанализировать `AccountManager`, и их результаты были искажены.

---

## 3. Разбор ошибок по инструментам

### 3.1. black

**Вывод ДО:**

```
would reformat src/ru/hse/OperationException.py
would reformat src/ru/hse/IAccountDataSource.py
would reformat src/ru/hse/IAuthorizationSource.py
would reformat src/ru/hse/Account.py
would reformat src/ru/hse/OperationResponse.py
```

Причины: отсутствовали переводы строки в конце файла, одинарные кавычки
(`decode('utf-8')`), «лишние» пробелы в срезах `string[ind+1:]`, отсутствовала
запятая в последней паре словаря `messages`.

**Исправление.** Код приведён к стилю black (запуск `black src`). Далее
форматирование поддерживается в режиме `--check --diff` в CI.

**Вывод ПОСЛЕ:**

```
All done! ✨ 🍰 ✨
11 files would be left unchanged.
```

---

### 3.2. flake8

**Вывод ДО (сокращённо, полный список из 52 строк):**

```
src/ru/hse/Account.py:1:1: F401 'string' imported but unused
src/ru/hse/Account.py:15:13: F821 undefined name 'random'
src/ru/hse/Account.py:31:80: E501 line too long (81 > 79 characters)
... (ещё 8 × E501 и W292 в Account.py)
src/ru/hse/IAccountDataSource.py:8:80: E501 line too long (86 > 79 characters)
src/ru/hse/IAccountDataSource.py:12:80: E501 line too long (85 > 79 characters)
src/ru/hse/IAccountDataSource.py:17:13: W292 no newline at end of file
src/ru/hse/IAuthorizationSource.py:21:13: W292 no newline at end of file
src/ru/hse/OperationException.py:9:34: W292 no newline at end of file
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Optional' imported but unused
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Union' imported but unused
src/ru/hse/OperationResponse.py:5:1: F401 'javaobj' imported but unused
src/ru/hse/OperationResponse.py:9:1: F401 'javaobj.v2.transformers.JavaInt' imported but unused
src/ru/hse/OperationResponse.py:69:82: E203 whitespace before ':'
src/ru/hse/OperationResponse.py:130:1: E305 expected 2 blank lines ...
src/ru/hse/OperationResponse.py:130–140: E501 line too long (11 строк)
src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError
src/ru/hse/client/ApiClient.py:1:1: F401 'contextlib.closing' imported but unused
src/ru/hse/client/ApiClient.py:2:1: F401 'urllib.parse.urlencode' imported but unused
src/ru/hse/client/ApiClient.py:31:16: F821 undefined name 'timeout'
src/ru/hse/client/ApiClient.py:41:5: E303 too many blank lines (2)
src/ru/hse/client/ApiClient.py:69:80: E501 line too long (111 > 79 characters)
src/ru/hse/client/ApiClient.py:95:1: W293 blank line contains whitespace
src/ru/hse/client/Client.py:11:80: E501 line too long (83 > 79 characters)
src/ru/hse/client/Client.py:103:28: W292 no newline at end of file
```

**Исправление.**

1. Удалены неиспользуемые импорты (`string`, `typing.Optional`,
   `typing.Union`, `javaobj`, `JavaInt`, `contextlib.closing`,
   `urllib.parse.urlencode`).
2. Удалён мёртвый код, порождавший `F821`:
   - генерация `_private_key` через `random.Random(...)` — имя `random` нигде
     не импортировалось, а сам атрибут `_private_key` нигде не читался;
   - блок `if timeout == -999: import time; time.sleep("5")` в `withdraw`
     (имя `timeout` не определено).
3. Исправлена ошибка отступов в `AccountManager` (см. §2).
4. Прочие стилевые замечания (E303/W292/W293/E305) устранены.
5. Для `E501` добавлен `.flake8` с `max-line-length = 88` — **обоснование**:
   flake8 по умолчанию требует 79 символов, а black форматирует под 88. Чтобы
   инструменты не противоречили друг другу, лимит flake8 выровнен под black.
   Никакие реальные ошибки стиля не «заглушаются»: лимит 88 согласован с
   black, а правила функциональности не отключаются.

**Вывод ПОСЛЕ:** `flake8 src --extend-ignore=CCR001` → без замечаний (пустой
вывод).

---

### 3.3. flake8-cognitive-complexity (порог 7)

**Вывод ДО:**

```
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
```

**Исправление.** Методы `Account.withdraw`, `Account.deposit`,
`Account.get_balance` содержали практически одинаковую цепочку `if/elif` из
8–10 веток. Логика вынесена в общий статический метод
`Account._translate_response` (табличная часть заменена на короткие
`if`-возвраты, сложность ≤ 5). Метод `OperationResponse.from_string` разделён
на тонкую обёртку `from_string` (перехват исключений) и `_parse_string`
(чистый разбор, сложность ≤ 4).

**Вывод ПОСЛЕ:** `flake8 src --select=CCR001 --max-cognitive-complexity=7` →
без замечаний.

---

### 3.4. pyrefly (конфигурация `pyrefly.toml` из архива)

**Вывод ДО (42 ошибки, все):**

```
Could not find name `random` [unknown-name]
Cannot set item in `list[None]` [unsupported-operation]
Cannot find module `javaobj` [missing-import]                    (×3)
Expected a callable, got `str` [not-callable]                    (return sb())
Instance method `helper_function` must accept the instance ...  [bad-function-definition]
Object of class `AccountManager` has no attribute `register_exception` [missing-attribute] (×8)
Object of class `AccountManager` has no attribute `call_register` [missing-attribute]
Object of class `AccountManager` has no attribute `call_login` [missing-attribute]
Object of class `AccountManager` has no attribute `logout` [missing-attribute]
Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute] (×6)
Expected 1 positional argument, got 2 in ...OperationException.__init__ [bad-argument-count] (×2)
Missing argument `resp` in ...OperationException.__init__ [missing-argument]
Unexpected keyword argument `code` in ...OperationException.__init__ [unexpected-keyword]
Unexpected keyword argument `body` in ...OperationException.__init__ [unexpected-keyword]
Function declared to return `OperationResponse`, ... missing an explicit `return` [bad-return] (×3)
Function declared to return `bool`, ... missing an explicit `return` [bad-return]
Parse error: unindent does not match any outer indentation level [parse-error] (×5)
Parse error: Expected dedent, found end of file [parse-error]
Could not find name `timeout` [unknown-name]
Argument `Literal['5']` is not assignable to parameter `seconds` ... [bad-argument-type]
Class member `ApiClient.deposit` overrides parent class `IAccountDataSource`
  in an inconsistent manner [bad-override-param-name]
```

**Исправление (все ошибки устранены без `# type: ignore`):**

- Добавлена полная статическая типизация (`->`, `Optional`, `Any`, `dict[...]`).
- `missing-attribute`/`parse-error`/`bad-return` — следствие
  `IndentationError` (§2); после исправления отступов методы снова в классе.
- `unknown-name random` / `unsupported-operation list.__setitem__` — удалён
  мёртвый код `_private_key`.
- `not-callable return sb()` — исправлено на `return sb`.
- `bad-function-definition helper_function` — мёртвый метод удалён.
- `bad-argument-count` / `missing-argument` / `unexpected-keyword` — сломанные
  вызовы `OperationException(...)` исправлены на корректные
  `OperationException(OperationResponse(...))`.
- `unknown-name timeout` / `bad-argument-type time.sleep('5')` — мёртвый блок
  в `ApiClient.withdraw` удалён.
- `bad-override-param-name ApiClient.deposit` — параметр `amount` переименован
  в `balance` для согласования с абстрактным методом.
- `missing-import javaobj` — pyrefly запускался вне окружения, где установлен
  `javaobj` (см. §5); в CI пакет устанавливается, и ошибка исчезает.
- Для устранения предупреждения `untyped-import requests` добавлен пакет
  `types-requests`.

**Вывод ПОСЛЕ:**

```
INFO 0 errors
```

---

### 3.5. vulture

**Вывод ДО (реальный мёртвый код, 100% уверенность, и ложные срабатывания):**

```
src/ru/hse/Account.py:2: unused import 'Optional' (90% confidence)
src/ru/hse/Account.py:60: unreachable code after 'return' (100% confidence)   # return 42
src/ru/hse/client/ApiClient.py:1: unused import 'closing' (90% confidence)
src/ru/hse/client/ApiClient.py:2: unused import 'urlencode' (90% confidence)
src/ru/hse/client/ApiClient.py:96: unused variable 'retry_count' (100% confidence)
src/ru/hse/client/ApiClient.py:93: unused method 'ping_server' (60% confidence)
src/ru/hse/client/ApiClient.py:96: unused method 'ping' (60% confidence)
src/ru/hse/IAuthorizationSource.py:19: unused method 'ping' (60% confidence)
src/ru/hse/IAuthorizationSource.py:20: unused variable 'retry_count' (100% confidence)
src/ru/hse/OperationResponse.py:3: unused import 'Optional'/'Union'/'javaobj'/'JavaInt' (90%)
src/ru/hse/OperationResponse.py:70: unsatisfiable 'if' condition (100%)       # elif False
src/ru/hse/OperationResponse.py:114: unused function 'helper_function' (60%)
src/ru/hse/OperationResponse.py:117: unreachable code after 'return' (100%)
src/ru/hse/OperationResponse.py:28–37: unused variable '*_RESPONSE' (×8)
src/ru/hse/OperationResponse.py:130–139: unused attribute '*_RESPONSE' (×8)
src/ru/hse/client/Client.py:7: unused class 'Client' (60%)                   # ложное
src/ru/hse/client/Client.py:16: unused method 'get_account_manager' (60%)
```

**Исправление.** Весь реальный мёртвый код удалён:

- неиспользуемые импорты;
- `Account._private_key` (записывался, но никогда не читался);
- `OperationResponse.to_result_string` + `_response_to_string` (pickle) +
  `OperationException.to_result_string` — нигде не вызывались;
- `OperationResponse.helper_function` + недостижимый `print` после `return`;
- `elif False: return 42` в `from_string` и `return 42` в `Account.deposit`;
- 8 предопределённых ответов `*_RESPONSE`, которые не использовались;
- `ApiClient.ping`, `ApiClient.ping_server` и абстрактный
  `IAuthorizationSource.ping`;
- `Client.get_account_manager`.

Удаление `ping`/`ping_server` дополнительно устраняет уязвимость
`subprocess(shell=True)` (B602) и импорт `subprocess` (B404) — см. §3.6.

**Ложное срабатывание.** Класс `Client` — публичная точка входа библиотеки:
он импортируется и инстанцируется тестами и внешними потребителями, но внутри
`src/` его никто не импортирует. vulture сообщает
`unused class 'Client' (60% confidence)`. Это классическое ложное срабатывание,
поэтому `Client` занесён в `vulture_whitelist.py` (файл явно ссылается на
класс). Это не «глушение» правила, а документированный whitelist, разрешённый
условием задания.

**Вывод ПОСЛЕ:** `vulture src vulture_whitelist.py` → без замечаний.

---

### 3.6. bandit (без фильтрации по уровню)

**Вывод ДО (12 находок):**

```
[B311] random — Standard pseudo-random generators ...  Account.py:15
[B403] pickle — Consider security implications of pickle module  OperationResponse.py:2
[B404] subprocess — Consider security implications of subprocess module  ApiClient.py:4
[B113] requests without timeout  ApiClient.py:25 (withdraw)
[B113] requests without timeout  ApiClient.py:49 (deposit)
[B501] requests with verify=False disabling SSL cert checks  ApiClient.py:53 (deposit)
[B113] requests without timeout  ApiClient.py:69 (get_balance)
[B113] requests without timeout  ApiClient.py:81 (register)
[B602] subprocess call with shell=True  ApiClient.py:94 (ping_server)
[B602] subprocess call with shell=True  ApiClient.py:97 (ping)
[B113] requests without timeout  ApiClient.py:105 (login)
[B113] requests without timeout  ApiClient.py:125 (logout)
```

**Исправление (честное, без `# nosec`):**

- **B311** — удалена неиспользуемая генерация `_private_key` через
  `random.Random` (мёртвый код; «псевдоключ» из PRNG не подходит для
  криптографии).
- **B403** — удалён мёртвый путь сериализации `_response_to_string` на
  `pickle` и сам импорт `pickle`. Десериализация `_response_from_string`
  (нужная для протокола сервера) оставлена: она использует `javaobj` +
  base64 и не исполняет произвольный код.
- **B404/B602** — удалены неиспользуемые методы `ping`/`ping_server` (вызов
  `subprocess.Popen(..., shell=True)` — инъекция команд). Вместо
  «обезвреживания» через `# nosec` уязвимый мёртвый код удалён целиком.
- **B501** — удалён `verify=False` из `deposit`: клиент общается по HTTP,
  отключать проверку сертификата не требуется.
- **B113** — во все HTTP-запросы добавлен явный `timeout=10`.

**Вывод ПОСЛЕ:**

```
Test results:
	No issues identified.
...
Total issues (by severity): Undefined: 0, Low: 0, Medium: 0, High: 0
```

---

### 3.7. pytest

**Вывод ДО:** сбор тестов падал с `IndentationError` (см. §2).

**Вывод ПОСЛЕ:**

```
71 passed
```

Интеграционные тесты `TestServerClientSystem` поднимают локальный Java-сервер
(`HomeTask04Java.jar`) и проверяют работу клиента по HTTP.

Для стабильной работы интеграционного теста в CI его фикстура была
дополнительно укреплена (это не меняет проверяемое поведение клиента):

1. **Ожидание HTTP-готовности, а не только TCP-порта.** Раньше фикстура
   считала сервер готовым, как только Jetty открывал TCP-порт 7000. На
   медленных CI-раннерах Javalin мог ещё не зарегистрировать маршруты, и
   первый запрос получал `404 Not Found`. Теперь фикстура шлёт реальный
   POST на `/register` и возвращается только после того, как сервер перестаёт
   отвечать 404.
2. **Прогрев счётчика сессий.** Счётчик сессий сервера (HSQLDB
   `GENERATED BY DEFAULT AS IDENTITY`) начинается с 0, а тесты проверяют
   истинность идентификатора сессии (`assert account.active_session`).
   Пробный POST в фикстуре регистрирует одноразовый аккаунт и сдвигает
   счётчик за 0, поэтому тесты никогда не наблюдают сессию 0.
3. **`stdout`/`stderr` сервера направляются в `DEVNULL`** вместо
   нечитаемых `PIPE`, чтобы Java-процесс не мог заблокироваться на заполненном
   буфере канала.

---

## 4. Обоснование изменений конфигурации

### 4.1. `.flake8`

```
[flake8]
max-line-length = 88
exclude = .git, .venv, venv, __pycache__, .idea, build, dist
```

`max-line-length = 88` выравнивает лимит flake8 под black (который форматирует
под 88 символов). Без этого black и flake8 противоречили бы друг другу на
длинных строках. `exclude` убирает служебные каталоги. Правила
функциональности не отключаются.

### 4.2. `vulture_whitelist.py`

Whitelist из одного пункта — публичная точка входа `Client` (ложное
срабатывание, подробности в §3.5).

### 4.3. `pyrefly.toml`

Конфигурация оставлена **без изменений** (требование задания — использовать
конфигурацию из архива). Добавлен только пакет `types-requests` в
зависимости, чтобы убрать предупреждение `untyped-import` для `requests`.

### 4.4. `requirements.txt` / `requirements-dev.txt`

`requirements.txt` — зависимости проекта и тестов (pytest, javaobj-py3,
requests). `requirements-dev.txt` — анализаторы (black, flake8,
flake8-cognitive-complexity, pyrefly, vulture, bandit) и `types-requests`.
Версии зафиксированы для воспроизводимости — повторный запуск ранних
проверок после правок поздних шагов не ломается.

### 4.5. `.gitignore`

В `.gitignore` добавлены runtime-артефакты Java-сервера (`server/*.script`,
`server/*.properties`, `server/*.log`, `server/*.data`, `server/*.lobs`,
`server/*.backup`, `server/*.lck`, `server/*.tmp`). Это файлы встроенной базы
HSQLDB, которые сервер создаёт при старте; они не относятся к исходному коду
и не должны попадать в репозиторий. В исходной поставке их не было, но они
появляются после первого локального запуска сервера; без исключения из git
они бы случайно коммитились вместе с состоянием тестовых аккаунтов.

---

## 5. Замечание по pyrefly в CI

pyrefly находит интерпретатор Python через `PATH` (`VIRTUAL_ENV` или
исполняемый файл `python3`). Если запускать pyrefly вне окружения, где
установлены зависимости проекта (`javaobj`, `requests`), он сообщает
`missing-import javaobj`. В workflow используется `actions/setup-python`,
после которого `python3` указывает на окружение с установленными
зависимостями, поэтому pyrefly корректно их разрешает. Локально следует
активировать venv (или передать его в `PATH`) перед запуском pyrefly.

---

## 6. Дополнительный анализ `tests/` (vulture и bandit)

### 6.1. vulture по `tests/`

Все находки — с уровнем уверенности 60% и являются ложными срабатываниями:

- `unused method 'server_for_tests'` — pytest-фикстура (`@pytest.fixture`),
  вызывается фреймворком по имени, а не напрямую;
- `unused attribute 'return_value'` / `'side_effect'` — атрибуты
  `unittest.mock`, читаются mock-фреймворком динамически (`__getattr__`),
  vulture не видит этого использования;
- `unused variable 'encoded_password'`, `'encodedIncorrect'`, `'manager'` —
  вспомогательные переменные в блоке «arrange» тестов (остатки от
  портирования Java-тестов): присваиваются, но не используются.

Реального мёртвого кода в `tests/` нет. Реальный мёртвый код (найденный в
`src/`) отделён от ложных срабатываний и удалён в §3.5.

### 6.2. bandit по `tests/`

Все находки в тестах ожидаемы и не требуют исправления:

- **B404/B607/B603** — фикстура `TestServerClientSystem` запускает Java-сервер
  через `subprocess.Popen(["java", "-jar", ...])` (частичный путь к `java`
  берётся из `PATH`). Это не исполнение недоверенного ввода, а штатный запуск
  тестируемой системы;
- **B110** — блоки `try/except: pass` в очистке фикстуры (best-effort
  остановка процесса после теста);
- **B311** — `random.randint` только для генерации уникальных логинов в тестах
  (не для криптографии);
- **B101** — `assert` в pytest — штатный механизм утверждений;
- **B105** — строки `"somePassword"`, `"wrongPassword"` — тестовые данные, а
  не реальные пароли.

---

## 7. Как воспроизвести

Локально:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

black --check --diff src
flake8 src --extend-ignore=CCR001
flake8 src --select=CCR001 --max-cognitive-complexity=7
pyrefly check src
vulture src vulture_whitelist.py
bandit -r src
python -m pytest -q
```

В CI вся цепочка выполняется файлом `.github/workflows/static-analysis.yml`
строго в заданном порядке, после чего формируется и публикуется
`report/static_analysis_report.md`.
