# Локальная разработка

Как развернуть проект с нуля на Windows (PowerShell) и что уже настроено в текущем окружении.

## 1. Требования

| Инструмент | Версия / примечание |
|------------|---------------------|
| Python | 3.12+ (в текущем окружении установлен **3.13.18**, venv в `moba-universe-backend-fastapi\.venv`) |
| PostgreSQL | 16 (служба Windows `postgresql-x64-16`; установлен через `winget`) |
| Node.js + npm | Node v24.x (в текущем окружении v24.22.1); `npm i` во фронтенде уже выполнен |
| Playwright Chromium | нужен для `npm run build` (пререндер, favicons): `npx playwright install chromium` |
| ОС / shell | Windows 10/11; команды ниже — PowerShell, из Git Bash тоже работают (активировать venv через `.venv/Scripts/python.exe`) |

## 2. Текущее локальное окружение

- PostgreSQL запущен как служба `postgresql-x64-16`.
- Создана роль и БД: пользователь `moba`, пароль `moba`, база `mobauniverse` на `127.0.0.1:5432`.
- `moba-universe-backend-fastapi\.env` (в `.gitignore`) уже содержит:

```dotenv
DATABASE_URL=postgresql+psycopg://moba:moba@127.0.0.1:5432/mobauniverse
JWT_SECRET=<случайная строка>
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SITE_URL=http://localhost:5173
ADMIN_PASSWORD=admin12345
FIRST_PASSWORD=<случайный пароль для First>
# EXPOSE_API_DOCS=true  # /docs и /openapi.json
```

- Миграции применены (`alembic upgrade head`), выполнен `scripts/seed.py`, затем `scripts/seed_demo.py`:
  - 10 категорий гайдов (9 базовых + `items`);
  - 10 демо-статей (`published`, ru+en);
  - пользователи: `admin@mobauniverse.com` (admin), `first@mobauniverse.com` (user, в текущей БД id 21), `demo1@example.com` … `demo9@example.com` (user, id 24–32).
- В каталоге backend создан `.venv` с зависимостями из `requirements.txt` и `requirements-dev.txt`.
- Во фронтенде `node_modules` установлен (`npm i`).

## 3. Развёртывание с нуля

### 3.1 PostgreSQL

Если PostgreSQL ещё не установлен:

```powershell
winget install -e --id PostgreSQL.PostgreSQL.16
```

Создать роль и БД (через `psql -U postgres`):

```sql
CREATE ROLE moba LOGIN PASSWORD 'moba';
CREATE DATABASE mobauniverse OWNER moba;
```

Проверка: `psql -h 127.0.0.1 -U moba -d mobauniverse -c "select 1"` (пароль `moba`).

### 3.2 Backend

```powershell
cd D:\Projects\moba-universe-backend-fastapi
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt   # pytest + httpx (нужно для тестов)
```

Создать `.env` в корне backend (см. раздел 2). `JWT_SECRET` обязателен — можно сгенерировать:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Применить миграции и базовый seed:

```powershell
alembic upgrade head
python scripts\seed.py            # admin, First, 9 категорий (пароли из .env)
python scripts\seed_demo.py       # ТОЛЬКО локально: 10 статей + 9 демо-игроков
```

Запуск API:

```powershell
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Проверка: `http://127.0.0.1:8000/health` → `{"status":"ok"}`; `http://127.0.0.1:8000/api/evergreen/articles?paginated=true` → 10 статей (с демо-данными). Для Swagger временно раскомментируйте `EXPOSE_API_DOCS=true` в `.env` и откройте `http://127.0.0.1:8000/docs`.

### 3.3 Frontend

```powershell
cd D:\Projects\moba-universe-frontend
npm i
npm run dev
```

Открыть `http://localhost:5173` — Vite проксирует `/api`, `/health`, `/sitemap.xml`, `/robots.txt`, `/feed.xml` на `http://127.0.0.1:8000` (переопределяется переменной `PRERENDER_API_URL`, но только на loopback-хост `localhost`/`127.0.0.1`/`::1`; нелокальное значение игнорируется с предупреждением). Корень `/` редиректит на `/ru` или `/en` по сохранённому языку.

## 4. Полезные локальные сценарии

### 4.1 Демо-данные: добавить / обновить / удалить

```powershell
cd D:\Projects\moba-universe-backend-fastapi
.\.venv\Scripts\Activate.ps1
python scripts\seed_demo.py           # создать или обновить (идемпотентно)
python scripts\seed_demo.py --purge   # удалить только демо-статьи, демо-игроков и категорию items
```

Принципы:
- Скрипт работает **только с локальной БД**: `_assert_local_database()` проверяет хост в `DATABASE_URL` (`localhost`, `127.0.0.1`, `::1`), иначе завершается с ошибкой «Refusing to seed demo data…». Так демо-данные не попадут в production, даже если скрипт запустить по ошибке.
- `seed_demo.py` не вызывается ни из `seed.py`, ни из `reset_db.py`, ни из миграций, ни из `Dockerfile`/`docker-compose.yml`.
- Для запуска нужен базовый `scripts/seed.py` (ищет admin по `admin@mobauniverse.com`, иначе первого администратора).
- `--purge` не трогает статьи/пользователей, созданных вручную.

Проверить результат в API:
- `GET /api/evergreen/categories` — 10 категорий (последняя `items`);
- `GET /api/evergreen/articles?paginated=true&page_size=50` — `total: 10`;
- `GET /api/users` — `total: 10` (First + 9 демо-игроков).

### 4.2 Тестовые аккаунты

| Аккаунт | Email | Пароль | Роль | Примечание |
|---------|-------|--------|------|------------|
| Admin | `admin@mobauniverse.com` | `admin12345` | admin | создаётся `scripts/seed.py` из `ADMIN_PASSWORD` |
| First | `first@mobauniverse.com` | из `FIRST_PASSWORD` в `.env` | user | создаётся `scripts/seed.py` из `FIRST_PASSWORD` |
| Demo 1–9 | `demo1@example.com` … `demo9@example.com` | `demo12345` | user | только `scripts/seed_demo.py` |

Все демо-пользователи сразу подтверждены (`email_verified = true`), их анкеты одобрены и публичны; у `demo8` (Raven) VIP-бейдж на 7 дней. Детали — в [04-database.md](04-database.md).

### 4.3 Письма локально

Если `SMTP_HOST` пуст, `send_email` не подключается к сети, а складывает письма в in-memory `outbox` процесса backend (письма не уходят наружу). Для сценария «подтверждение email / сброс пароля» локально проще всего смотреть письмо в логах/отладке, либо временно установить `email_verified = true` пользователю в БД (демо-пользователи уже подтверждены). В production при реальном SMTP письма уходят через STARTTLS (587) / SSL (465).

Даже если в локальный `.env` случайно скопировать продовые `SMTP_*`/`IMAP_*`, при локальной БД письма не отправляются, а ящик админки считается ненастроенным (см. 4.7).

### 4.4 VIP-бейдж

Каждый разный локализованный путь (`/ru...`, `/en...`), посещённый авторизованным пользователем (не в режиме пререндера), увеличивает `nav_count`; на 10-м переходе — `vip_until = max(now, vip_until) + 24 ч`. Удобно проверять в личном кабинете/каталоге: у Raven VIP уже активен.

### 4.5 Заявки на контакты

С демо-пользователями: войдите под `demo1@example.com` / `demo12345`, откройте `/ru/user/<id demo4>` → «Запросить контакты»; войдите под `demo4@example.com` → в кабинете вкладка входящих заявок → «Принять»; снова под `demo1` откройте анкету `demo4` — непубличный Telegram станет виден. Заявки/удаление чистятся через 30 дней.

### 4.6 Квизы

В БД уже 100 MLBB-квизов (`/ru/tests/mlbb/<slug>`). Для проверки результата: `/ru/tests/mlbb/roam-basics/play`; авторизованным сохраняется результат, который виден в анкете при `show_quiz_results = true`.

### 4.7 Изоляция локальной копии от production

Локальный запуск не должен воздействовать на реальный сайт (`https://mobauniverse.com`) и его пользователей. Что уже гарантируется кодом:

| Что | Как защищено |
|-----|---------------|
| **Cookie-баннер** | `accept()`/`reject()` в `CookieConsentContext` только пишут `cookie_consent` в `localStorage`. Сетевых вызовов и серверных эндпоинтов согласия нет вообще; кнопки — `type="button"`. Тест `src/contexts/CookieConsentContext.test.tsx` проверяет, что клик не вызывает `fetch`/XHR/`sendBeacon` |
| **Все запросы фронтенда** | В `src/` все вызовы API относительные (`/api/...`). Vite dev/preview-прокси принимает только loopback-цель; `PRERENDER_API_URL` на нелокальный хост игнорируется с предупреждением и заменяется на `http://127.0.0.1:8000`. Так регистрация/логин/визиты/правки из локального UI физически не уходят в прод-API |
| **Пререндер** | `scripts/prerender.mjs` делает только GET-запросы к локальному API, отключает запись визитов (`window.__PRERENDER__ = true`) и отказывается работать (exit 1), если `PRERENDER_API_URL` не loopback |
| **Запись визитов (`/api/me/visits`)** | Уходит только при наличии access-токена и только на относительный `/api/...` (то есть на локальный backend). В пререндере отключена |
| **Регистрация/авторизация/статьи** | Идут в БД из `DATABASE_URL`. Если хост БД не локальный, backend **не стартует** вне Docker (`RuntimeError: Refusing to use non-local database host …`). Случайно подставленный продовый `DATABASE_URL` не даст локальной копии писать в прод-БД |
| **Письма (регистрация, сброс пароля, почтовый ящик)** | При локальной БД SMTP и IMAP принудительно выключены, письма остаются в in-memory `outbox`, ящик админки — `configured: false`. Осознанный override — `ALLOW_LOCAL_SMTP=1` |
| **IndexNow (пинг Яндекса)** | При локальной БД или неявном `SITE_URL` пинг не отправляется — локальная публикация статьи не сообщает поисковику о прод-URL |
| **Демо-данные** | `scripts/seed_demo.py` отказывается работать с нелокальной БД (`_assert_local_database`), не подключён к миграциям/`Dockerfile`/compose |
| **Статика `index.html`** | RSS-ссылка относительная (`/feed.xml`), остальные абсолютные URL в статическом HTML — только `og:image`/`twitter:image` (метаданные, ничего не отправляют) и Google Fonts. `canonical`/`og:url` в dev строятся от `window.location.origin` |

Что остаётся на ответственности разработчика (код не может это запретить):
- не запускать локальные скрипты с явно продовыми кредами (`ALLOW_REMOTE_DB=1`, `ALLOW_LOCAL_SMTP=1`) «по ошибке»;
- секреты в локальном `.env` (например, `JWT_SECRET`) не должны совпадать с продовыми — иначе локально выпущенный токен будет валиден на проде (данные при этом всё равно уйдут только в локальную БД);
- статические `og:image`/Google Fonts в `index.html` — это чтение внешних ресурсов, не запись на прод.

## 5. Сброс базы

```powershell
cd D:\Projects\moba-universe-backend-fastapi
.\.venv\Scripts\Activate.ps1
python scripts\reset_db.py                # DROP all → CREATE → stamp head → seed()
python scripts\seed_demo.py               # снова добавить демо-данные (если нужно)
```

Внимание: `reset_db.py` удаляет все таблицы БД, указанной в `DATABASE_URL`. Не запускайте на рабочей базе. После сброса демо-данные не создаются автоматически.

## 6. Тесты

### Backend (pytest + httpx, реальная PostgreSQL)

```powershell
cd D:\Projects\moba-universe-backend-fastapi
.\.venv\Scripts\Activate.ps1
$env:TEST_DATABASE_URL = "postgresql+psycopg://moba:moba@127.0.0.1:5432/mobauniverse"
pytest
```

- Если `TEST_DATABASE_URL` не задан, берётся `DATABASE_URL` (или `DATABASE_URL_TEST`).
- Тесты работают в отдельной схеме `pytest` (создаётся и очищается фикстурами) и не задевают публичную схему `public` — демо-данные остаются на месте.
- SQLite не поддерживается.
- Покрытие: auth, статьи, профили/контакты/VIP, квизы, страницы, SEO, HTML-санитайзер, медиа (см. 02-backend.md, раздел 7).

### Frontend (Vitest)

```powershell
cd D:\Projects\moba-universe-frontend
npm test            # разовый прогон
npm run test:watch  # watch-режим
```

## 7. Сборка фронтенда локально

```powershell
cd D:\Projects\moba-universe-frontend
npx playwright install chromium      # один раз
# backend должен быть запущен на 127.0.0.1:8000
npm run build
```

- `npm run build` = `generate:favicons` → `promo:covers` → `tsc -b` → `vite build` → `prerender` (Playwright + preview-сервер).
- Если API не запущен, пререндер упадёт (для сборки без пререндера: `npm run build:app` или `SKIP_PRERENDER=1`).
- Проверка прод-сборки локально: `npm run preview` → `http://127.0.0.1:4173` (нужен запущенный backend на :8000).
- Переменные пререндера: `PRERENDER_API_URL` (только loopback-хост, иначе скрипт выходит с ошибкой), `PRERENDER_ORIGIN`, `PRERENDER_PUBLIC_ORIGIN`/`SITE_URL`, `SKIP_PRERENDER`, `PRERENDER_TIMEOUT_MS` (см. 05-frontend.md, раздел 8).

## 8. Troubleshooting

| Симптом | Причина / решение |
|---------|-------------------|
| Backend не стартует с ошибкой про `JWT_SECRET` | В `.env` не задан `JWT_SECRET` (поле обязательное) |
| `sqlalchemy.exc.OperationalError: connection refused` | Не запущена служба PostgreSQL: `Start-Service postgresql-x64-16` |
| `password authentication failed for user "moba"` | Пароль/роль в `DATABASE_URL` не совпадает с БД (см. 3.1) |
| `alembic upgrade head` падает | БД недоступна или нет прав; проверьте `DATABASE_URL` и логин `psql` |
| `seed_demo.py` пишет `Refusing to seed demo data` | В `DATABASE_URL` не локальный хост — это защита; укажите `localhost/127.0.0.1` |
| Backend не стартует: `Refusing to use non-local database host …` | Это remote-DB guard: в `DATABASE_URL` не локальный хост (`DATABASE_URL` должен указывать на `localhost`/`127.0.0.1`/`::1`). Не обходите флагом `ALLOW_REMOTE_DB=1`, если не уверены, что это не прод |
| В логе Vite `[vite] Ignoring PRERENDER_API_URL=…` | `PRERENDER_API_URL` указывает не на loopback — прокси остаётся на `http://127.0.0.1:8000` (защита от отправки локальных запросов на прод) |
| `prerender` пишет `PRERENDER_API_URL must be a loopback address` | То же для сборки: укажите `http://127.0.0.1:8000` |
| В логе `SMTP is not configured; kept a message for …` при заполненном `SMTP_HOST` | Локальная БД → SMTP/IMAP принудительно выключены; для осознанного теста с реальным SMTP задайте `ALLOW_LOCAL_SMTP=1` |
| `seed_demo.py` пишет `Admin user not found` | Сначала выполните `python scripts\seed.py` |
| `seed.py` пропустил First | `FIRST_PASSWORD` не задан в окружении/.env — встроенный пароль не используется |
| 401/403 на фронтенде после входа | Access-токен 30 мин; фронтенд сам обновляет через `/api/auth/refresh`. Если `token_version` увеличился (logout/reset) — нужно войти заново |
| 429 при регистрации | 1 регистрация с IP в день (МСК); ждать до полуночи или использовать другой IP/очистить `registration_slots` |
| 429 `Too many login attempts` | >5 неудач на email или >30 на IP за 15 минут; подождите 15 минут или очистите `login_attempts` |
| Письмо не пришло локально | SMTP не настроен — письмо в in-memory outbox (см. 4.3) |
| `npm run dev` ругается на `sync-from-vue.mjs` | Скрипт синхронизации с соседним `moba-universe-fe-old` необязателен; при отсутствии каталога он ничего не делает и не ломает запуск |
| `prerender` падает: `No API reachable` | Запустите backend на `127.0.0.1:8000` или задайте loopback-`PRERENDER_API_URL`; для сборки без пререндера — `npm run build:app` |
| Playwright не устанавливается/не стартует | `npx playwright install chromium` (при необходимости `--with-deps` на Linux) |
| Картинки статей/обложки не находятся | Исходники должны лежать в `public/images/<stem>.(png\|jpg\|webp)`; `npm run promo:covers` создаст `thumbs/` и `promo/{mobile,tablet,desktop}/` из них |
| `npm run build` не находит `favicon*.png` | `generate:favicons` запускается первым в цепочке `build`; нужен установленный Chromium (Playwright) |
| Порт 8000/5173 занят | Завершите старый процесс (`Get-NetTCPConnection -LocalPort 8000`) или используйте другой порт для frontend и обновите `CORS_ORIGINS` |
