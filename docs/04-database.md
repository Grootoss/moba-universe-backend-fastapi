# База данных (PostgreSQL 16)

Схема создаётся и обновляется миграциями **Alembic** (`alembic/versions/`, 20 файлов, голова — `019_list_indexes`). ORM-модели — в `app/models.py`, строка подключения — `DATABASE_URL` (`postgresql+psycopg://...`, драйвер psycopg 3). Все даты/времена — `TIMESTAMP` (в коде — timezone-aware UTC). Справочные JSON-поля — `JSONB`.

Структурно БД делится на 5 доменов: **пользователи и auth**, **профили игроков и контакты**, **гайды (статьи)**, **квизы**, **служебные страницы/логи**.

## 1. ER-обзор связей

```
users 1───1 user_profiles 1───* user_game_ranks
  │             │
  │             └──< contact_requests >── users (requester_id / target_id)
  ├───* email_tokens
  ├───* user_quiz_results
  ├───* articles (author_id)
  └───* login_attempts (по email, без FK)

categories 1───* articles 1───* article_translations

quizzes 1───* quiz_translations
        1───* quiz_questions 1───* quiz_question_translations
         │                       1───* quiz_options 1───* quiz_option_translations
        1───* quiz_results 1───* quiz_result_translations

site_pages (slug+lang, без FK)        registration_slots (ip+day)        login_attempts
```

## 2. Таблицы по доменам

### 2.1 Пользователи и auth

#### `users`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `email` | VARCHAR(255) | UNIQUE, индекс `ix_users_email` |
| `username` | VARCHAR(64) | UNIQUE, индекс `ix_users_username` |
| `password_hash` | VARCHAR(255) | bcrypt-хэш |
| `role` | VARCHAR(20) | `user` / `moderator` / `admin` (`UserRole`) |
| `profile_edit_unlocked` | BOOLEAN | Разрешил ли админ правки в обход модерации |
| `registration_ip` | VARCHAR(64) NULL | IP регистрации |
| `token_version` | INTEGER DEFAULT 0 | Инкремент при logout/reset — отзывает все JWT |
| `email_verified` | BOOLEAN DEFAULT true | В новых регистрациях ставится `false` до подтверждения |
| `created_at`, `updated_at` | TIMESTAMP DEFAULT now() | |

#### `email_tokens`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | FK → `users.id`, индекс `ix_email_tokens_user_id` |
| `purpose` | VARCHAR(20) | `verify_email` / `reset_password` |
| `token_hash` | VARCHAR(64) | UNIQUE, SHA-256 сырого токена из письма |
| `expires_at` | TIMESTAMP | 24 ч для подтверждения, 2 ч для сброса |
| `used_at` | TIMESTAMP NULL | Одноразовость |
| `created_at` | TIMESTAMP DEFAULT now() | |

При выпуске нового токена того же `purpose` старые неиспользованные помечаются использованными.

#### `registration_slots`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `ip` | VARCHAR(64) | |
| `day` | DATE | День по `Europe/Moscow` |
| `created_at` | TIMESTAMP DEFAULT now() | |
| — | — | UNIQUE `uq_registration_ip_day (ip, day)` — не более одной регистрации с IP в день |

#### `login_attempts`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `ip` | VARCHAR(64) | Индекс `ix_login_attempts_ip` |
| `email` | VARCHAR(255) | Индекс `ix_login_attempts_email` |
| `created_at` | TIMESTAMP DEFAULT now() | Индекс `ix_login_attempts_created_at`; записи старше 15 минут удаляются |

### 2.2 Профили игроков, контакты, тесты

#### `user_profiles`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | UNIQUE (1-к-1), FK → `users.id` |
| `nickname` | VARCHAR(80) | NOT NULL — публичный ник |
| `bio` | TEXT | О себе |
| `telegram_url` | VARCHAR(255) NULL | Легаси-поле Telegram (зеркало контакта Telegram) |
| `social_links` | JSONB | Список контактов `[{label, url, is_public}]` (или легаси-словарь) |
| `moderation_status` | VARCHAR(20) | `draft` / `pending` / `approved` / `rejected` (`ModerationStatus`) |
| `moderation_note` | TEXT | Комментарий модератора (обязателен при `rejected`) |
| `is_public` | BOOLEAN | Публичность анкеты (true только у одобренных/опубликованных) |
| `nav_count` | INTEGER DEFAULT 0 | Счётчик «считаемых» переходов для VIP (0…9) |
| `nav_last_path` | VARCHAR(255) NULL | Последний учтённый путь (защита от повторов подряд) |
| `nav_last_at` | TIMESTAMP NULL | Время последнего учтённого перехода |
| `vip_until` | TIMESTAMP NULL | До какого момента действует VIP-бейдж (начисляется +24 ч за 10 переходов) |
| `party_status` | VARCHAR(20) DEFAULT `none` | `none` / `party` / `duo` / `trio` / `full` |
| `server_region` | VARCHAR(20) DEFAULT `''` | `''` или `cis` / `europe` / `mena` / `na` / `sa` / `sea` / `ea` / `oce` |
| `voice_chat` | VARCHAR(20) DEFAULT `''` | `''` / `with` / `without` |
| `show_quiz_results` | BOOLEAN DEFAULT true | Показывать ли результаты тестов публично |
| `created_at`, `updated_at` | TIMESTAMP DEFAULT now() | |
| — | — | Индекс `ix_profiles_public_catalog (moderation_status, is_public)` |

#### `user_game_ranks`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `profile_id` | INTEGER | FK → `user_profiles.id` |
| `game` | VARCHAR(20) | Slug игры (`mlbb`, `lol`, `wildrift`, `dota2`, `aov`, `hok`, `smite`) |
| `rank` | VARCHAR(80) | Название ранга из справочника игры |
| `roles` | JSONB | Список slug'ов ролей, например `["2","3"]` |
| `sort_order` | INTEGER | Порядок вывода |
| — | — | UNIQUE `uq_profile_game (profile_id, game)` — одна запись на игру |

#### `contact_requests`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `requester_id` | INTEGER | FK → `users.id` (кто просит), индекс |
| `target_id` | INTEGER | FK → `users.id` (у кого просят), индекс |
| `status` | VARCHAR(20) | `pending` / `accepted` / `declined` / `deleted` |
| `deleted_at` | TIMESTAMP NULL | Мягкое удаление; записи старше 30 дней чистятся |
| `created_at`, `updated_at` | TIMESTAMP DEFAULT now() | |
| — | — | UNIQUE `uq_contact_pair (requester_id, target_id)` |

#### `user_quiz_results` — сохранённые результаты тестов (для профиля)
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `user_id` | INTEGER | FK → `users.id`, индекс |
| `quiz_slug` | VARCHAR(160) | Slug квиза |
| `game` | VARCHAR(32) | Игра (денормализовано) |
| `role` | VARCHAR(32) | Роль (денормализовано) |
| `score` | INTEGER | Набранные баллы |
| `total` | INTEGER | Всего вопросов |
| `updated_at` | TIMESTAMP DEFAULT now() | |
| — | — | UNIQUE `uq_user_quiz_result (user_id, quiz_slug)` |

### 2.3 Гайды (статьи)

#### `categories`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `slug` | VARCHAR(64) | UNIQUE |
| `name_ru` | VARCHAR(120) | Название по-русски |
| `name_en` | VARCHAR(120) | Название по-английски |

В UI категории называются «тегами». Базовые 9 (`seed.py`): `ranks`, `replays`, `roles`, `heroes`, `macro`, `mental`, `draft`, `beginners`, `mlbb`; локальная демо-категория — `items`.

#### `articles`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `slug` | VARCHAR(160) | UNIQUE, индекс |
| `category_id` | INTEGER NULL | FK → `categories.id` |
| `author_id` | INTEGER NULL | FK → `users.id` |
| `status` | VARCHAR(20) | `draft` / `published`, индекс `ix_articles_status` |
| `cover_image` | VARCHAR(512) NULL | Путь/URL обложки |
| `cover_thumb` | VARCHAR(512) NULL | Миниатюра (если NULL — выводится из `cover_image`) |
| `created_at`, `updated_at` | TIMESTAMP DEFAULT now() | `updated_at` идёт в `lastmod` sitemap и IndexNow |

#### `article_translations`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `article_id` | INTEGER | FK → `articles.id` |
| `lang` | VARCHAR(5) | `ru` / `en` |
| `title` | VARCHAR(255) | |
| `excerpt` | VARCHAR(500) | |
| `content` | TEXT | HTML (санитайзер + `[[img]]`) |
| `mlbb_example` | TEXT | Дополнительный блок «пример из MLBB» (HTML) |
| — | — | UNIQUE `uq_article_lang (article_id, lang)` |

### 2.4 Квизы

#### `quizzes`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `slug` | VARCHAR(160) | UNIQUE, индекс |
| `game` | VARCHAR(32) DEFAULT `mlbb` | Игра |
| `role` | VARCHAR(32) DEFAULT `''` | `roam` / `mid` / `jungle` / `exp` / `gold` (или `''`) |
| `cover_image` | VARCHAR(512) NULL | Обложка |
| `status` | VARCHAR(20) | `draft` / `published`, индекс |
| `created_at`, `updated_at` | TIMESTAMP DEFAULT now() | |
| — | — | Индекс `ix_quizzes_game_role (game, role)` |

#### `quiz_translations`
`id` PK, `quiz_id` FK → `quizzes.id`, `lang` VARCHAR(5), `title` VARCHAR(255), `description` VARCHAR(1000), `seo_text` TEXT DEFAULT `''`; UNIQUE `uq_quiz_lang (quiz_id, lang)`.

#### `quiz_questions`
`id` PK, `quiz_id` FK → `quizzes.id` (индекс `ix_quiz_questions_quiz_id`), `sort_order` INTEGER, `image` VARCHAR(512) NULL.

#### `quiz_question_translations`
`id` PK, `question_id` FK → `quiz_questions.id`, `lang` VARCHAR(5), `prompt` TEXT, `explanation` TEXT; UNIQUE `uq_quiz_question_lang (question_id, lang)`.

#### `quiz_options`
`id` PK, `question_id` FK → `quiz_questions.id` (индекс `ix_quiz_options_question_id`), `sort_order` INTEGER, `is_correct` BOOLEAN.

#### `quiz_option_translations`
`id` PK, `option_id` FK → `quiz_options.id`, `lang` VARCHAR(5), `text` VARCHAR(500); UNIQUE `uq_quiz_option_lang (option_id, lang)`.

#### `quiz_results`
`id` PK, `quiz_id` FK → `quizzes.id` (индекс `ix_quiz_results_quiz_id`), `sort_order` INTEGER, `min_correct` INTEGER, `max_correct` INTEGER — диапазон баллов → текст результата.

#### `quiz_result_translations`
`id` PK, `result_id` FK → `quiz_results.id`, `lang` VARCHAR(5), `title` VARCHAR(255), `body` TEXT; UNIQUE `uq_quiz_result_lang (result_id, lang)`.

### 2.5 Страницы и логи

#### `site_pages`
| Колонка | Тип | Ограничения / смысл |
|---------|-----|---------------------|
| `id` | INTEGER | PK |
| `slug` | VARCHAR(32) | `about` (`PAGE_SLUGS`) |
| `lang` | VARCHAR(8) | `ru` / `en` |
| `title` | VARCHAR(200) | `<title>` |
| `h1` | VARCHAR(200) | Заголовок страницы |
| `body` | TEXT | Основной текст |
| `blocks` | JSONB | Список блоков `[{kind: link|image|youtube, label, url, ...}]` (до 40) |
| `updated_at` | TIMESTAMP DEFAULT now() | |
| — | — | UNIQUE `uq_site_page_lang (slug, lang)` |

#### `login_attempts` и `registration_slots` — см. 2.1.

#### `alembic_version` — служебная таблица Alembic (одна строка с текущей ревизией).

## 3. Справочники (не в БД, в коде)

### 3.1 Игры, роли, ранги (`app/game_options.py`)

| Игра (slug) | Название | Роли `1`…`5` (EN) | Ранги (по возрастанию) |
|-------------|----------|-------------------|------------------------|
| `mlbb` | Mobile Legends: Bang Bang | Exp, Jungle, Mid, Gold, Roam | Warrior, Elite, Master, Grandmaster, Epic, Legend, Mythic, Mythic 1-24 stars, Mythical Honor, Mythical Glory, Mythical Immortal |
| `lol` | League of Legends | Top, Jungle, Mid, ADC, Support | Iron, Bronze, Silver, Gold, Platinum, Emerald, Diamond, Master, Grandmaster, Challenger |
| `wildrift` | Wild Rift | Top, Jungle, Mid, ADC, Support | Iron … Challenger, Sovereign |
| `dota2` | Dota 2 | Carry, Mid, Offlane, Soft support, Hard support | Herald, Guardian, Crusader, Archon, Legend, Ancient, Divine, Immortal, Immortal Top 1000, Immortal Top 100 |
| `aov` | Arena of Valor | Dark Slayer, Jungle, Mid, Abyssal, Roam | Bronze, Silver, Gold, Platinum, Diamond, Master, Conqueror, Grand Conqueror, Legendary Conqueror, Glorious Conqueror |
| `hok` | Honor of Kings | Clash, Jungle, Mid, Farm, Roam | Bronze, Silver, Gold, Platinum, Diamond, Starlight, King, High King, Glory, Mythic |
| `smite` | Smite | Solo, Jungle, Mid, Carry, Support | Bronze, Silver, Gold, Platinum, Diamond, Masters, Grandmaster |

У каждой роли есть `slug` (строка-число), `number`, `name_ru`, `name_en`. Справочник отдаётся фронтенду через `GET /api/profile/options`.

### 3.2 Регионы серверов (`app/server_regions.py`)

`SERVER_REGIONS = ("cis", "europe", "mena", "na", "sa", "sea", "ea", "oce")` + пустое значение «не указан».

### 3.3 Статусы пати / голоса

- `party_status`: `none`, `party`, `duo`, `trio`, `full`.
- `voice_chat`: `""` (не указано), `with`, `without`.

### 3.4 Контакты

Допустимые метки: `Telegram`, `Discord` (`_CONTACT_LABELS` в `profiles.py`), не более 2 контактов на профиль.

## 4. Миграции Alembic

Конфиг: `alembic.ini`, `alembic/env.py` (URL берётся из `get_settings().database_url`, метаданные — `Base.metadata` после импорта `app.models`). Применение: `alembic upgrade head` из каталога backend с активным venv.

| Ревизия | Файл | Что делает |
|---------|------|------------|
| `001_initial` | `001_initial.py` | Начальная схема: users, profiles, игры, статьи |
| `002_article_mlbb_example` | `002_article_mlbb_example.py` | `article_translations.mlbb_example` |
| `002_day4_auth_profiles` | `002_day4_auth_profiles.py` | username, `profile_edit_unlocked`, статус `draft`, `moderation_note` |
| `003_category_mlbb` | `003_category_mlbb.py` | Категория `mlbb` |
| `004_roles_contacts_thumbs` | `004_roles_contacts_thumbs.py` | Роли в `user_game_ranks`, заявки на контакты, `cover_thumb` статей |
| `005_auth_rate_limits` | `005_auth_rate_limits.py` | `registration_slots` и `login_attempts` |
| `006_token_version` | `006_token_version.py` | `users.token_version` для отзыва сессий |
| `007_quizzes` | `007_quizzes.py` | Таблицы квизов (вопросы, варианты, результаты, переводы) |
| `008_mlbb_quizzes` | `008_mlbb_quizzes.py` | `quizzes.game/role/cover_image`, индекс, заливка 100 MLBB-квизов из `app/data/mlbb_quizzes.json` (через `quiz_seed.seed_mlbb_quizzes`) |
| `009_email_and_seo` | `009_email_and_seo.py` | `email_tokens`, `email_verified`, `seo_text` квизов, резервные тестовые аккаунты |
| `010_public_test_users` | `010_public_test_users.py` | Аккаунты `tester11`…`tester20` (`test11@mobauniverse.com` … `test20@mobauniverse.com`, `email_verified = true`, пароль — хэш константы из миграции) для публичного списка |
| `011_quiz_covers` | `011_quiz_covers.py` | Обложки MLBB-квизов |
| `012_profile_vip` | `012_profile_vip.py` | `nav_count`, `nav_last_path`, `nav_last_at`, `vip_until` |
| `013_party_and_quiz_results` | `013_party_and_quiz_results.py` | `party_status`, `voice_chat`, таблица `user_quiz_results` |
| `014_quiz_cover_refresh` | `014_quiz_cover_refresh.py` | Повторное обновление обложек MLBB-квизов |
| `015_contacts_and_tests` | `015_contacts_and_tests.py` | Мягкое удаление заявок (`deleted_at`, статус `deleted`) и `show_quiz_results` |
| `016_site_pages` | `016_site_pages.py` | Таблица `site_pages` (About + Links, ru/en) |
| `017_profile_region` | `017_profile_region.py` | `server_region` в профиле |
| `018_about_copy` | `018_about_copy.py` | Тексты страницы «О сайте», удаление страницы Links |
| `019_list_indexes` | `019_list_indexes.py` | Индексы для публичных списков статей, квизов и профилей (down — возврат к `018_about_copy`) |

> **Нюанс:** в каталоге есть две ревизии с префиксом `002` (`002_article_mlbb_example` и `002_day4_auth_profiles`) — они независимы по назначению, порядок применения определяется `down_revision`, а не именем файла.

## 5. Скрипты наполнения

| Скрипт | Что делает | Демо-данные? | Защита |
|--------|------------|--------------|--------|
| `alembic upgrade head` | Схема + заливка 100 квизов (008) + служебные аккаунты (009/010) + обложки (011/014) + страница About | Нет (кроме технического набора квизов и `tester11..20`) | — |
| `scripts/seed.py` | admin (`ADMIN_PASSWORD`), Rootoss (`ROOTOSS_PASSWORD`), 9 категорий; статьи не добавляет | Нет | Не создаёт пользователей с встроенными паролями: без env-пароля админ/профиль не создаются |
| `scripts/seed_demo.py` | 10 статей (по одной на категорию, включая новую `items`) и 9 пользователей `demo1..demo9@example.com` | **Да, только локально** | `_assert_local_database()` — host БД обязан быть `localhost` / `127.0.0.1` / `::1`, иначе `SystemExit`. Не вызывается из `seed.py`, `reset_db.py`, миграций, `Dockerfile`, `docker-compose.yml` |
| `scripts/reset_db.py` | `drop_all` → `create_all` → `stamp head` → `seed()` | Нет (только базовый seed) | — |
| `scripts/set_password.py` | Меняет пароль по `EMAIL`/`NEW_PASSWORD`, поднимает `token_version` | — | — |
| `scripts/replace_staff_profiles.py` | Пересоздаёт staff-профили ids 3–22 (`tester3..22@mobauniverse.com`, пароль `10203040`) | Служебный | Только вручную |

## 6. Локальные демо-данные (`seed_demo.py`)

### 6.1 Демо-пользователи

Все: роль `user`, пароль `demo12345` (bcrypt), `email_verified = true`, `profile_edit_unlocked = true`, профиль `approved`, `is_public = true`, `show_quiz_results = true`, `moderation_note = ""`. В локальной БД они получают id 24–32 (после admin=1 и др. служебных записей).

| Email | Username | Ник | Игра / ранг | Роли | Регион | Пати | Голос | Контакты | VIP |
|-------|----------|-----|-------------|------|--------|------|-------|----------|-----|
| demo1@example.com | shadowfox | ShadowFox | MLBB — Mythical Honor | 2, 3 | cis | duo | with | Telegram (public), Discord (private) | — |
| demo2@example.com | lunawave | LunaWave | MLBB — Mythical Glory | 5 | europe | full | with | Telegram (public) | — |
| demo3@example.com | ironpanda | IronPanda | Dota 2 — Divine | 3, 2 | cis | trio | with | Discord (public) | — |
| demo4@example.com | zephyr | Zephyr | LoL — Diamond | 4, 3 | europe | party | without | Telegram (private), Discord (public) | — |
| demo5@example.com | mirage | Mirage | Wild Rift — Master | 1 | mena | party | without | Telegram (public) | — |
| demo6@example.com | kraken | Kraken | MLBB — Mythic 1-24 stars | 2 | sea | duo | with | Discord (public) | — |
| demo7@example.com | nova | Nova | Honor of Kings — King | 3, 4 | ea | party | with | Telegram (public), Discord (public) | — |
| demo8@example.com | raven | Raven | AoV — Conqueror | 4 | na | party | with | Telegram (public) | +7 дней (`vip_days: 7`) |
| demo9@example.com | tundra | Tundra | Smite — Diamond | 5, 2 | oce | none | without | Discord (private) | — |

Для каждого создаётся `UserGameRank` (`roles` — JSON-массив строк), `social_links` — список контактов, `telegram_url` — URL Telegram-контакта (если есть). У Raven `vip_until = now + 7 дней`.

### 6.2 Демо-статьи

Все: `status = published`, автор — admin, `cover_thumb = NULL` (вычисляется на лету), переводы `ru` и `en` с `title`, `excerpt`, `content` (HTML: `h2`, `ul/li`, `[[img src=... w= h= alt=...]]`), `mlbb_example`.

| Slug | Категория | Обложка | Тема |
|------|-----------|---------|------|
| `how-to-climb-to-mythic` | `ranks` | `/images/season-07.png` | Как подняться до Мифика |
| `how-to-review-replays` | `replays` | `/images/replay-04.png` | Как разбирать реплеи |
| `mlbb-roles-guide` | `roles` | `/images/roles-03.png` | Роли в MLBB |
| `ranked-hero-pool` | `heroes` | `/images/mainrole-01.png` | Пул героев для ранкеда |
| `macro-rotations-and-timings` | `macro` | `/images/minimap-06.png` | Ротации и тайминги |
| `controlling-tilt` | `mental` | `/images/tilt-08.png` | Контроль тильта |
| `draft-picks-and-bans` | `draft` | `/images/pool-05.png` | Пики и баны в драфте |
| `first-steps-mlbb` | `beginners` | `/images/article-9.png` | Первые шаги в MLBB |
| `mlbb-patch-adaptation` | `mlbb` | `/images/article-10.png` | Адаптация к патчам MLBB |
| `item-builds-guide` | `items` | `/images/gold-items.jpg` | Сборки предметов |

### 6.3 Идемпотентность и очистка

- Повторный `python scripts/seed_demo.py`: статья ищется по `slug` и обновляется (переводы удаляются и создаются заново); пользователь ищется по `email` и обновляется (пароль перехэшируется на `demo12345`, `game_ranks` очищаются и заполняются заново); категория `items` создаётся или обновляется.
- `python scripts/seed_demo.py --purge`: удаляет демо-статьи по slug, демо-пользователей по email (каскадно их профили/токены) и категорию `items`, только если в ней не осталось статей. Пользователи и статьи, созданные не этим скриптом, не затрагиваются.

## 7. Особенности данных

- **Мягкое удаление заявок:** `contact_requests.status = 'deleted'` + `deleted_at`; физическая чистка записей старше 30 дней выполняется при обращении к `GET /api/me/contacts` и `POST /api/users/{id}/contact-request`.
- **Приватность контактов:** в `social_links` хранятся и публичные, и приватные контакты; публично отдаются только `is_public = true`, а непубличные открываются только по принятой заявке (`accepted`).
- **Отзыв сессий:** изменение `users.token_version` инвалидирует все JWT (logout, reset-password, `set_password.py`).
- **Квизы:** 100 MLBB-квизов (по 20 на роль), у каждого 8–10 вопросов, 2–4 варианта, `is_correct` у опций, 3 диапазона результатов (например `0–3`, `4–6`, `7–8`).
- **Резервные staff-аккаунты:** миграция 010 создаёт `tester11..tester20@mobauniverse.com`; в локальной среде после ручной чистки они удалены (в публичном каталоге видны только `rootoss` и 9 демо-игроков — всего 10 анкет).
- **Кодировка и часовые пояса:** все временные метки в UTC (`func.now()`), день для лимита регистрации — по Москве; в JSON — ISO 8601.
