# Moba Universe — документация проекта

Исчерпывающая документация по сайту **Moba Universe** (mobauniverse.com): backend на FastAPI + PostgreSQL и frontend на React 19 + Vite, а также локальный запуск, тестовые данные и деплой.

## Что входит в проект

| Часть | Каталог | Стек |
|-------|---------|------|
| Backend (REST API) | `D:\Projects\moba-universe-backend-fastapi` | FastAPI 0.139, SQLAlchemy 2, PostgreSQL 16, Alembic, JWT, bcrypt |
| Frontend (SPA) | `D:\Projects\moba-universe-frontend` | React 19, TypeScript, Vite 8, React Router 7, i18next, Playwright (prerender) |
| Документация | `D:\Projects\moba-docs` | этот каталог |

## Быстрый старт (локально)

```powershell
# 1. PostgreSQL должен быть запущен (служба postgresql-x64-16), БД mobauniverse создана

# 2. Backend
cd D:\Projects\moba-universe-backend-fastapi
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python scripts\seed.py          # admin, First, категории
python scripts\seed_demo.py     # ТОЛЬКО локально: 10 статей + 9 тестовых игроков
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# 3. Frontend (во втором терминале)
cd D:\Projects\moba-universe-frontend
npm run dev                     # http://localhost:5173, /api проксируется на :8000
```

Подробнее — в [06-local-development.md](06-local-development.md).

## Локальные тестовые аккаунты

| Аккаунт | Email | Пароль | Роль | Комментарий |
|---------|-------|--------|------|-------------|
| Admin | `admin@mobauniverse.com` | `admin12345` | admin | создаётся `scripts/seed.py` из `ADMIN_PASSWORD` в `.env` |
| First | `first@mobauniverse.com` | из `FIRST_PASSWORD` в `.env` | user | создаётся `scripts/seed.py` из `FIRST_PASSWORD` |
| Demo 1–9 | `demo1@example.com` … `demo9@example.com` | `demo12345` | user | только `scripts/seed_demo.py` (локально) |

Демо-пользователи: `shadowfox`, `lunawave`, `ironpanda`, `zephyr`, `mirage`, `kraken`, `nova`, `raven`, `tundra` (подробности в [04-database.md](04-database.md)).

## Навигация по документации

1. [01-overview.md](01-overview.md) — продукт, возможности, стек, архитектура, роли и ключевые сценарии.
2. [02-backend.md](02-backend.md) — устройство backend: модули, конфигурация, auth, профили, статьи, квизы, SEO, почта, скрипты, тесты.
3. [03-api.md](03-api.md) — полный справочник HTTP API (все эндпоинты, параметры, тела запросов, ответы, ошибки).
4. [04-database.md](04-database.md) — схема БД, таблицы, связи, миграции, seed и демо-данные.
5. [05-frontend.md](05-frontend.md) — устройство SPA: роутинг, страницы, компоненты, API-слой, SEO/prerender, сборка, ассеты.
6. [06-local-development.md](06-local-development.md) — локальный запуск с нуля, демо-данные, тесты, сборка, troubleshooting.
7. [07-deployment.md](07-deployment.md) — production-деплой: Docker backend, nginx, TLS, prerender, чек-лист.

## Ключевые особенности

- **Два языка (ru/en)** во всём: URL `/ru/...` и `/en/...`, переводы статей и квизов в БД, i18next на фронтенде.
- **Гайды (evergreen)** — двуязычные статьи с категориями (в UI — «теги»), обложками и SEO-разметкой.
- **Тесты (квизы)** — каталог тестов по MLBB-ролям, прохождение с проверкой ответов и сохранением результата.
- **Каталог игроков** — публичные анкеты с играми, рангами, ролями, регионом, статусом поиска пати и контактами (Telegram/Discord), заявки на контакты, VIP-бейдж.
- **Личный кабинет** — редактирование профиля, отправка на модерацию, контакты, тесты, видимость результатов.
- **Админка** — CRUD статей и квизов, модерация профилей, страница «О сайте», почтовый ящик (IMAP/SMTP).
- **SEO** — динамические `sitemap.xml`, `robots.txt`, `feed.xml`, robots-meta по маршрутам, JSON-LD, build-time prerender (Playwright), fallback-HTML для краулеров, IndexNow для Яндекса.
- **Демо-данные только локально** — `scripts/seed_demo.py` отказывается работать с нелокальной БД и не подключён ни к seed, ни к миграциям, ни к Docker.
- **Локальная копия не влияет на production** — cookie-согласие чисто клиентское (только `localStorage`, без запросов на сервер), прокси Vite и пререндер работают только с loopback-API, backend не стартует с нелокальной БД вне Docker, письма/IMAP/IndexNow отключены при локальной БД. Сводка — в [06-local-development.md](06-local-development.md) (раздел 4.7).
