# Backend (`D:\Projects\moba-universe-backend-fastapi`)

REST API и SEO-слой сайта Moba Universe: **FastAPI 0.139** + **SQLAlchemy 2** + **PostgreSQL 16** + **Alembic** + **JWT (PyJWT)** + **bcrypt**. Отдельный сервис без серверного рендеринга: фронтенд — SPA, а для краулеров backend отдаёт готовый HTML (`/seo/page/...`) и динамические `robots.txt`, `sitemap.xml`, `feed.xml`.

## 1. Структура каталога

```
moba-universe-backend-fastapi/
├── main.py                    # точка входа: FastAPI-приложение, middleware, подключение роутеров
├── alembic.ini                # конфиг Alembic (URL БД берётся из настроек в alembic/env.py)
├── alembic/
│   ├── env.py
│   └── versions/              # 001 … 019 (см. 04-database.md)
├── app/
│   ├── __init__.py
│   ├── config.py              # pydantic-settings: Settings, get_settings()
│   ├── database.py            # engine, SessionLocal, Base, get_db()
│   ├── models.py              # ORM-модели всех таблиц
│   ├── schemas.py             # Pydantic-схемы запросов/ответов (846 строк)
│   ├── deps.py                # get_current_user, get_optional_user, require_admin, require_moderator
│   ├── security.py            # bcrypt, JWT (access/refresh), dummy-хэш
│   ├── rate_limit.py          # лимит регистраций (1/IP/день MSK), блокировка логина
│   ├── client_ip.py           # определение IP клиента за nginx (X-Real-IP только от приватного/loopback peer)
│   ├── game_options.py        # справочник игр, ролей и рангов
│   ├── server_regions.py      # справочник регионов серверов
│   ├── category_helpers.py    # ensure_mlbb_category, list_all_categories
│   ├── html_clean.py          # санитайзер HTML статей + разворот [[img ...]]
│   ├── article_html.py        # crawler-HTML страницы статьи (мета, JSON-LD, хлебные крошки)
│   ├── hub_html.py            # crawler-HTML главной и хаба гайдов
│   ├── media.py               # derive_cover_thumb (cover_image → cover_thumb)
│   ├── local_safety.py        # защита локальной копии от влияния на prod (remote DB guard, отключение SMTP/IMAP/IndexNow для локальной БД)
│   ├── mailer.py              # SMTP-отправка (IPv4, STARTTLS/SSL), локальный outbox
│   ├── indexnow.py            # пинг IndexNow (Яндекс) для https://mobauniverse.com (не для локальной БД)
│   ├── quiz_import.py         # парсер двуязычной markdown-разметки квизов
│   ├── quiz_seed.py           # идемпотентная заливка квизов из app/data/mlbb_quizzes.json
│   ├── site_pages.py          # страницы «О сайте»: PAGE_SLUGS, clean_blocks, ensure_site_pages
│   ├── data/
│   │   ├── mlbb_quizzes.json  # 100 квизов MLBB (по 20 на роль: roam/mid/jungle/exp/gold)
│   │   └── mlbb_quiz_seo.json # SEO-тексты квизов
│   └── routers/
│       ├── auth.py            # /api/auth/*
│       ├── articles.py        # /api/evergreen/articles/*
│       ├── categories.py      # /api/evergreen/categories
│       ├── profiles.py        # /api/me/*, /api/users/*, /api/profile/options
│       ├── quizzes.py         # /api/quizzes/* (public) + /api/admin/quizzes/* (admin)
│       ├── pages.py           # /api/pages/{slug} + /api/admin/pages/{slug}
│       ├── admin.py           # /api/admin/articles/*, /api/admin/profiles/*, /api/admin/categories
│       ├── mailbox.py         # /api/admin/mailbox/*
│       └── seo.py             # robots.txt, sitemap.xml, feed.xml, IndexNow-key, /seo/page/...
├── content/
│   ├── seed_articles.py       # CATEGORIES — 9 базовых категорий гайдов
│   └── demo_seed_data.py      # ЛОКАЛЬНЫЕ демо-данные: 10 статей + категория items + 9 пользователей
├── scripts/
│   ├── seed.py                # admin + First + 9 категорий (без статей)
│   ├── seed_demo.py           # ТОЛЬКО локально: 10 статей + 9 демо-игроков (--purge)
│   ├── reset_db.py            # drop_all → create_all → stamp head → seed()
│   ├── set_password.py        # смена пароля пользователя по EMAIL/NEW_PASSWORD
│   ├── replace_staff_profiles.py
│   ├── build_mlbb_quizzes.py  # пересборка app/data/mlbb_quizzes.json из markdown
│   └── build_quiz_seo.py      # пересборка app/data/mlbb_quiz_seo.json
├── tests/                     # pytest + httpx (реальная PostgreSQL, схема pytest)
├── docs/DATABASE_RESET.md
├── requirements.txt           # прод-зависимости (точные версии)
├── requirements-dev.txt       # pytest==8.4.1, httpx==0.28.1
├── pytest.ini
├── Dockerfile
└── docker-compose.yml
```

## 2. Точка входа `main.py`

- `FastAPI(title="Moba Universe API", version="1.0.0")`.
- Swagger (`/docs`, `/redoc`, `/openapi.json`) подключается **только** если переменная окружения `EXPOSE_API_DOCS` непустая и не `0/false` — в production по умолчанию выключено.
- Middleware:
  - **CORS** по списку `settings.cors_origin_list` (`CORS_ORIGINS` через запятую).
  - **GZip** с `minimum_size=1024`.
  - **IP-фильтр админки**: если задан `ADMIN_ALLOW_IPS`, запросы к `/api/admin` и `/api/admin/...` с других IP получают `403 {"detail": "Admin is not available from this network"}`. Пустое значение = без ограничений.
- `GET /health` → `{"status": "ok"}` (используется nginx/деплоем для проверки живости).
- Подключённые роутеры: `auth`, `articles`, `categories`, `profiles`, `admin`, `mailbox`, `quizzes` (public + admin), `pages` (public + admin), `seo`.
- Из-за ленивого подключения роутеров в FastAPI 0.139 полный список маршрутов виден через `app.openapi()` (при `EXPOSE_API_DOCS=1`).

## 3. Конфигурация (`app/config.py`)

`Settings(BaseSettings)` читает `.env` в порядке `../.env` (корень репозитория/соседняя папка), затем `.env` рядом с приложением; переменные окружения имеют приоритет. `get_settings()` кэшируется через `@lru_cache`.

| Поле | Env-переменная | По умолчанию | Назначение |
|------|----------------|--------------|------------|
| `database_url` | `DATABASE_URL` | `postgresql+psycopg://moba:moba@127.0.0.1:5432/mobauniverse` | DSN PostgreSQL (driver psycopg 3) |
| `jwt_secret` | `JWT_SECRET` (alias) | **обязательно**, без значения | Ключ подписи JWT; приложение не стартует, если не задан |
| `jwt_algorithm` | `JWT_ALGORITHM` | `HS256` | Алгоритм JWT |
| `jwt_expire_minutes` | `JWT_EXPIRE_MINUTES` | `30` | Время жизни access-токена |
| `jwt_refresh_expire_days` | `JWT_REFRESH_EXPIRE_DAYS` | `14` | Время жизни refresh-токена |
| `cors_origins` | `CORS_ORIGINS` | `http://localhost:5173,https://mobauniverse.com` | Разрешённые Origin (строка через запятую) |
| `site_url` | `SITE_URL` | `https://mobauniverse.com` | Публичный origin для писем и SEO |
| `admin_password` | `ADMIN_PASSWORD` | `""` | Пароль для создания `admin@mobauniverse.com` в `seed.py` |
| `first_password` | `FIRST_PASSWORD` | `None` | Пароль для создания `first@mobauniverse.com` в `seed.py` |
| `smtp_host` | `SMTP_HOST` | `""` | SMTP-сервер; пусто → локальный outbox |
| `smtp_port` | `SMTP_PORT` | `587` | Порт SMTP |
| `smtp_user` | `SMTP_USER` | `""` | Логин SMTP |
| `smtp_password` | `SMTP_PASSWORD` | `""` | Пароль SMTP |
| `smtp_from` | `SMTP_FROM` | `mail@mobauniverse.com` | Отправитель |
| `smtp_tls` | `SMTP_TLS` | `True` | STARTTLS (587) / при неудаче SSL (465) |
| `imap_host` | `IMAP_HOST` | `""` | IMAP для почтового ящика админки |
| `imap_port` | `IMAP_PORT` | `993` | Порт IMAP (SSL) |
| `imap_user` | `IMAP_USER` | `mail@mobauniverse.com` | Логин IMAP |
| `imap_password` | `IMAP_PASSWORD` | `""` | Пароль IMAP |
| `admin_allow_ips` | `ADMIN_ALLOW_IPS` | `""` | Allowlist IP для `/api/admin` (через запятую) |

Свойство `cors_origin_list` разбивает `cors_origins` по запятой и обрезает пробелы.

### 3.1 Защита локальной копии от влияния на production (`app/local_safety.py`)

Локальная копия backend не должна иметь возможности писать в production (БД, письма, поисковики). Для этого в коде есть явные «жёсткие» предохранители, не зависящие от дисциплины разработчика:

| Предохранитель | Где срабатывает | Поведение |
|----------------|-----------------|-----------|
| **Remote DB guard** | `app/database.py` при импорте (до `create_engine`) | Если хост `DATABASE_URL` не локальный (`localhost`, `127.0.0.1`, `::1`), процесс не в контейнере (`/.dockerenv`, `KUBERNETES_SERVICE_HOST`) и не задан `ALLOW_REMOTE_DB=1` — приложение **не стартует** с `RuntimeError: Refusing to use non-local database host …`. Так локальный запуск с продовым `.env` (или скопированным `DATABASE_URL`) невозможен: регистрация/логин/статьи физически не попадут в прод-БД. В Docker-production (см. 07-deployment.md) проверка проходит автоматически |
| **SMTP выключен для локальной БД** | `app/mailer.py::deliver_email` | Если БД локальная, письма **не отправляются** по SMTP даже при заполненном `SMTP_HOST`: поднимается `MailDeliveryError("SMTP is not configured for a local database…")`, и `send_email` кладёт письмо в in-memory `outbox` (как при пустом SMTP). Регистрация/подтверждение/сброс пароля не могут разослать реальные письма реальным пользователям. Осознанный override — `ALLOW_LOCAL_SMTP=1` |
| **IMAP выключен для локальной БД** | `app/routers/mailbox.py` (`_connect`, `list_mail`, `_save_sent`) | При локальной БД почтовый ящик админки ведёт себя как ненастроенный: список писем `configured: false`, чтение/отправка — `503`, запись в Sent не выполняется. Даже с продовыми `IMAP_*`-кредами локальная копия не читает и не меняет реальный ящик. Override — тот же `ALLOW_LOCAL_SMTP=1` |
| **IndexNow не пингует из локальной копии** | `app/indexnow.py::notify_indexnow` | Пинг Яндекса пропускается, если БД локальная **или** `SITE_URL` не задан явно (значение по умолчанию `https://mobauniverse.com` не считается). Дополнительно сохраняется проверка хоста `mobauniverse.com` и `https://`-URL. Итог: публикация статьи в локальной копии не сообщает поисковику о прод-URL |

Хост БД локальный, если это `localhost`, `127.0.0.1`, `::1` или пустой хост (Unix-сокет). Переменные `ALLOW_REMOTE_DB` и `ALLOW_LOCAL_SMTP` читаются из окружения и нужны только для нестандартных сценариев; в production и обычной локальной разработке их задавать не нужно.

## 4. Безопасность и доступ

### 4.1 Пароли и JWT (`app/security.py`)

- Пароли — `bcrypt.hashpw` / `bcrypt.checkpw` (bcrypt 4.3). `verify_password` возвращает `False` при некорректном хэше.
- `dummy_password_hash()` — ленивый bcrypt-хэш случайной строки: при логине на несуществующий email всё равно выполняется проверка bcrypt, чтобы время ответа не выдавало наличие аккаунта.
- JWT (HS256): payload `{"sub": "<user_id>", "role": "user|moderator|admin", "type": "access|refresh", "ver": <token_version>, "exp": ...}`.
  - `create_access_token(user_id, role, token_version)` — 30 минут.
  - `create_refresh_token(...)` — 14 дней.
  - `decode_token(token)` — `jwt.decode` с проверкой подписи и срока.
  - `token_version_matches(payload, user.token_version)` — сверяет `ver` с полем `users.token_version`. Инкремент `token_version` (выход из системы, сброс пароля) мгновенно инвалидирует все выданные ранее токены пользователя.

### 4.2 Зависимости (`app/deps.py`)

| Зависимость | Поведение |
|-------------|-----------|
| `get_current_user` | Требует `Authorization: Bearer <access>`. Нет заголовка → `401 "Not authenticated"`; неверный/просроченный токен → `401 "Invalid token"`; refresh-токен вместо access → `401 "Access token required"`; пользователь удалён или `ver` не совпал → `401 "User not found"`. |
| `get_optional_user` | То же, но при любой проблеме возвращает `None` (для публичных эндпоинтов, которые учитывают авторизацию: видимость результатов квизов и т.п.). |
| `require_admin` | `get_current_user` + роль `admin`, иначе `403 "Admin only"`. |
| `require_moderator` | Роль `admin` или `moderator`, иначе `403 "Moderator or admin only"` (заготовка; модерация профилей фактически под `require_admin`). |

### 4.3 IP клиента (`app/client_ip.py`)

`client_ip(request)` берёт `X-Real-IP`, **только если** непосредственный peer — приватный или loopback-адрес (то есть nginx на том же хосте/Docker-сети). Публичные клиенты не могут подменить IP через заголовок. Это важно для лимитов регистрации/логина. Поэтому backend в Docker слушает только `127.0.0.1:8000`.

### 4.4 Rate limiting (`app/rate_limit.py`)

- **Регистрация:** одна учётная запись на IP за календарный день по Москве (`Europe/Moscow`). Таблица `registration_slots` с уникальным ограничением `(ip, day)`; при конфликте — `429 "Only one account per day from this IP"` с заголовком `Retry-After` = секунды до полуночи MSK.
- **Логин:** окно 15 минут, не более **5** неудачных попыток на email и **30** на IP. Таблица `login_attempts` (`ip`, `email`, `created_at`); старые записи вычищаются при каждой проверке. При превышении — `429 "Too many login attempts"` с `Retry-After: 900`.
  - `assert_login_allowed(db, ip, email)` — проверка перед входом.
  - `record_login_failure(db, ip, email)` — фиксирует неудачу (неверный пароль).
  - `clear_login_failures(db, email)` — очищает историю после успешного входа.

### 4.5 Санитайзер HTML (`app/html_clean.py`)

`clean_article_html(html)` обрабатывает контент статей перед отдачей и сохранением:

1. Разворачивает шорткод `[[img src=/images/x.png w= W h= H alt=...]]` в адаптивную разметку:
   ```html
   <figure class="article-picture">
     <picture>
       <source media="(max-width: 640px)" srcset="/images/promo/mobile/{stem}.jpg">
       <source media="(max-width: 1024px)" srcset="/images/promo/tablet/{stem}.jpg">
       <img src="/images/promo/desktop/{stem}.jpg" width="W" height="H" alt="..." loading="lazy" decoding="async">
     </picture>
   </figure>
   ```
   Поддерживаются `.png/.jpg/.jpeg/.webp`; размеры по умолчанию 1280×720.
2. Удаляет целиком теги `script`, `style`, `iframe`, `object`, `embed`, `form`, `link`, `meta`, `base`, `svg` (вместе с содержимым).
3. Снимает атрибуты `on*`, `style`, `srcdoc`, а также ссылки `javascript:` и `data:`.
4. Разрешённый набор тегов/атрибутов сохраняется (заголовки, абзацы, списки, ссылки, таблицы, `img`, `picture`, `source`, `figure`, `figcaption`, `code`, `pre`, `blockquote`, `strong`, `em` и т.д.).

Покрыт тестами `tests/test_html_clean.py` (30 строк, короткие кейсы) и `test_media.py`.

### 4.6 Обложки (`app/media.py`)

`derive_cover_thumb(cover_image)`:
- пусто → `None`;
- `/images/thumbs/...` или внешний URL (`http://`, `https://`) → возвращается как есть;
- `/images/<name>.<ext>` → `/images/thumbs/<name>.jpg`.

На фронтенде миниатюры и promo-варианты готовит `scripts/promo-covers.mjs` (см. 05-frontend.md).

## 5. Модули-роутеры

### 5.1 `app/routers/auth.py` — аутентификация

Префикс `/api/auth`.

- `POST /register` (`RegisterIn`: email, username, password) → `201 MessageOut` «Confirmation email sent».
  - Валидация email/username/пароля — Pydantic (`EmailStr`, ограничения длины).
  - Занятость email/username → `409`.
  - IP-квота — `reserve_registration_slot` (`429` + `Retry-After`).
  - Создаётся `User` (`email_verified=False`), письмо со ссылкой `/ru/verify-email?token=...` (или `/en/...`) отправляется через `mailer`.
  - Повторная регистрация на неподтверждённый email с тем же паролем — переотправка письма подтверждения (новый токен), без создания дубля.
- `POST /verify-email` (`EmailTokenIn`: token) → `MessageOut "Email confirmed"`. Токен хранится в `email_tokens` как SHA-256 хэш, одноразовый (`used_at`), срок 24 часа; просроченный/использованный/неизвестный → `400`.
- `POST /resend-verification` (`ForgotPasswordIn`: email) → всегда общий ответ (не раскрывает существование аккаунта); если пользователь существует и не подтверждён — шлёт новое письмо.
- `POST /forgot-password` (`ForgotPasswordIn`) → всегда общий ответ; если пользователь есть — письмо со ссылкой сброса (токен 2 часа).
- `POST /reset-password` (`PasswordResetIn`: token, new_password) → `MessageOut "Password updated"`: одноразовый токен, `token_version += 1`, `email_verified = True`.
- `POST /login` (`LoginIn`: email, password) → `TokenOut {access_token, refresh_token, token_type: "bearer"}`.
  - `assert_login_allowed` → `429`; неизвестный email → проверка dummy-хэша → `401 "Invalid email or password"`; неверный пароль → `record_login_failure` → `401`; неподтверждённый email → `403 "Email is not confirmed"`; успех → `clear_login_failures`.
- `POST /refresh` (`RefreshIn`: refresh_token) → `TokenOut`. Пусто → `401 "Refresh token required"`; неверный тип/подпись/срок/версия → `401 "Invalid refresh token"`; пользователь удалён → `401`. Выдаётся новая пара токенов.
- `POST /logout` → `204 No Content`. Требует пользователя; `token_version += 1`.
- `GET /me` (auth) → `UserOut {id, email, username, role, profile_edit_unlocked}`.
- `GET /admin-check` (`require_admin`) → `{"ok": true}` (проверка доступа к админке на фронтенде).

Шаблоны писем (RU/EN) формируют ссылки от `SITE_URL`: подтверждение — `/ru|en/verify-email?token=`, сброс — `/ru|en/reset-password?token=`.

### 5.2 `app/routers/articles.py` — гайды (evergreen)

Префикс `/api/evergreen/articles`. Публичные, без авторизации. Отдаются только статьи со `status = "published"`.

- `GET ""` — параметры:
  - `lang` (`ru` по умолчанию; всё, что не `en`, трактуется как `ru`),
  - `q` — поиск без учёта регистра по `title`, `excerpt`, `content`, `mlbb_example` через `ILIKE` с экранированием `%`/`_`,
  - `category` — slug категории,
  - `page` ≥ 1 (по умолчанию 1), `page_size` 1…100 (по умолчанию 50),
  - `paginated` (bool, по умолчанию false): `false` → простой JSON-массив `ArticleCardOut`; `true` → `{items, total, page, page_size}`.
  - Сортировка `id DESC`. Заголовок `Cache-Control: public, max-age=60`.
  - Карточка `ArticleCardOut`: `id_article`, `slug`, `category` (slug категории или `null`), `cover_image`, `cover_thumb` (вычисляется `derive_cover_thumb`), `title` (если перевода на запрошенный язык нет — `title = slug`), `excerpt`, `created_at`, `updated_at`. `category` в выдаче — строка-slug, а не объект.
- `GET "/{slug}/related"` — `lang`, `limit` 1…8 (по умолчанию 4). Случайные опубликованные статьи, кроме текущей; `Cache-Control: no-store`.
- `GET "/{slug}"` — `lang` опционально (заголовок `Cache-Control: public, max-age=60`):
  - с `lang` (`ru`/`en`): плоский `ArticleListItemOut` (`_article_flat`): `id_article`, `slug`, `category`, `cover_image`, `cover_thumb`, `title`, `excerpt`, `text` (очищенный HTML), `created_at`, `updated_at`. Перевод выбирается: запрошенный язык → `en` → `ru`; если переводов нет вовсе — `404 "Translation not found"`. **`mlbb_example` в плоский ответ не входит**.
  - без `lang` (или `lang` не `ru`/`en`): `_article_to_public` — `ArticleListItemOut` с `translations: {"ru": {title, excerpt, text, mlbb_example}, "en": {...}}` (HTML очищен `clean_article_html`).
  - Не найдено (нет статьи или статус не `published`) → `404 "Article not found"`.

`GET /api/evergreen/categories` (`app/routers/categories.py`) → список `CategoryOut {id, slug, name_ru, name_en}`; перед выдачей гарантирует наличие категории `mlbb` (`ensure_mlbb_category`). Используется фронтендом как «теги».

### 5.3 `app/routers/profiles.py` — личный кабинет, игроки, контакты, VIP

Самый крупный роутер (785 строк). Публичная часть — без префикса `/api`.

#### Справочник и VIP
- `GET /api/profile/options` → `GameOptionsOut {games: [...]}`: для каждой из 7 игр — `slug`, `name_ru/name_en`, список `roles` (`slug` "1".."5", `name_ru/name_en`, `number`), список `ranks` (строки).
- `POST /api/me/visits` (auth; `VisitIn {path}`) → `VisitOut {nav_count, is_vip, vip_until}`.
  - Учитываются только «считаемые» пути (`_countable_path`): начинаются с `/`, длина ≤ 255, без `\`, не `/admin*`, только локализованные разделы (`/ru`, `/en` или пути с префиксом `/ru/`, `/en/`).
  - Подряд идущие одинаковые пути не считаются (сравнение с последним посещённым); каждый новый отличный путь увеличивает `nav_count`.
  - При достижении **10** (`_VIP_CLICKS`) — `nav_count` сбрасывается в 0, а `vip_until = max(now, vip_until) + 24 часа`. VIP-статус активен, пока `vip_until > now`.

#### Свой профиль (требуется авторизация)
- `GET /api/me/profile?lang=` — полный профиль для кабинета: `user_id`, `username`, `email`, `nickname`, `bio`, `telegram_url`, `contacts` (список), `social_links`, `moderation_status`, `moderation_note`, `is_public`, `profile_edit_unlocked`, `party_status`, `server_region`, `voice_chat`, `show_quiz_results`, `vip_until`, `games` (`UserGameRank` с ролями), `quiz_results` (сохранённые результаты, если `show_quiz_results`), и т.д. Если профиля ещё нет — `_ensure_own_profile` создаёт черновик с `nickname = username`.
- `PUT /api/me/profile` (`ProfileUpdateIn {nickname*, bio, telegram_url}`) — изменяет текстовые поля (обрезает пробелы). **Модерация:** если профиль был `approved`, он переводится в `pending`, `is_public = False`, `moderation_note = ""`. Если `pending` — редактирование запрещено (`_can_edit`: можно для `draft`, `rejected`, `approved`; нельзя для `pending` → `400`). Если профиль разблокирован админом (`profile_edit_unlocked`) — правки разрешены без блокировки.
- `PUT /api/me/profile/games` (`ProfileGamesUpdateIn {games: [{game*, rank*, roles: [slug], sort_order}]}`) — список игр/рангов/ролей. Сохраняется **сразу, без модерации**. Валидация по справочникам (`game_options.py`), уникальность пары `(profile_id, game)` (`uq_profile_game`).
- `PUT /api/me/profile/party` (`ProfilePartyIn {party_status*, server_region*, voice_chat*}`):
  - `party_status` ∈ `none | party | duo | trio | full`;
  - `server_region` ∈ `"" | cis | europe | mena | na | sa | sea | ea | oce`;
  - `voice_chat` ∈ `"" | with | without`.
  Сохраняется сразу.
- `PUT /api/me/profile/contacts` (`ProfileContactsUpdateIn {contacts: [{label, url, is_public}]}`) — до 2 контактов, метки только `Telegram` и `Discord` (`_CONTACT_LABELS`, без учёта регистра → нормализуются). URL должны быть http(s). Хранятся в JSON-поле `social_links` (список словарей); `telegram_url` дублирует Telegram-ссылку для совместимости. Для обратной совместимости `_parse_contacts` принимает и старый формат-словарь. Пустой список разрешён.
- `POST /api/me/profile/submit` — отправить на модерацию: `draft/rejected → pending`. Ошибки: `400 "Nickname is required"` (пустой ник), `400 "Already submitted for review"`.
- `POST /api/me/profile/cancel` — отменить рассмотрение: только из `pending → draft`, иначе `400 "Nothing to cancel"`.
- `PUT /api/me/profile/tests?lang=` (`ProfileTestsIn {show_quiz_results*}`) — приватность результатов квизов + возврат профиля (включая результаты, если включено).
- `GET /api/me/contacts?view=...&page=...` — заявки на контакты. `view ∈ unapproved | approved | deleted | sent` (иначе `400 "invalid contact view"`), размер страницы 20, ответ `ContactPageOut {items, total, page, page_size}`. Для входящих (`unapproved/approved/deleted`) — заявки, где получатель = текущий пользователь; для `sent` — где отправитель = текущий пользователь.
  - Перед выдачей `_purge_deleted_contacts` удаляет безвозвратно удалённые записи старше 30 дней.
- `POST /api/me/contacts/{request_id}/accept` — принять входящую заявку (только адресат; иначе `404 "Request not found"`; удалённая → `400 "Request is deleted"`).
- `POST /api/me/contacts/{request_id}/decline` — отклонить (те же проверки).
- `DELETE /api/me/contacts/{request_id}` — удалить заявку (любая из сторон): статус `deleted`, `deleted_at = now`.

#### Публичный каталог и профили
- `GET /api/users` — каталог опубликованных анкет (`moderation_status = approved AND is_public = true`), пользователи с ролью `admin`/`moderator` исключаются. Параметры: `page` (≥1), `page_size` (1…100, по умолчанию 20), `q` (поиск по нику, `ILIKE` с экранированием, ≤80), `game` (slug игры), `rank` (точное имя ранга), `role` (slug роли, проверка вхождения в JSON-массив `roles`), `party` (party_status), `region` (server_region), `voice` (`with|without`). Неизвестные значения `party/region/voice` игнорируются. Заголовок `Cache-Control: public, max-age=30`. Ответ `PublicProfilePageOut {items, total, page, page_size}`, сортировка по `user_id`. Элемент `PublicProfileCardOut`: `user_id`, `nickname`, `games` (`[{game, rank, roles, sort_order}]`), `is_vip`, `party_status`, `server_region`, `voice_chat` (без `bio` и `created_at`).
- `GET /api/users/{user_id}?lang=` → `PublicProfileOut`: публичная анкета (только `approved` и `is_public`, иначе `404`): `id`, `user_id`, `nickname`, `bio`, `telegram_url`, `social_links`, `contacts` (**только публичные**, `is_public = true`), `games`, `party_status`, `server_region`, `voice_chat`, `is_vip`, `quiz_results` (если `show_quiz_results`), `contact_status` (для текущего пользователя, если авторизован).
- `POST /api/users/{user_id}/contact-request` (auth) → `ContactUserOut {request_id, user_id, nickname, direction, status, contacts}`: создать заявку на контакты (перед этим чистит удалённые старше 30 дней). `400 "Cannot request your own contacts"` — заявка самому себе; `404 "User not found"` — пользователь не найден. Повторная заявка после `declined`/`deleted` возвращается в `pending` (уникальная пара `(requester_id, target_id)` — `uq_contact_pair`); уже `pending`/`accepted` — возвращается как есть. Контакты в ответе присутствуют только для исходящей принятой заявки.

#### Результаты квизов
`_remember_score(db, user, quiz, score, total)` (вызывается из `quizzes.submit`): сохраняет лучший/последний результат в `user_quiz_results` (уникальность `(user_id, quiz_id)`), обновляет или создаёт `QuizResult`.

### 5.4 `app/routers/quizzes.py` — тесты

Публичные маршруты под `/api/quizzes`:

- `GET /api/quizzes?lang=&game=&role=` → `QuizCard[]`: только `published`; фильтр по игре и роли (MLBB-роли: roam/mid/jungle/exp/gold). Поля карточки: `id`, `slug`, `game`, `role`, `title`, `description`, `cover_image`, `question_count`.
- `GET /api/quizzes/{slug}/preview?lang=` → `QuizPreviewOut`: карточка + `seo_text`, `cover_image`, `question_count` (без вопросов).
- `GET /api/quizzes/{slug}?lang=` → `QuizPublicOut`: вопросы с вариантами. Если у вопроса больше одного правильного ответа — флаг `multiple` (фронтенд показывает чекбоксы вместо радио). Поля: `id`, `slug`, `game`, `role`, `title`, `description`, `questions[{id, text, multiple, options[{id, text}]}]`, `total`.
- `POST /api/quizzes/{slug}/submit` (`QuizSubmitIn {lang, answers: [{question_id, option_ids: [...]}]}`) → `QuizSubmitOut {score, total, result: {title, body} | null, questions: [{id, text, options: [{id, text, is_correct, selected}], ...}]}`.
  - Ошибки: `400 "Unknown question"`, `400 "Question answered twice"`, `400 "Unknown answer"`.
  - Подсчёт: балл за вопрос начисляется только при точном совпадении набора выбранных опций с набором правильных.
  - `result` — диапазон `QuizResult` с условием `min_correct <= score <= max_correct` (иначе `null`).
  - Если пользователь авторизован (`get_optional_user`) — `_remember_score`.

Админские (`/api/admin/quizzes`, `require_admin`):
- `GET /api/admin/quizzes?page=&page_size=` → `QuizAdminOut[]` (включая черновики).
- `POST /api/admin/quizzes` (`QuizWriteIn`) → создать; дубль slug → `409 "A test with this slug already exists"`.
- `GET /api/admin/quizzes/{quiz_id}` → `QuizAdminOut` со всеми переводами (ru/en), вопросами, вариантами и результатами.
- `PUT /api/admin/quizzes/{quiz_id}` → полная замена.

  `QuizWriteIn`: `slug*`, `status*` (`draft|published`), `game` (по умолчанию `mlbb`), `role` (roam|mid|jungle|exp|gold|""), `cover_image`, `translations` (ru/en: `title`, `description`, `seo_text`), `questions` (ru/en `text`; `options` ru/en `text`; `is_correct`; `sort_order`), `results` (`min_correct`, `max_correct`, ru/en `title`, `body`).
- `DELETE /api/admin/quizzes/{quiz_id}` → `204`.

Схемы БД: `quizzes`, `quiz_translations`, `quiz_questions`, `quiz_question_translations`, `quiz_options`, `quiz_option_translations`, `quiz_results`, `quiz_result_translations` (см. 04-database.md).

### 5.5 `app/routers/admin.py` — управление контентом и модерация

Все маршруты под `/api/admin`, зависимость `require_admin`.

Профили:
- `GET /api/admin/profiles?page=&page_size=` → список `AdminProfileOut` (включая `pending`, `rejected`, `draft`, `moderation_note`, email/username, `profile_edit_unlocked`, игры, контакты).
- `POST /api/admin/profiles/{user_id}/unlock` — разблокировать редактирование (`profile_edit_unlocked = True`), вернуть профиль.
- `PATCH /api/admin/profiles/{user_id}` (`ProfileModerateIn {moderation_status*, is_public, moderation_note}`):
  - `moderation_status` ∈ `draft | pending | approved | rejected`, иначе `400 "Invalid moderation_status"`.
  - `rejected` требует непустой `moderation_note` (иначе `400`), сбрасывает `is_public = False`.
  - `approved` очищает `moderation_note`, ставит `is_public = True` (если не передан явно — см. схему) и `user.profile_edit_unlocked = True`.
  - Возвращает обновлённый `AdminProfileOut`.

Статьи:
- `GET /api/admin/articles?page=&page_size=20&status=` → список `ArticleAdminOut` (поля `title_ru`, `title_en`, `slug`, `category`, `status`, `cover_image`, `cover_thumb`, `created_at`, `updated_at`).
- `POST /api/admin/articles` (`ArticleCreateIn {slug*, category_slug, status, cover_image, cover_thumb, translations: {ru, en: {title, excerpt, content, mlbb_example}}}`) → создать статью. Дубль slug → `400 "Slug already exists"`. `cover_thumb` выводится из `cover_image` (`derive_cover_thumb`), `status` по умолчанию `draft`/`published` по схеме. `content` и `mlbb_example` прогоняются через `clean_article_html`. Если статья опубликована — фоновый IndexNow-пинг.
- `GET /api/admin/articles/{article_id}` → `ArticleAdminOut` с полными переводами для формы редактирования. Не найдено → `404 "Article not found"`.
- `PUT /api/admin/articles/{article_id}` (`ArticleUpdateIn`, все поля опциональны) → полное/частичное обновление; при публикации — IndexNow-пинг.
- `PATCH /api/admin/articles/{article_id}` → частичное обновление (те же правила).
- `DELETE /api/admin/articles/{article_id}` → `204`.
- `GET /api/admin/categories` → `CategoryOut[]`.

### 5.6 `app/routers/pages.py` и `app/site_pages.py` — страница «О сайте»

- `GET /api/pages/{slug}?lang=` → `SitePageOut {slug, lang, title, h1, body, blocks: [{kind, label, url}]}`. Допустимые `slug` — `PAGE_SLUGS` (`about`), иначе `404 "Page not found"`. Перед чтением `ensure_site_pages` создаёт строки ru/en с дефолтным текстом (`ABOUT_BODY` ru/en из `site_pages.py`).
- `GET /api/admin/pages/{slug}` (admin) → `SitePageAdminOut {slug, copies: [SitePageCopy]}` — обе языковые версии.
- `PUT /api/admin/pages/{slug}` (`SitePageAdminIn {copies*}`) — сохранить обе версии. Требуется ровно `ru` и `en` (иначе `422 "both ru and en copies are required"`).
  - `clean_blocks(blocks)`: блоки только типов `link`, `image`, `youtube`, не более **40** блоков; `youtube_id` извлекается из YouTube-URL (`watch?v=`, `youtu.be/`, `embed/`, `shorts/`), ошибки → `422` с текстом.
  - Пустые `title`/`h1` не затирают существующие значения; `body` сохраняется обрезанным.

### 5.7 `app/routers/mailbox.py` — почтовый ящик админки

Все маршруты под `/api/admin/mailbox` (`require_admin`), работают напрямую с IMAP (`imaplib`, SSL) и SMTP (`mailer`).

- `GET /api/admin/mailbox?page=&page_size=&folder=` → `MailPage {items: [MailListItem {uid, from_addr, to_addr, subject, date}], total, page, page_size, configured, folder, notice}`. `folder` — `inbox` (по умолчанию) или `sent`. `configured: false` + `notice` возвращаются, когда IMAP не настроен (фронтенд показывает предупреждение вместо ошибки). `uid` — строка (IMAP UID).
- `GET /api/admin/mailbox/{uid}?folder=` → `MailMessage {uid, from_addr, to_addr, subject, date, body}` (HTML-письмо конвертируется в текст). Некорректный uid → `400 "Bad message id"`, не найден → `404`.
- `POST /api/admin/mailbox/send` (`MailSendIn {to: EmailStr, subject: 1…200 символов, body: 1…20000 символов}`) → `MailSendOut {detail, saved}`: отправляет письмо через SMTP и кладёт копию в папку «Sent» (`saved = true`, если копия сохранена; папка ищется среди `Sent`, `INBOX.Sent`, `Sent Items`, `INBOX.Sent Items`).
- Ошибки конфигурации/соединения: `503 "Mailbox is not configured"` (пустой `IMAP_HOST`/`SMTP_HOST` или пароли), `503 "Mailbox login failed"`, `503 "Inbox is not available"`; неизвестная папка → `400 "Unknown folder"`.
- При локальной БД IMAP принудительно считается ненастроенным (`local_safety.external_services_allowed()`) — см. 3.1; `configured: false` без обращения к сети.

### 5.8 `app/mailer.py` — отправка писем

- `send_email(to, subject, body)`:
  - Если `smtp_host` пуст — `MailDeliveryError("not configured")`, и письмо складывается в in-memory `outbox` (доступный для просмотра/тестов; локально письма не уходят наружу).
  - Если БД локальная — SMTP так же выключен (`"SMTP is not configured for a local database (ALLOW_LOCAL_SMTP=1 to override)"`) и письмо уходит в `outbox`, даже если `SMTP_HOST` заполнен (защита от копирования прод-`.env`; см. 3.1).
  - Иначе SMTP-соединение: DNS-резолв принудительно по IPv4 и подключение по IP с `server_hostname` для корректной проверки TLS-сертификата; порт 587 — STARTTLS, при неудаче 465 — SMTP_SSL; таймаут 8 секунд.
  - Реальные ошибки доставки пробрасываются; вызывающий код (`_deliver` в `auth.py`) возвращает `503 "Confirmation email could not be sent"`.

### 5.9 `app/indexnow.py` — IndexNow

- Ключ: `7f3a9c2e1b84d056a4e8c17b90d2f6a3` (файл подтверждения отдаётся SEO-роутером по `/{key}.txt`).
- Эндпоинт: `https://yandex.com/indexnow`.
- Пингуются только URL с `https://mobauniverse.com` — пара `/ru/evergreen/{slug}` и `/en/evergreen/{slug}` при создании/обновлении **опубликованной** статьи.
- **Из локальной копии пинг не уходит**: `notify_indexnow` сразу выходит, если БД локальная (`local_safety.database_is_local()`) или `SITE_URL` не был задан явно (через env/`.env`, а не значением по умолчанию). В production `SITE_URL=https://mobauniverse.com` передаётся в окружении compose, поэтому пинг работает как раньше.
- Не выполняется под pytest; запрос идёт в демон-потоке (`threading.Thread(daemon=True)`), чтобы не задерживать ответ API; ошибки сети подавляются.

### 5.10 `app/routers/seo.py` — SEO-эндпоинты (вне `/api`)

Базовый origin берётся из `SITE_URL` (для production `https://mobauniverse.com`).

| Маршрут | Что отдаёт |
|---------|------------|
| `GET/HEAD /robots.txt` | `User-agent: *`, `Allow: /`, `Disallow: /admin`, `/admin/`, `/profile`, `/login`, `/register` и те же с префиксами `/ru` и `/en`; `Clean-param`; `Sitemap: {base}/sitemap.xml`. `Content-Type: text/plain`. |
| `GET/HEAD /sitemap.xml` | Динамический sitemap: хабы (`/ru`, `/en`, `/evergreen`, `/users`, `/privacy`, `/terms`, `/about` — для обоих языков, без `lastmod`) + опубликованные статьи (`/ru/evergreen/{slug}`, `/en/evergreen/{slug}`, `lastmod = updated_at or created_at`) + опубликованные квизы (`/ru/tests/{game|mlbb}/{slug}`, `/en/tests/{game|mlbb}/{slug}`). Каждый URL содержит `xhtml:link` c `hreflang="ru"`, `hreflang="en"` и `hreflang="x-default"` (= ru). При ошибке БД деградирует до хабов. |
| `GET/HEAD /feed.xml` | RSS-лента опубликованных статей. |
| `GET /{INDEXNOW_KEY}.txt` | Текст ключа IndexNow. |
| `GET /seo/page/{lang}` | Готовый HTML главной страницы для краулеров (см. ниже). |
| `GET /seo/page/{lang}/evergreen` | HTML хаба гайдов. |
| `GET /seo/page/{lang}/evergreen/{slug}` | HTML статьи (`article_html.py`). |

`lang` не `ru`/`en` → `404`.

**Crawler HTML** (`hub_html.py`, `article_html.py`): полноценный `<head>` с `<title>`, `meta description`, `meta robots` (`index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1`), `link rel=canonical`, `alternate hreflang` (`ru`, `en`, `x-default`), Open Graph, JSON-LD (`WebSite` для главной, `CollectionPage` для хаба, `BlogPosting` + `BreadcrumbList` для статьи) и простым семантическим `<body>` (заголовки, ссылки на статьи/языки, очищенный контент статьи). Nginx отдаёт эти страницы краулерам как fallback (см. 07-deployment.md), а пользователи получают SPA.

## 6. Наполнение БД и скрипты

### 6.1 `scripts/seed.py` — базовый seed (продакшен-безопасный)

Запуск из каталога backend с активным venv: `python scripts/seed.py`.

1. **First** (`/user/{id}`) — `first@mobauniverse.com`, ник `First`, MLBB `Mythic 18 stars`, профиль `approved`, `is_public = True`, `profile_edit_unlocked = True`. ID назначается базой данных: на пустой БД без резервирования ID — 1; в текущей локальной БД — 21. Пароль берётся **только** из `FIRST_PASSWORD` в окружении или `.env`; если переменная пуста и пользователя нет — профиль пропускается (встроенный пароль не используется). Миграция легаси-пользователя `player1@mobauniverse.com` → `first@mobauniverse.com`. Существующему пользователю обновляет username/профиль.
2. Удаляет устаревший демо-профиль `player2@mobauniverse.com`, если он есть.
3. **Admin** — `admin@mobauniverse.com`, username `admin`, роль `admin`, пароль из `ADMIN_PASSWORD` (`.env`). Если админа нет и пароль не задан → `SystemExit`. Уже существующему админу обновляет username и `profile_edit_unlocked = True`.
4. **9 категорий** из `content/seed_articles.py` (`CATEGORIES`): `ranks` (Ранги/Ranks), `replays` (Реплеи/Replays), `roles` (Роли/Roles), `heroes` (Герои/Heroes), `macro` (Макро/Macro), `mental` (Менталка/Mental), `draft` (Драфт/Draft), `beginners` (Новичкам/Beginners), `mlbb` (MLBB/MLBB).
5. Статьи в базовый seed **не входят** — их добавляют через админку или (локально) через `seed_demo.py`.

Скрипт идемпотентен: повторный запуск обновляет существующие записи и не создаёт дублей.

### 6.2 `scripts/seed_demo.py` — локальные демо-данные

```powershell
.\.venv\Scripts\Activate.ps1
python scripts\seed_demo.py          # создать/обновить демо-данные
python scripts\seed_demo.py --purge  # удалить только демо-данные
```

**Защита от продакшена:** `_assert_local_database()` разбирает `DATABASE_URL` через `make_url` и завершает работу с `SystemExit`, если хост БД не из `{localhost, 127.0.0.1, ::1}`. Скрипт **не** вызывается из `seed.py`, `reset_db.py`, миграций, `Dockerfile`, `docker-compose.yml` и не попадает в прод-пайплайн.

Что создаёт (данные в `content/demo_seed_data.py`):
- категорию `items` (Предметы / Items) — 10-я, «тег» для статьи про итемы;
- **10 статей** (RU + EN, статус `published`, автор admin, HTML с `[[img ...]]`, `mlbb_example`) — по одной на категорию: `ranks`, `replays`, `roles`, `heroes`, `macro`, `mental`, `draft`, `beginners`, `mlbb`, `items` (см. таблицу ниже);
- **9 демо-пользователей** `demo1@example.com` … `demo9@example.com` с паролем `demo12345`, `email_verified = True`, `profile_edit_unlocked = True`, профилями `approved` и `is_public = True` (см. таблицу ниже).

При повторном запуске: статьи обновляются (переводы пересоздаются), пользователи обновляются (пароль перехэшируется на `demo12345`, игры/роли переписываются). `--purge` удаляет демо-статьи по slug, демо-пользователей по email и категорию `items`, если в ней не осталось статей.

**Демо-статьи:**

| slug | Категория (тег) | Обложка | Тема |
|------|-----------------|---------|------|
| `how-to-climb-to-mythic` | ranks | `/images/season-07.png` | Как подняться до Мифика |
| `how-to-review-replays` | replays | `/images/replay-04.png` | Как разбирать реплеи |
| `mlbb-roles-guide` | roles | `/images/roles-03.png` | Роли в MLBB |
| `ranked-hero-pool` | heroes | `/images/mainrole-01.png` | Пул героев для ранкеда |
| `macro-rotations-and-timings` | macro | `/images/minimap-06.png` | Ротации и тайминги |
| `controlling-tilt` | mental | `/images/tilt-08.png` | Контроль тильта |
| `draft-picks-and-bans` | draft | `/images/pool-05.png` | Пики и баны в драфте |
| `first-steps-mlbb` | beginners | `/images/article-9.png` | Первые шаги в MLBB |
| `mlbb-patch-adaptation` | mlbb | `/images/article-10.png` | Адаптация к патчам MLBB |
| `item-builds-guide` | items | `/images/gold-items.jpg` | Сборки предметов |

**Демо-пользователи** (все — роль `user`, пароль `demo12345`):

| # | Email | Username / Ник | Игры и ранги | Роли | Регион | Пати | Голос | Контакты (публичность) | VIP |
|---|-------|----------------|--------------|------|--------|------|-------|------------------------|-----|
| 1 | demo1@example.com | shadowfox / ShadowFox | MLBB — Mythical Honor | 2, 3 | cis | duo | with | Telegram (public), Discord (private) | — |
| 2 | demo2@example.com | lunawave / LunaWave | MLBB — Mythical Glory | 5 | europe | full | with | Telegram (public) | — |
| 3 | demo3@example.com | ironpanda / IronPanda | Dota 2 — Divine | 3, 2 | cis | trio | with | Discord (public) | — |
| 4 | demo4@example.com | zephyr / Zephyr | LoL — Diamond | 4, 3 | europe | party | without | Telegram (private), Discord (public) | — |
| 5 | demo5@example.com | mirage / Mirage | Wild Rift — Master | 1 | mena | party | without | Telegram (public) | — |
| 6 | demo6@example.com | kraken / Kraken | MLBB — Mythic 1-24 stars | 2 | sea | duo | with | Discord (public) | — |
| 7 | demo7@example.com | nova / Nova | Honor of Kings — King | 3, 4 | ea | party | with | Telegram (public), Discord (public) | — |
| 8 | demo8@example.com | raven / Raven | AoV — Conqueror | 4 | na | party | with | Telegram (public) | +7 дней |
| 9 | demo9@example.com | tundra / Tundra | Smite — Diamond | 5, 2 | oce | none | without | Discord (private) | — |

### 6.3 `scripts/reset_db.py`

Полный сброс локальной БД: `Base.metadata.drop_all` → удаление `alembic_version` → `Base.metadata.create_all` → `alembic stamp head` → `seed()` (только базовый seed: admin, First, 9 категорий; демо-данные не создаются). Описание — в `docs/DATABASE_RESET.md`.

### 6.4 Прочие скрипты

- `scripts/set_password.py` — смена пароля: `EMAIL=user@example.com NEW_PASSWORD=... python scripts/set_password.py`; поднимает `token_version` (разлогинивает все сессии).
- `scripts/replace_staff_profiles.py` — служебный скрипт замены профилей staff (ids 3–22: `tester3@mobauniverse.com` … `tester22@mobauniverse.com`, пароль `10203040`); только для ручного использования.
- `scripts/build_mlbb_quizzes.py` — пересобирает `app/data/mlbb_quizzes.json` из внешнего markdown-источника (`moba-universe-docs/tests`) через `quiz_import.py`.
- `scripts/build_quiz_seo.py` — пересобирает `app/data/mlbb_quiz_seo.json`.

### 6.5 Квизы при миграциях (`app/quiz_seed.py`)

`app/quiz_seed.py` читает `app/data/mlbb_quizzes.json` и добавляет **только отсутствующие по slug** квизы (идемпотентно). Миграция `008_mlbb_quizzes` заливает **100 квизов** MLBB (по 20 на каждую роль: `roam`, `mid`, `jungle`, `exp`, `gold`; 8–10 вопросов в каждом, по 3 градации результата) с переводами ru/en, вопросами, вариантами и результатами; миграции `011_quiz_covers` и `014_quiz_cover_refresh` обновляют обложки.

## 7. Тесты (`tests/`)

Запуск (из каталога backend, с dev-зависимостями `pip install -r requirements-dev.txt`):

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://moba:moba@127.0.0.1:5432/mobauniverse"
# или DATABASE_URL, если TEST_DATABASE_URL не задан
pytest
```

Тесты используют **реальную PostgreSQL** в отдельной схеме `pytest` (создаётся/чистится фикстурами) — SQLite не поддерживается из-за специфики типов/ограничений.

| Файл | Что проверяет |
|------|---------------|
| `conftest.py` | Фикстуры: движок/сессия на схеме `pytest`, `TestClient`, фабрики пользователей/админа/статей, очистка `outbox` писем. |
| `support.py` | Хелперы для тестов (регистрация, логин, создание сущностей). |
| `test_auth.py` | Регистрация, подтверждение email, повторная отправка, сброс пароля, логин, refresh, logout, лимиты регистрации и логина, `/me`, `/admin-check`. |
| `test_articles.py` | Публичный список (языки, поиск, фильтр категории, пагинация), related, статья с `lang` и без, 404, кэш-заголовки. |
| `test_profiles.py` | Кабинет, модерация, игры/роли, пати/регион/голос, контакты (валидация меток, публичность, заявки accept/decline/delete, purge), VIP-визиты, каталог пользователей и фильтры, видимость результатов. |
| `test_quizzes.py` | Публичные список/preview/get, submit и подсчёт (включая multiple), сохранение результатов, админский CRUD, 409 на дубль slug. |
| `test_pages.py` | Страница «О сайте»: дефолты, обновление, валидация блоков (типы, лимит 40, YouTube-ID), требование обеих локалей. |
| `test_seo.py` | `robots.txt`, `sitemap.xml` (хабы, статьи, квизы, hreflang), `feed.xml`, IndexNow-файл, crawler-HTML и 404 на неизвестный язык. |
| `test_html_clean.py` | Санитайзер: удаление опасных тегов/атрибутов/URL, разворот `[[img]]`. |
| `test_media.py` | `derive_cover_thumb`. |

## 8. Зависимости (пиннинг)

`requirements.txt`: `fastapi==0.139.0`, `starlette==1.3.1`, `uvicorn==0.51.0`, `SQLAlchemy==2.0.41`, `psycopg==3.2.9` (`psycopg-binary`), `alembic==1.16.4`, `pydantic==2.13.4`, `pydantic-settings==2.10.1`, `email-validator==2.2.0`, `PyJWT==2.10.1`, `bcrypt==4.3.0`, `python-dotenv==1.2.2`, `PyYAML==6.0.3`, а также транзитивные (`anyio`, `h11`, `httptools`, `watchfiles`, `websockets`, `greenlet`, `Mako`, `MarkupSafe`, `click`, `colorama`, `idna`, `annotated-types`, `typing_extensions` и т.д.).

`requirements-dev.txt`: `pytest==8.4.1`, `httpx==0.28.1`.

## 9. Docker

`Dockerfile` (`python:3.13-slim`):

```dockerfile
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000"]
```

Образ при старте сам применяет миграции и поднимает Uvicorn. `docker-compose.yml` поднимает только `backend` (PostgreSQL — на хосте через `host.docker.internal:5432`), слушает `127.0.0.1:8000:8000`, требует `JWT_SECRET` из `.env`. Подробности деплоя — в [07-deployment.md](07-deployment.md).
