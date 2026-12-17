# 01. Обзор проекта

## 1. Что такое Moba Universe

**Moba Universe** (mobauniverse.com) — неофициальный фанатский двуязычный (RU/EN) сайт для игроков в MOBA-игры (в первую очередь Mobile Legends: Bang Bang). Сайт объединяет:

- редакционные гайды (**evergreen**-статьи) с категориями и обложками;
- тесты/квизы по решениям на ролях MLBB (роум, мид, лес, эксп, золото);
- публичный каталог игроков с рангами, ролями, регионом и поиском пати;
- личный кабинет игрока с модерацией анкеты;
- админ-панель для управления контентом, модерации и почтой;
- развитую SEO-обвязку (sitemap, robots, RSS, JSON-LD, prerender, IndexNow).

Проект разделён на два независимых репозитория:

| Репозиторий | Каталог на диске | Назначение |
|-------------|------------------|------------|
| Backend | `D:\Projects\moba-universe-backend-fastapi` | REST API, БД, миграции, почта, SEO-эндпоинты, админские скрипты |
| Frontend | `D:\Projects\moba-universe-frontend` | SPA: публичные страницы, кабинет, админка, сборка и prerender |

Документация лежит отдельно в `D:\Projects\moba-docs`.

## 2. Функциональность по разделам

### Публичная часть

| Раздел | URL (ru) | Описание |
|--------|----------|----------|
| Главная | `/ru` | Хаб: последние гайды, тесты, CTA каталога |
| Гайды | `/ru/evergreen` | Список статей с поиском, фильтром по категориям (тегам), пагинацией |
| Статья | `/ru/evergreen/{slug}` | Полный текст (RU/EN), обложка, похожие материалы, пример, JSON-LD |
| Тесты | `/ru/tests` | Хаб тестов (MLBB) |
| Каталог тестов | `/ru/tests/mlbb` | Тесты по ролям |
| Страница теста | `/ru/tests/mlbb/{slug}` | Описание теста, кнопка «Начать» |
| Прохождение | `/ru/tests/mlbb/{slug}/play` | Вопросы, ответы, результат, разбор |
| Игроки | `/ru/users` | Каталог публичных профилей с фильтрами (игра, ранг, роль, пати, регион, голос, поиск) |
| Профиль игрока | `/ru/user/{id}` | Публичная анкета, контакты (по статусу), результаты тестов, VIP |
| О сайте | `/ru/about` | Редактируемая через админку страница с блоками ссылок/картинок/YouTube |
| Приватность | `/ru/privacy` | Юридический текст (ru/en) |
| Условия | `/ru/terms` | Юридический текст (ru/en) |
| Вход / Регистрация | `/ru/login`, `/ru/register` | Аутентификация, восстановление пароля, подтверждение почты |

Все публичные страницы доступны только с префиксом `/ru` или `/en`; старые адреса без языка (`/evergreen`, `/users`, `/login` и т.д.) больше не поддерживаются и отдают страницу 404 (админка `/admin/...` остаётся без языкового префикса).

### Пользователь (после входа)

- Личный кабинет `/ru/profile`: анкета (никнейм, био, Telegram), игры/ранги/роли, статус поиска пати (регион, голос), контакты Telegram/Discord (публичные/приватные), отправка на модерацию/отмена, показ результатов тестов, заявки на контакты (входящие/одобренные/отправленные/удалённые).
- Запрос контактов другого игрока (заявка → принятие/отклонение).
- VIP-бейдж: 10 учитываемых просмотров страниц `/ru/...` или `/en/...` дают VIP на 24 часа.
- Прохождение тестов с сохранением последнего результата (если включён показ в профиле).

### Админка (`/admin/...`)

| Страница | Доступ | Назначение |
|----------|--------|------------|
| `/admin/login` | публично | Вход для staff |
| `/admin` | staff (admin, moderator) | Дашборд-кабинет |
| `/admin/profiles` | staff | Модерация анкет: approve/reject с комментарием, публичность, разблокировка редактирования |
| `/admin/articles`, `/admin/articles/new`, `/admin/articles/:id/edit` | admin | CRUD статей (RU/EN переводы, категория, обложки, пример) |
| `/admin/quizzes`, `/admin/quizzes/new`, `/admin/quizzes/:id/edit` | admin | CRUD квизов (вопросы, варианты, результаты) |
| `/admin/pages/about` | admin | Редактирование страницы «О сайте» (RU/EN копии с блоками) |
| `/admin/mail` | admin | Почтовый ящик: входящие/отправленные, чтение, отправка писем |

## 3. Технологический стек

### Backend

| Компонент | Технология |
|-----------|-----------|
| Web-фреймворк | FastAPI 0.139 (Starlette 1.3), Uvicorn 0.51 |
| Валидация | Pydantic 2.13 + pydantic-settings 2.10 |
| ORM / БД | SQLAlchemy 2.0, PostgreSQL 16 (драйвер psycopg 3.2.9) |
| Миграции | Alembic 1.16 (001–019) |
| Аутентификация | JWT (PyJWT 2.10, HS256), bcrypt 4.3 |
| Почта | smtplib (SMTP STARTTLS/SSL), imaplib (входящие), встроенный outbox для локальной разработки |
| Тесты | pytest 8.4 + httpx 0.28 (реальный PostgreSQL, схема `pytest`) |
| Контейнеризация | Docker (python:3.13-slim), docker-compose |

### Frontend

| Компонент | Технология |
|-----------|-----------|
| UI | React 19.2, TypeScript ~6.0 |
| Сборка | Vite 8.2 + @vitejs/plugin-react |
| Роутинг | React Router 7 (createBrowserRouter) |
| Локализация | i18next 25 + react-i18next 16 (ru/en JSON) |
| Prerender | Playwright 1.62 (headless Chromium) + vite preview |
| Картинки | sharp 0.35 (thumbs/promo-кропы), генерация favicon через Playwright |
| Тесты | Vitest 4 + jsdom |

### Инфраструктура

- Nginx: раздача `dist/`, прокси `/api`, `/health`, `/sitemap.xml`, `/robots.txt`, `/feed.xml`, `/seo/...`, безопасность, кэш sitemap, 404-страницы.
- TLS: Let's Encrypt через webroot (`deploy/renew-cert.sh`).
- Backend в Docker слушает `127.0.0.1:8000`, PostgreSQL — на хосте.
- Домен: `https://mobauniverse.com` (apex; www → apex).

## 4. Архитектура

```
                          ┌────────────────────────┐
       Браузер / бот ───▶ │        Nginx :443      │
                          │  /  → dist/ (SPA)      │
                          │  /api,/health,         │
                          │  /sitemap.xml,         │
                          │  /robots.txt,/feed.xml │
                          └──────────┬─────────────┘
                                     │ HTTP (X-Real-IP)
                                     ▼
                          ┌────────────────────────┐
                          │ FastAPI (Uvicorn)      │
                          │ 127.0.0.1:8000         │
                          │ routers: auth, articles,│
                          │ profiles, quizzes,     │
                          │ admin, mailbox, pages, │
                          │ seo, categories        │
                          └───────┬───────┬────────┘
                                  │       │
                     SQLAlchemy   │       │ SMTP / IMAP
                                  ▼       ▼
                         ┌──────────────┐  ┌─────────────────┐
                         │ PostgreSQL 16│  │ Почтовый сервер │
                         │  mobauniverse│  │ (mail@mobauniv.)│
                         └──────────────┘  └─────────────────┘

Сборка фронтенда (CI/разработчик):
  Vite build → dist/ → Playwright обходит маршруты в vite preview →
  сохраняет HTML в dist/{route}/index.html (со встроенным __BOOT__ JSON) →
  деплой dist/ на сервер рядом с nginx.
```

### Потоки данных

1. **SPA**: браузер загружает статический `index.html` (или prerender-снимок маршрута) и JS-бандл. Данные получает через `/api/...`; nginx проксирует запросы на FastAPI.
2. **Prerender**: при `npm run build` скрипт `scripts/prerender.mjs` поднимает `vite preview`, получает список статей, тестов и публичных пользователей из API, обходит маршруты в Chromium и сохраняет готовый HTML (с мета-тегами, JSON-LD и JSON `__BOOT__` для гидратации).
3. **Crawlers fallback**: если снимка нет (например, свежий маршрут до пересборки), nginx для части маршрутов обращается к FastAPI `/seo/page/...` и отдаёт серверный HTML с мета-тегами и JSON-LD.
4. **SEO-файлы**: `sitemap.xml`, `robots.txt`, `feed.xml` генерируются FastAPI динамически из БД; nginx кэширует sitemap на 5 минут.

## 5. Роли и доступ

| Роль | Где хранится | Доступ |
|------|--------------|--------|
| Гость | — | Публичные страницы, каталог, статьи, тесты, регистрация/вход |
| `user` | `users.role` | Всё для гостя + кабинет `/profile`, заявки на контакты, сохранение результатов тестов |
| `moderator` | `users.role` | Staff: `/admin` и `/admin/profiles` (модерация анкет) |
| `admin` | `users.role` | Всё: статьи, квизы, страницы, почта, модерация |

Правила:
- Backend: `require_admin` (403 `Admin only`), `require_moderator` (403 `Moderator or admin only`), `get_current_user` (401/403).
- Frontend: `RequireAuth`, `RequireStaff`, `RequireAdmin` в `src/router/guards.tsx`; проверка через `GET /api/auth/me`.
- Staff-аккаунты не попадают в публичный каталог `/api/users`.
- `/api/admin/*` дополнительно может ограничиваться по IP через `ADMIN_ALLOW_IPS` (middleware в `main.py`).

## 6. Ключевые сквозные соглашения

- **Язык**: первый сегмент URL `/{lang}/...` (`ru`|`en`). Язык хранится в `localStorage['lang']` и cookie `lang` (для выбора стартовой страницы nginx `/` → `/$home_lang`). Текущий язык задаёт `LangLayout` → `setLocale(lang)`.
- **Токены**: `localStorage['moba_access_token']`, `localStorage['moba_refresh_token']`; legacy-ключ `moba_admin_token` поддерживается для чтения/удаления. Access — 30 минут, refresh — 14 дней; при 401 фронтенд пытается обновить токен через `/api/auth/refresh`.
- **Отзыв сессий**: `users.token_version` увеличивается при logout и смене пароля — старые токены отклоняются.
- **Кэширование**: in-memory кэш фронтенда 60 секунд (`src/api/cache.ts`) с дедупликацией одновременных запросов; HTTP-кэш на бэкенде для статей (`Cache-Control: public, max-age=60`) и пользователей (30 с).
- **Контент статей**: HTML санитизируется на бэкенде (`app/html_clean.py`), поддерживаются токены `[[img src=/images/... w=... h=... alt=...]]`, превращающиеся в адаптивный `<picture>`.
- **Обложки**: полный файл в `frontend/public/images/{stem}.(png|jpg)`, производные — `thumbs/{stem}.jpg` (320px), `promo/{mobile|tablet|desktop}/{stem}.jpg` (640×360, 1024×576, 1280×720).
- **Демо-данные**: `scripts/seed_demo.py` + `content/demo_seed_data.py` — только локальная БД (`localhost`/`127.0.0.1`/`::1`), идемпотентны, удаляются `--purge`; в production-контур (Docker, `seed.py`, `reset_db.py`, миграции) не входят.
