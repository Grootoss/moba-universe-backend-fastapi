# Moba Universe — Backend

REST API для [mobauniverse.com](https://mobauniverse.com). Фронтенд находится в отдельном репозитории `moba-universe-frontend` и работает на React / TypeScript / Vite.

## О проекте

Backend обслуживает публичный сайт и админку:

- **Гайды:** двуязычные evergreen-статьи, категории, поиск, пагинация, связанные материалы и управление публикациями.
- **Tests — игровые тесты / квизы:** каталог тестов по MOBA-играм и ролям, вопросы, проверка ответов, результаты и управление тестами через админку.
- **Авторизация:** регистрация, подтверждение email, вход, JWT access/refresh, выход и восстановление пароля.
- **Профили:** личный кабинет, модерация, игры и ранги, роли, регион, поиск пати, контакты и публичный каталог игроков.
- **Дополнительные возможности:** заявки на контакты, сохранение результатов квизов, VIP-статус за переходы по сайту, страница «О сайте», почтовый ящик админки.
- **SEO:** динамические `robots.txt`, `sitemap.xml`, `feed.xml`, HTML для краулеров и уведомления IndexNow.

Статьи, квизы, пользователи и настройки профилей хранятся в PostgreSQL. Контент управляется через admin API; изменение записей не требует правки исходников backend.

## Технологии и устройство

- **Python 3.13**, **FastAPI**, **Pydantic / pydantic-settings**.
- **SQLAlchemy 2**, **PostgreSQL 16**, **Alembic**.
- **JWT / PyJWT**, **bcrypt**, роли `user` / `moderator` / `admin`.
- **pytest**, **httpx**, FastAPI **TestClient** для автотестов.
- **Docker** и **Docker Compose** для запуска API.

Точка входа — [`main.py`](main.py), приложение — `main:app`. Модели, настройки, зависимости, бизнес-логика и роутеры находятся в `app/`. Схема БД изменяется миграциями Alembic, а начальное и демонстрационное наполнение выполняется отдельными скриптами.

Пароли хэшируются; access- и refresh-токены проверяются отдельно. `token_version` позволяет отозвать выданные сессии. Регистрация и вход ограничены по частоте запросов. Текст профилей проходит модерацию; публичный каталог исключает staff-аккаунты.

## Основные API

| Область | Адреса | Назначение |
|---------|--------|------------|
| Состояние сервиса | `/health` | Проверка доступности API |
| Auth | `/api/auth/*` | Регистрация, email, JWT, пароль, текущий пользователь |
| Гайды | `/api/evergreen/articles/*` | Список, поиск, карточка статьи, связанные статьи |
| Категории | `/api/evergreen/categories` | Справочник категорий гайдов |
| Tests / квизы | `/api/quizzes/*` | Каталог, превью, вопросы, отправка ответов |
| Профили | `/api/me/*`, `/api/profile/options` | Кабинет, игры, ранги, настройки, контакты, VIP |
| Пользователи | `/api/users/*` | Публичный каталог, профиль, заявки на контакты |
| Страницы | `/api/pages/about` | Содержимое страницы «О сайте» |
| Admin | `/api/admin/*` | Статьи, категории, квизы, профили, страницы, почта |
| SEO | `/robots.txt`, `/sitemap.xml`, `/feed.xml`, `/seo/page/*` | SEO-файлы и HTML для краулеров |

### Раздел сайта Tests

**Tests на сайте и папка `tests/` в backend — разные вещи.** Раздел сайта содержит игровые квизы, а папка содержит pytest-автотесты приложения.

- На фронтенде каталог открывается по `/ru/tests` и `/en/tests`, страницы тестов — по `/ru/tests/{game}/{slug}` и `/en/tests/{game}/{slug}`.
- `GET /api/quizzes` возвращает опубликованные тесты с фильтрами по игре и роли.
- `GET /api/quizzes/{slug}/preview` возвращает описание и SEO-текст без вопросов.
- `GET /api/quizzes/{slug}` возвращает вопросы и варианты ответа, но не раскрывает правильные ответы.
- `POST /api/quizzes/{slug}/submit` проверяет выбранные варианты и возвращает баллы, результат и разбор ответов. Поддерживаются вопросы с одним или несколькими правильными вариантами.
- Результаты авторизованного игрока могут сохраняться и отображаться в профиле с учётом настроек приватности.
- Admin API `/api/admin/quizzes/*` позволяет создавать, редактировать и удалять квизы с переводами RU / EN.

Миграции создают начальный набор из **100 MLBB-квизов**, по 20 на каждую из пяти ролей. Для их появления нужен `alembic upgrade head`, а не `seed_demo.py`.

## Папки и файлы

### Исходники

| Папка | Назначение |
|-------|------------|
| [`app/`](app/) | Основное приложение: ORM-модели, схемы запросов и ответов, настройки, БД, JWT, почта, ограничения запросов, SEO и другая прикладная логика |
| [`app/routers/`](app/routers/) | HTTP-роутеры по областям: auth, статьи, категории, профили, квизы, страницы, admin, mailbox, SEO |
| [`app/data/`](app/data/) | Подготовленные JSON-данные MLBB-квизов и их SEO-тексты; используются при наполнении БД |
| [`alembic/`](alembic/) | Настройки выполнения миграций и история изменений схемы / начальных данных |
| [`alembic/versions/`](alembic/versions/) | Отдельные миграции с `upgrade()` / `downgrade()`; автогенерацию нужно проверять вручную |
| [`content/`](content/) | Данные для seed-скриптов: базовые категории, локальные демо-статьи и демо-игроки. Это не действующее хранилище статей сайта |
| [`scripts/`](scripts/) | Разовые / служебные команды: наполнение, демо-данные, смена пароля, сброс БД и подготовка данных квизов |
| [`tests/`](tests/) | pytest-автотесты backend, фикстуры и вспомогательные функции; не игровой раздел Tests |
| [`docs/`](docs/) | Подробная документация: архитектура, API, БД, frontend, локальная разработка и деплой. Для работы приложения не нужна |

### Создаваемые инструментами папки

| Папка | Назначение |
|-------|------------|
| `.venv/` | Локальное виртуальное окружение Python с установленными зависимостями; не редактируется как исходный код |
| `__pycache__/` внутри разных папок | Скомпилированный Python-кэш; создаётся автоматически |
| `.pytest_cache/` | Служебный кэш pytest, например сведения о предыдущем запуске |
| `.pgdata/`, если существует | Данные PostgreSQL при настройке хранения в каталоге проекта. Это не кэш: удаление может уничтожить БД. Инструкция ниже использует Docker volume вместо этой папки |
| `.git/` | История и служебные данные Git; вручную не редактируются |

| Файл | Назначение |
|------|------------|
| [`main.py`](main.py) | Создание FastAPI-приложения, middleware, `/health`, подключение роутеров |
| [`app/config.py`](app/config.py) | Настройки из переменных окружения и `.env` |
| [`Dockerfile`](Dockerfile) | Сборка образа API; при запуске применяет миграции и запускает Uvicorn |
| [`docker-compose.yml`](docker-compose.yml) | Запуск контейнера backend; **сервис PostgreSQL в текущем файле отсутствует** |
| [`alembic.ini`](alembic.ini) | Конфигурация Alembic |
| [`requirements.txt`](requirements.txt) | Зависимости приложения с зафиксированными версиями |
| [`requirements-dev.txt`](requirements-dev.txt) | Дополнительные зависимости для автотестов |
| [`pytest.ini`](pytest.ini) | Настройки запуска pytest |
| `.env` | Локальные настройки и секреты; отсутствует в Git, создаётся после скачивания репозитория |

### Скрипты

| Скрипт | Назначение |
|--------|------------|
| `scripts/seed.py` | Создаёт First, admin и девять базовых категорий; статьи не добавляет. При повторном запуске обновляет seed-профиль и использует существующие категории; удаляет старый демо-аккаунт `player2`, если он существует |
| `scripts/seed_demo.py` | Только локально: создаёт / обновляет 10 опубликованных двуязычных статей, десятую категорию `items` и 9 демо-игроков. `--purge` удаляет именно этот набор демо-данных |
| `scripts/set_password.py` | Меняет пароль указанного пользователя и отзывает его старые JWT-сессии |
| `scripts/reset_db.py` | **Удаляет все таблицы**, создаёт схему заново, отмечает миграции как применённые и запускает базовый seed. Не заменяет обычное развёртывание через Alembic и не добавляет набор квизов / демо-статей |
| `scripts/build_mlbb_quizzes.py` | Подготавливает JSON-данные MLBB-квизов из исходных материалов |
| `scripts/build_quiz_seo.py` | Подготавливает SEO-тексты квизов |
| `scripts/replace_staff_profiles.py` | Ручной служебный скрипт замены staff-профилей; не нужен для обычного запуска |

## Демо-запуск после скачивания с GitHub

Ниже — последовательность для **Windows / PowerShell и Docker Desktop с Linux containers**. PostgreSQL и API работают в Docker, локальный Python используется один раз для миграций / наполнения и затем для автотестов. Установка PostgreSQL как службы Windows не нужна.

Это локальное окружение, не инструкция для production. Отдельного флага `DEMO_MODE` в коде нет: «демо-режим» означает отдельную локальную БД, наполненную тестовыми данными.

### 1. Требования и репозитории

Установите Git, Python 3.13, Docker Desktop с Docker Compose и Node.js 24 с npm. Запустите Docker Desktop и убедитесь, что команды работают:

```powershell
python --version
docker --version
docker compose version
node --version
npm --version
```

Скачайте backend и frontend из GitHub в соседние каталоги. При использовании Git скопируйте настоящий адрес каждого репозитория из **Code → HTTPS**; значения в кавычках ниже нужно заменить:

```powershell
git clone "<URL backend из GitHub>" moba-universe-backend-fastapi
git clone "<URL frontend из GitHub>" moba-universe-frontend
cd moba-universe-backend-fastapi
```

При скачивании ZIP распакуйте проекты и переименуйте каталоги так же. Все следующие команды backend выполняются из его корня, рядом с `main.py` и `docker-compose.yml`.

### 2. Подготовить Python и `.env`

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Последняя команда выдаёт новый `JWT_SECRET`. Создайте `.env` в корне backend:

```dotenv
DATABASE_URL=postgresql+psycopg://moba:demo-db-password@host.docker.internal:55432/mobauniverse
JWT_SECRET=<вставьте сгенерированную строку>
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SITE_URL=http://localhost:5173
ADMIN_PASSWORD=local-admin-12345
FIRST_PASSWORD=local-first-12345
ADMIN_ALLOW_IPS=
EXPOSE_API_DOCS=true
SMTP_HOST=
IMAP_HOST=
```

Пароли здесь — **примеры только для локального демо**. Можно заменить их своими; пароль БД в `DATABASE_URL` должен совпадать с `POSTGRES_PASSWORD` в следующем шаге. Не копируйте production `.env`, не коммитьте файл и не перезаписывайте существующий `.env` без проверки.

Для локального демо не добавляйте реальные SMTP / IMAP-параметры, production `SITE_URL` и флаги обхода защит. `EXPOSE_API_DOCS=true` включает Swagger для разработки; на production его не задают.

### 3. Запустить PostgreSQL в Docker

Порт **55432** выбран, чтобы не конфликтовать с PostgreSQL, уже установленным на стандартном порту 5432.

```powershell
docker volume create moba-universe-demo-pgdata

docker run -d --name moba-universe-demo-db --restart unless-stopped `
  -e POSTGRES_DB=mobauniverse `
  -e POSTGRES_USER=moba `
  -e POSTGRES_PASSWORD=demo-db-password `
  -p 127.0.0.1:55432:5432 `
  --mount type=volume,source=moba-universe-demo-pgdata,target=/var/lib/postgresql/data `
  postgres:16

docker exec moba-universe-demo-db pg_isready -U moba -d mobauniverse
```

Дождитесь ответа `accepting connections`; при необходимости повторите только проверку `pg_isready`. Создание контейнера выполняется один раз. Если контейнер с таким именем уже существует, проверьте его через `docker ps -a` и используйте `docker start`, а не создавайте заново.

Данные сохраняются в volume `moba-universe-demo-pgdata`. Остановка контейнера не удаляет БД. Изменение `POSTGRES_PASSWORD` в команде не меняет пароль уже инициализированной БД в существующем volume.

### 4. Применить миграции и наполнить демо-БД

Для Python на Windows адрес БД — `127.0.0.1:55432`. Временно переопределите `DATABASE_URL` только в текущем PowerShell:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://moba:demo-db-password@127.0.0.1:55432/mobauniverse"

.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts/seed.py
.\.venv\Scripts\python.exe scripts/seed_demo.py

Remove-Item Env:DATABASE_URL
```

Каждая команда должна завершиться без ошибок: миграции — до текущей ревизии, затем `Seed OK` и `Demo seed OK`. При ошибке остановитесь и исправьте причину, прежде чем выполнять следующий шаг. Если в вашей оболочке `DATABASE_URL` был задан заранее, после выполнения восстановите прежнее значение вместо его удаления.

Порядок важен:

1. **Alembic** создаёт таблицы, 100 MLBB-квизов и служебные тестовые аккаунты из миграций.
2. **Базовый seed** создаёт admin, First и 9 категорий.
3. **Demo seed** добавляет 10 статей RU / EN, категорию `items` и 9 демо-игроков.

ID назначаются базой. После миграций First обычно получает **21**, admin — **22**; не считайте, что First всегда имеет ID 1. В каталоге, помимо First и девяти демо-игроков, могут присутствовать публичные резервные аккаунты `tester11`…`tester20` из миграции 010.

`seed_demo.py` специально отказывается работать с хостами `db` / `host.docker.internal`: они не считаются локальными этим скриптом. Поэтому наполнение выполняется Python на Windows через `127.0.0.1`, а не обычным `docker compose exec backend python scripts/seed_demo.py`. Обходить защиту не нужно.

### 5. Запустить backend через Docker Compose

```powershell
docker compose up -d --build
docker compose ps
docker compose logs backend
Invoke-RestMethod http://127.0.0.1:8000/health
```

После старта ожидается `status: ok`. `/health` проверяет сам API, но не соединение с БД: дополнительно откройте список гайдов или квизов из проверок ниже. При первом запуске нужно дождаться сборки и готовности Uvicorn; ошибки подключения к БД смотрите в логах.

Compose читает `DATABASE_URL` из `.env`, поэтому временный PowerShell override из предыдущего шага должен быть убран. **Из контейнера API** PostgreSQL доступен по `host.docker.internal:55432`; `127.0.0.1` внутри этого контейнера означал бы сам контейнер API, а не Windows.

`Dockerfile` повторно выполняет `alembic upgrade head` при каждом запуске контейнера, затем запускает `uvicorn main:app`. Уже применённые миграции повторно не выполняются. Seed-скрипты автоматически не запускаются.

Проверки:

- API: `http://127.0.0.1:8000/health`.
- Swagger при `EXPOSE_API_DOCS=true`: `http://127.0.0.1:8000/docs`.
- Гайды: `http://127.0.0.1:8000/api/evergreen/articles?paginated=true`.
- Игровые тесты: `http://127.0.0.1:8000/api/quizzes?lang=ru`.
- Пользователи: `http://127.0.0.1:8000/api/users`.

### 6. Запустить frontend

Во втором PowerShell, из соседнего репозитория frontend:

```powershell
cd ..\moba-universe-frontend
npm ci
npm run dev
```

`npm ci` нужен при первой установке или изменении зависимостей. Откройте `http://localhost:5173/ru` (английская версия — `/en`). Vite проксирует `/api` и служебные адреса на `http://127.0.0.1:8000`; отдельный публичный адрес API настраивать не нужно.

На сайте должны быть гайды, игровые Tests, публичные профили и работающие вход / кабинет / админка. Обложки раздаёт frontend из `public/images`, а не backend.

| Аккаунт | Email | Пароль |
|---------|-------|--------|
| Admin | `admin@mobauniverse.com` | Значение `ADMIN_PASSWORD` из `.env`; в примере — `local-admin-12345` |
| First | `first@mobauniverse.com` | Значение `FIRST_PASSWORD` из `.env`; в примере — `local-first-12345` |
| Demo 1–9 | `demo1@example.com`…`demo9@example.com` | `demo12345` |

Admin управляет контентом и модерацией; демо-игроки имеют одобренные публичные профили. Регистрация с реальной доставкой письма не входит в это демо: SMTP не настроен, письма сохраняются в локальном in-memory outbox процесса API.

### Следующие запуски

Повторять установку, миграции вручную и seed не нужно. Запустите Docker Desktop, затем из backend:

```powershell
docker start moba-universe-demo-db
docker exec moba-universe-demo-db pg_isready -U moba -d mobauniverse
docker compose up -d
```

После готовности БД и API из frontend достаточно **`npm run dev`**. Если контейнеры уже работают, нужен только запуск frontend. После изменения кода backend используйте `docker compose up -d --build`.

Для остановки:

```powershell
docker compose stop
docker stop moba-universe-demo-db
```

Frontend останавливается `Ctrl+C`. Не удаляйте volume и не используйте `reset_db.py` для обычного перезапуска.

## Автотесты backend (`tests/`)

Тесты проверяют API через FastAPI TestClient, без отдельного запущенного Uvicorn, но с **реальным PostgreSQL**. SQLite не поддерживается. Фикстуры создают отдельную схему **`pytest`**, очищают таблицы перед каждым тестом и удаляют эту схему после прогона; рабочая схема `public` с демо-данными не очищается.

**Не направляйте тесты на production.** Схема `pytest` пересоздаётся с `DROP SCHEMA ... CASCADE`; в выбранной БД она должна быть выделена исключительно для этих автотестов.

Запуск из корня backend, с работающим контейнером демо-БД:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

$env:DATABASE_URL = "postgresql+psycopg://moba:demo-db-password@127.0.0.1:55432/mobauniverse"
$env:TEST_DATABASE_URL = $env:DATABASE_URL

.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest tests/test_auth.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_profiles.py -k first -v

Remove-Item Env:TEST_DATABASE_URL
Remove-Item Env:DATABASE_URL
```

Три команды pytest — варианты: все тесты, только auth или проверки First. Одновременно их не запускают, поскольку они используют одну схему `pytest`. Если переменные уже существовали, восстановите их прежние значения после проверки.

Для тестов переопределяются **обе** переменные: `DATABASE_URL` нужен настройкам импортируемого приложения, а `TEST_DATABASE_URL` — фикстурам. Для тестовой БД выбирается `TEST_DATABASE_URL`, затем `DATABASE_URL_TEST`, затем `DATABASE_URL`.

| Файл | Что проверяет |
|------|---------------|
| `conftest.py` | Подготовка PostgreSQL, изоляция данных, TestClient, фабрики пользователей и статей |
| `support.py` | Вспомогательные функции: письма, регистрация, профили, данные квизов |
| `test_auth.py` | Регистрация, email, вход, JWT, refresh, logout, восстановление пароля, лимиты |
| `test_articles.py` | Выдача / поиск гайдов, языки, пагинация, связанные статьи, ошибки, кэш |
| `test_profiles.py` | First и seed-настройки, кабинет, каталог, модерация, фильтры, контакты, VIP, результаты квизов |
| `test_quizzes.py` | Игровой раздел Tests: вопросы, submit, баллы, приватность, admin CRUD |
| `test_pages.py` | Страница «О сайте», редактирование и валидация контентных блоков |
| `test_seo.py` | SEO-файлы, crawler-HTML и обработка неизвестных адресов |
| `test_html_clean.py` | Очистка HTML и опасных конструкций |
| `test_media.py` | Вычисление миниатюр обложек |

Браузерных E2E-тестов интерфейса в этой папке нет. Фронтенд тестируется отдельно (`npm test` в его репозитории); Playwright-пререндер при frontend-сборке не равнозначен E2E-автотестам.

## Настройки, секреты и production

Полный набор настроек — в [`app/config.py`](app/config.py), подробный деплой — в [`docs/07-deployment.md`](docs/07-deployment.md).

- `DATABASE_URL` — строка подключения к PostgreSQL; окружение имеет приоритет над `.env`.
- `JWT_SECRET` обязателен. Его смена с перезапуском API инвалидирует ранее выданные JWT.
- `ADMIN_PASSWORD` и `FIRST_PASSWORD` используются **только при создании** соответствующих пользователей; изменение `.env` не меняет пароль существующей записи.
- `CORS_ORIGINS` — разрешённые frontend origins через запятую; `SITE_URL` — origin для ссылок и SEO.
- `ADMIN_ALLOW_IPS` — необязательное ограничение доступа к admin API по IP.
- `SMTP_*` / `IMAP_*` — параметры почты; для локального демо их не настраивают.
- API в Compose публикуется только на `127.0.0.1:8000`; на production его обычно проксирует nginx с TLS.

Для смены пароля существующего пользователя используйте `scripts/set_password.py`, передав `EMAIL` и `NEW_PASSWORD` в окружении. Новый пароль должен иметь длину 12–72 символа; скрипт увеличивает `token_version`, отзывая старые сессии. При локальном запуске скрипта подключайтесь к БД через `127.0.0.1`, как при наполнении.

Секреты окружения не хранятся в Git. Пароли демо-игроков и резервных тестовых аккаунтов, наоборот, известны из исходников и не являются production-секретами: перед публичным запуском смените эти пароли или исключите такие аккаунты из публичного использования. `seed_demo.py` на production не запускают.

На Linux адреса Docker / host networking нужно настроить отдельно: приведённая демо-инструкция рассчитана на Docker Desktop Windows. Не используйте флаги обхода локальных защит ради подключения к production из локальной копии.

## Если запуск не удался

| Симптом | Что проверить |
|---------|---------------|
| `docker` не найден или daemon недоступен | Docker Desktop установлен, запущен и использует Linux containers; после установки терминал может потребовать перезапуска |
| Контейнер БД с таким именем уже существует | `docker ps -a`; используйте `docker start moba-universe-demo-db` |
| БД не принимает соединения | `docker logs moba-universe-demo-db`, `pg_isready`, пароль, порт 55432 и состояние volume |
| API не подключается к БД | В `.env` нужен `host.docker.internal:55432`; для Python на Windows — `127.0.0.1:55432`. Проверьте, не остался ли `$env:DATABASE_URL` от seed / pytest |
| Ошибка обязательного `JWT_SECRET` | Замените placeholder в `.env` на сгенерированную строку |
| `seed_demo.py` отказывается работать | Выполняйте его локальным Python с `DATABASE_URL` на `127.0.0.1`; не обходите guard |
| Нет статей или First | Проверьте успешное завершение обоих seed-скриптов и наличие `FIRST_PASSWORD`; миграции сами демо-статьи не создают |
| Нет игровых тестов | Проверьте `alembic upgrade head`; `reset_db.py` отмечает миграции как выполненные без исполнения их наполнения |
| Вход не принимает пароль после изменения `.env` | Seed не меняет пароль существующего admin / First; нужен `scripts/set_password.py` |
| Frontend не получает API | API должен отвечать на `127.0.0.1:8000`, frontend — работать на 5173; при занятом порту проверьте адрес Vite и CORS |
| На frontend не видны обложки | Проверьте `public/images` в репозитории frontend; backend не раздаёт эти файлы |

Подробности — в [`docs/README.md`](docs/README.md) и [`docs/06-local-development.md`](docs/06-local-development.md).
