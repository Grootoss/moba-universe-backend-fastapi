# HTTP API — полный справочник

Базовый URL локально: `http://127.0.0.1:8000` (через Vite dev-прокси: `http://localhost:5173`). В production: `https://mobauniverse.com` (nginx проксирует `/api`, `/health`, `/sitemap.xml`, `/robots.txt`, `/feed.xml`, `/seo/...` на backend `127.0.0.1:8000`).

## Общие правила

- **Формат:** JSON (`application/json`), кроме `robots.txt`, `sitemap.xml`, `feed.xml`, `/seo/page/...` и файла IndexNow-ключа.
- **Ошибки:** FastAPI-формат `{"detail": "..."}`; для ошибок валидации Pydantic (422) `detail` — массив объектов `{loc, msg, type}`.
- **Аутентификация:** `Authorization: Bearer <access_token>` (JWT HS256). Access-токен живёт 30 минут, refresh — 14 дней. Фронтенд хранит токены в `localStorage` и автоматически обновляет access через `POST /api/auth/refresh` при 401.
- **Роли:** `user`, `moderator`, `admin`. Все `/api/admin/*` требуют `admin` (и, если настроен `ADMIN_ALLOW_IPS`, разрешённый IP).
- **Версионирование токенов:** `POST /api/auth/logout` и `POST /api/auth/reset-password` увеличивают `users.token_version`; все ранее выданные токены этого пользователя сразу получают `401`.
- **Язык:** параметр `lang` (`ru`/`en`); значения вне `{ru, en}` обычно трактуются как `ru`.
- **Swagger:** при `EXPOSE_API_DOCS=1` доступны `/docs`, `/redoc`, `/openapi.json` (полная машиночитаемая спецификация всех 55 маршрутов). Ниже — справочник по эндпоинтам.

### Служебные вне-API эндпоинты

| Метод и путь | Ответ |
|--------------|-------|
| `GET /health` | `200 {"status": "ok"}` |
| `GET/HEAD /robots.txt` | `text/plain` (см. раздел «SEO») |
| `GET/HEAD /sitemap.xml` | `application/xml` |
| `GET/HEAD /feed.xml` | `application/rss+xml` (RSS 2.0) |
| `GET /7f3a9c2e1b84d056a4e8c17b90d2f6a3.txt` | тело ключа IndexNow |
| `GET /seo/page/{lang}` | crawler-HTML главной (`ru`/`en`) |
| `GET /seo/page/{lang}/evergreen` | crawler-HTML хаба гайдов |
| `GET /seo/page/{lang}/evergreen/{slug}` | crawler-HTML статьи |

---

## 1. Auth — `/api/auth`

### `POST /api/auth/register`

Регистрация. Тело `RegisterIn`:

| Поле | Тип | Обяз. | Описание |
|------|-----|-------|----------|
| `email` | EmailStr | да | Email (уникальный) |
| `username` | str | да | Логин (уникальный) |
| `password` | str | да | Пароль |
| `password_confirm` | str | да | Повтор пароля (должен совпадать) |
| `privacy_consent` | bool | да | Согласие с политикой (должно быть `true`) |
| `lang` | str | нет (`ru`) | Язык письма-подтверждения (`ru`/`en`) |

Ответ `201`: `MessageOut {"detail": "..."}` — «Confirmation email sent». На email уходит письмо со ссылкой `/ru|en/verify-email?token=...` (токен действует 24 часа). Пока email не подтверждён, вход невозможен (`403 "Email is not confirmed"`).

Ошибки: `409` — email или username заняты; `422` — ошибки валидации; `429 "Only one account per day from this IP"` с `Retry-After` (секунды до полуночи МСК) — вторая регистрация с того же IP за день; `503 "Confirmation email could not be sent"` — SMTP не смог доставить письмо.

Особенность: повторная регистрация на **неподтверждённый** email с тем же паролем не создаёт дубль, а переотправляет письмо подтверждения (новый токен).

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","username":"user1","password":"secret12345","password_confirm":"secret12345","privacy_consent":true,"lang":"ru"}'
```

### `POST /api/auth/verify-email`

Тело `EmailTokenIn {token}`. Ответ `200 MessageOut "Email confirmed"`.
Ошибки: `400` — токен неизвестен, уже использован или истёк.

### `POST /api/auth/resend-verification`

Тело `ForgotPasswordIn {email, lang?}`. Ответ всегда одинаковый (`200 MessageOut`) — не раскрывает, существует ли аккаунт. Если пользователь есть и не подтверждён — отправляет новое письмо (старые неиспользованные токены подтверждения помечаются использованными).

### `POST /api/auth/forgot-password`

Тело `ForgotPasswordIn {email, lang?}`. Ответ всегда одинаковый (`200 MessageOut`). Если пользователь есть — письмо со ссылкой `/ru|en/reset-password?token=...` (токен 2 часа).

### `POST /api/auth/reset-password`

Тело `PasswordResetIn {token, password, password_confirm}`. Ответ `200 MessageOut "Password updated"`. Токен одноразовый; после успеха `token_version += 1` (все сессии разлогинены) и `email_verified = true`.
Ошибки: `400` — невалидный/использованный/просроченный токен; `422` — пароли не совпадают.

### `POST /api/auth/login`

Тело `LoginIn {email, password}`. Ответ `200 TokenOut`:

```json
{ "access_token": "<jwt>", "refresh_token": "<jwt>", "token_type": "bearer" }
```

Ошибки:
- `429 "Too many login attempts"` + `Retry-After: 900` — >5 неудач на email или >30 на IP за 15 минут;
- `401 "Invalid email or password"` — неверный email или пароль (для несуществующего email тоже выполняется bcrypt-проверка dummy-хэша, чтобы время ответа не отличалось);
- `403 "Email is not confirmed"` — email не подтверждён.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@mobauniverse.com","password":"admin12345"}'
```

### `POST /api/auth/refresh`

Тело `RefreshIn {refresh_token}`. Ответ `200 TokenOut` — новая пара access/refresh.
Ошибки: `401 "Refresh token required"` (пустое поле), `401 "Invalid refresh token"` (не refresh-токен, плохая подпись, истёк, `ver` не совпал, пользователь удалён).

### `POST /api/auth/logout`

Требует access-токен. `token_version += 1`. Ответ `204 No Content`.

### `GET /api/auth/me`

Требует access-токен. Ответ `200 UserOut`:

```json
{ "id": 1, "email": "admin@mobauniverse.com", "username": "admin", "role": "admin", "profile_edit_unlocked": true }
```

Ошибки: `401 "Not authenticated"` / `401 "Invalid token"` / `401 "Access token required"` / `401 "User not found"`.

### `GET /api/auth/admin-check`

Требует роль `admin`. Ответ `200 {"ok": true}`; иначе `403 "Admin only"` (или `401`).

---

## 2. Гайды (evergreen) — `/api/evergreen`

### `GET /api/evergreen/categories`

Ответ `200 CategoryOut[]`:

```json
[
  { "slug": "ranks", "name_ru": "Ранги", "name_en": "Ranks" },
  ...
  { "slug": "mlbb", "name_ru": "MLBB", "name_en": "MLBB" }
]
```

Категория `mlbb` гарантированно существует (создаётся при необходимости). В локальной БД с демо-данными добавляется 10-я категория `items` (`Предметы` / `Items`).

### `GET /api/evergreen/articles`

Список опубликованных статей. Заголовок ответа `Cache-Control: public, max-age=60`.

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `lang` | str | `ru` | Язык карточек (`ru`/`en`, иное → `ru`) |
| `q` | str? | — | Поиск без учёта регистра по `title`, `excerpt`, `content`, `mlbb_example` (только в активном языке) |
| `category` | str? | — | Фильтр по slug категории |
| `page` | int ≥1 | `1` | Страница |
| `page_size` | int 1…100 | `50` | Размер страницы |
| `paginated` | bool | `false` | `true` → `{items, total, page, page_size}`; `false` → плоский массив |

Элемент `ArticleCardOut`:

```json
{
  "id_article": 12,
  "slug": "how-to-climb-to-mythic",
  "category": "ranks",
  "cover_image": "/images/season-07.png",
  "cover_thumb": "/images/thumbs/season-07.jpg",
  "title": "Как подняться до Мифика",
  "excerpt": "...",
  "created_at": "2026-12-17T10:00:00Z",
  "updated_at": "2026-12-17T10:00:00Z"
}
```

Сортировка — `id_article DESC`. Если перевода на `lang` нет, `title = slug`, `excerpt = ""`.

```bash
curl "http://127.0.0.1:8000/api/evergreen/articles?lang=ru&paginated=true&page=1&page_size=6&category=ranks"
```

### `GET /api/evergreen/articles/{slug}/related`

Параметры: `lang` (`ru`), `limit` 1…8 (`4`). Ответ `200 ArticleCardOut[]` — до `limit` случайных других опубликованных статей. `Cache-Control: no-store`.

### `GET /api/evergreen/articles/{slug}`

Параметр `lang` опционален. Заголовок `Cache-Control: public, max-age=60`.

- **С `lang` (`ru`/`en`)** — плоский `ArticleListItemOut`:

```json
{
  "id_article": 12,
  "slug": "how-to-climb-to-mythic",
  "category": "ranks",
  "cover_image": "/images/season-07.png",
  "cover_thumb": "/images/thumbs/season-07.jpg",
  "title": "Как подняться до Мифика",
  "excerpt": "...",
  "text": "<h2>...</h2><figure class=\"article-picture\"><picture>...</picture></figure>",
  "translations": null,
  "created_at": "...",
  "updated_at": "..."
}
```

Перевод выбирается по цепочке запрошенный язык → `en` → `ru`; если переводов нет — `404 "Translation not found"`. Поле `mlbb_example` в плоский ответ не включается.

- **Без `lang` (или `lang` не `ru`/`en`)** — многоязычный вид:

```json
{
  "id_article": 12,
  "slug": "how-to-climb-to-mythic",
  "category": "ranks",
  "cover_image": "/images/season-07.png",
  "cover_thumb": "/images/thumbs/season-07.jpg",
  "title": null,
  "excerpt": null,
  "text": null,
  "translations": {
    "ru": { "title": "...", "excerpt": "...", "text": "<очищенный HTML>", "mlbb_example": "<очищенный HTML>" },
    "en": { "title": "...", "excerpt": "...", "text": "<очищенный HTML>", "mlbb_example": "<очищенный HTML>" }
  },
  "created_at": "...",
  "updated_at": "..."
}
```

`text` и `mlbb_example` проходят через `clean_article_html`: `[[img src=/images/x.png w=1280 h=720 alt=...]]` разворачивается в `<figure class="article-picture"><picture>` с `promo/mobile|tablet|desktop`, опасные теги/атрибуты вырезаются.

Ошибки: `404 "Article not found"` (нет статьи или статус ≠ `published`).

---

## 3. Профиль, игроки, контакты, VIP

### `GET /api/profile/options`

Справочник для форм кабинета. Ответ `200 GameOptionsOut`:

```json
{
  "games": [
    {
      "slug": "mlbb",
      "name_ru": "Mobile Legends: Bang Bang",
      "name_en": "Mobile Legends: Bang Bang",
      "roles": [ { "slug": "1", "number": 1, "name_ru": "Роль 1 ...", "name_en": "Role 1 ..." }, ... ],
      "ranks": ["Warrior", "Elite", "...", "Mythical Immortal"]
    },
    ...
  ],
  "ranks": { "mlbb": [...], "lol": [...], ... },
  "roles": { "mlbb": [ ... ], ... }
}
```

Игры: `mlbb`, `lol`, `wildrift`, `dota2`, `aov`, `hok`, `smite`. У каждой игры 5 ролей (`"1"`…`"5"`).

### `POST /api/me/visits` (auth)

Тело `VisitIn {path}`. Ответ `200 VisitOut {nav_count, is_vip, vip_until}`.

Считаются только локализованные пути (`/ru`, `/en`, `/ru/...`, `/en/...`; не `/admin*`, без `\`, длина ≤255). Повтор того же пути подряд не увеличивает счётчик. На 10-м переходе `nav_count` сбрасывается в 0, а `vip_until = max(now, vip_until) + 24 ч`. `is_vip = vip_until > now`.

### `GET /api/me/profile?lang=` (auth)

Ответ `200 OwnProfileOut`:

```json
{
  "id": 24,
  "user_id": 24,
  "nickname": "ShadowFox",
  "bio": "...",
  "telegram_url": "https://t.me/shadowfox",
  "social_links": { "...": "..." },
  "contacts": [ { "label": "Telegram", "url": "https://t.me/shadowfox", "is_public": true } ],
  "games": [ { "game": "mlbb", "rank": "Mythical Honor", "roles": ["2", "3"], "sort_order": 0 } ],
  "moderation_status": "approved",
  "is_public": true,
  "contact_status": null,
  "is_vip": false,
  "party_status": "duo",
  "server_region": "cis",
  "voice_chat": "with",
  "quiz_results": [ { "slug": "mlbb-roam", "game": "mlbb", "role": "roam", "title": "...", "score": 14, "total": 20 } ],
  "moderation_note": "",
  "profile_edit_unlocked": true,
  "can_edit": true,
  "show_quiz_results": true
}
```

Если профиля ещё нет, он создаётся как черновик с `nickname = username`. `can_edit = false` при статусе `pending` (если профиль не разблокирован админом).

### `PUT /api/me/profile?lang=` (auth)

Тело `ProfileUpdateIn`:

| Поле | Тип | Обяз. | Описание |
|------|-----|-------|----------|
| `nickname` | str | да | Ник (после trim не пустой) |
| `bio` | str | нет (`""`) | О себе |
| `telegram_url` | str? | нет | Telegram-ссылка (легаси-поле; синхронизируется с контактами) |

Ответ `200 OwnProfileOut`. Если профиль был `approved`, он уходит на повторную модерацию: `moderation_status = "pending"`, `is_public = false`, `moderation_note = ""`. Для статуса `pending` (и `profile_edit_unlocked = false`) редактирование запрещено (`400`). Игры/пати/контакты при этом не затрагиваются.

### `PUT /api/me/profile/games` (auth)

Тело `ProfileGamesUpdateIn {games: [GameRankIn]}`:

```json
{ "games": [ { "game": "mlbb", "rank": "Mythical Honor", "roles": ["2", "3"], "sort_order": 0 } ] }
```

`game` — slug из справочника, `rank` — из списка рангов этой игры, `roles` — slug'и ролей (например `["2","3"]`), `sort_order` — порядок вывода. Полная замена списка; сохраняется сразу, без модерации. Ответ `200 OwnProfileOut`. Ошибки: `400`/`422` при недопустимой игре/ранге/роли, `400` при дубле игры.

### `PUT /api/me/profile/party` (auth)

Тело `ProfilePartyIn`:

| Поле | Допустимые значения |
|------|---------------------|
| `party_status` | `none`, `party`, `duo`, `trio`, `full` |
| `server_region` | `""`, `cis`, `europe`, `mena`, `na`, `sa`, `sea`, `ea`, `oce` |
| `voice_chat` | `""`, `with`, `without` |

Сохраняется сразу. Ответ `200 OwnProfileOut`.

### `PUT /api/me/profile/contacts` (auth)

Тело `ProfileContactsUpdateIn {contacts: [SocialLinkIn]}`:

```json
{ "contacts": [ { "label": "Telegram", "url": "https://t.me/shadowfox", "is_public": true } ] }
```

Не более 2 контактов; `label` — только `Telegram` или `Discord` (регистр нормализуется); `url` — http(s)-ссылка; `is_public` — показывать ли контакт в публичной анкете и открывать ли по заявке. Хранится в `user_profiles.social_links` (список), `telegram_url` дублирует Telegram-ссылку. Ответ `200 OwnProfileOut`. Ошибка `400` при >2 контактах, недопустимой метке или неверном URL.

### `POST /api/me/profile/submit` (auth)

Отправка на модерацию (`draft`/`rejected` → `pending`). Ответ `200 OwnProfileOut`.
Ошибки: `400 "Nickname is required"` — пустой ник; `400 "Already submitted for review"` — уже на модерации.

### `POST /api/me/profile/cancel` (auth)

Отмена рассмотрения (`pending` → `draft`). Ответ `200 OwnProfileOut`. Ошибка: `400 "Nothing to cancel"`.

### `PUT /api/me/profile/tests?lang=` (auth)

Тело `ProfileTestsIn {show_quiz_results: bool}` — показывать ли результаты тестов в публичном профиле. Ответ `200 OwnProfileOut` (с `quiz_results` при `show_quiz_results = true`).

### `GET /api/users`

Публичный каталог игроков (только `approved` + `is_public = true`, без `admin`/`moderator`). `Cache-Control: public, max-age=30`.

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `page` | int ≥1 | `1` | Страница |
| `page_size` | int 1…100 | `20` | Размер страницы |
| `q` | str ≤80 | — | Поиск по нику |
| `game` | str | — | Slug игры (например `mlbb`) |
| `rank` | str ≤80 | — | Точное название ранга |
| `role` | str | — | Slug роли (`"1"`…`"5"`) |
| `party` | str | — | `none`, `party`, `duo`, `trio`, `full` |
| `region` | str | — | Код региона сервера |
| `voice` | str | — | `with` или `without` |

Фильтры `game/rank/role` применяются к одной записи об игрe (одновременно должна существовать игра с такими рангом и ролью). Неизвестные значения `party/region/voice` игнорируются. Ответ `200 PublicProfilePageOut`:

```json
{
  "items": [
    {
      "user_id": 25,
      "nickname": "ShadowFox",
      "games": [ { "game": "mlbb", "rank": "Mythical Honor", "roles": ["2","3"], "sort_order": 0 } ],
      "is_vip": false,
      "party_status": "duo",
      "server_region": "cis",
      "voice_chat": "with"
    }
  ],
  "total": 10,
  "page": 1,
  "page_size": 20
}
```

Сортировка по `user_id`.

### `GET /api/users/{user_id}?lang=`

Публичная анкета. Ответ `200 PublicProfileOut` (поля как в `OwnProfileOut`, но без `email`/`username`/`can_edit`/`moderation_note`/`profile_edit_unlocked`/`show_quiz_results`): `id`, `user_id`, `nickname`, `bio`, `telegram_url`, `social_links`, `contacts` (только `is_public = true`), `games`, `moderation_status`, `is_public`, `contact_status`, `is_vip`, `party_status`, `server_region`, `voice_chat`, `quiz_results`.

`contact_status` для авторизованного зрителя: `null`, `"pending"`, `"accepted"`, `"declined"` или `"none"` — статус заявки от текущего пользователя к этому игроку. Ответы квизов показываются только при `show_quiz_results = true`. Ошибка: `404`, если пользователь не найден или профиль не опубликован.

### Заявки на контакты (auth)

| Метод и путь | Описание | Ответ |
|--------------|----------|-------|
| `POST /api/users/{user_id}/contact-request` | Создать/переоткрыть заявку на контакты игрока | `200 ContactUserOut` |
| `GET /api/me/contacts?view=&page=` | Список заявок: `view` = `unapproved` (по умолчанию, входящие ожидающие) / `approved` (входящие принятые) / `deleted` (входящие удалённые) / `sent` (исходящие); размер страницы 20 | `200 ContactPageOut` |
| `POST /api/me/contacts/{request_id}/accept` | Принять входящую заявку (только адресат) | `200 ContactUserOut` |
| `POST /api/me/contacts/{request_id}/decline` | Отклонить входящую заявку (только адресат) | `200 ContactUserOut` |
| `DELETE /api/me/contacts/{request_id}` | Удалить заявку (любая из сторон) → статус `deleted`, `deleted_at = now` | `200 ContactUserOut` |

`ContactUserOut`:

```json
{
  "request_id": 3,
  "user_id": 25,
  "nickname": "ShadowFox",
  "direction": "outgoing",
  "status": "pending",
  "contacts": null
}
```

- `direction`: `outgoing` (зритель — отправитель) или `incoming`.
- `contacts`: заполняется **только** для исходящей заявки в статусе `accepted` — массив контактов цели (публичных и непубличных).
- Ошибки: `400 "Cannot request your own contacts"`; `404 "User not found"`; `404 "Request not found"` (заявка не адресована текущему пользователю или не существует); `400 "Request is deleted"` (accept/decline удалённой заявки); `400 "invalid contact view"`.
- Удалённые заявки физически чистятся через 30 дней (`_purge_deleted_contacts`).

---

## 4. Квизы — публичные `/api/quizzes` и админские `/api/admin/quizzes`

### `GET /api/quizzes?lang=&game=&role=`

Опубликованные квизы. Параметры: `lang` (`ru`), `game` (например `mlbb`), `role` (`roam|mid|jungle|exp|gold`). Ответ `200 QuizCardOut[]`:

```json
{
  "slug": "mlbb-roam",
  "game": "mlbb",
  "role": "roam",
  "cover_image": "/images/quiz/mlbb.svg",
  "cover_thumb": "/images/quiz/mlbb.svg",
  "title": "Тест по роли Roam",
  "question_count": 20
}
```

### `GET /api/quizzes/{slug}/preview?lang=`

Ответ `200 QuizPreviewOut`: `slug`, `game`, `role`, `cover_image`, `cover_thumb`, `title`, `description`, `seo_text`, `question_count`. `404` для несуществующего/неопубликованного.

### `GET /api/quizzes/{slug}?lang=`

Ответ `200 QuizPublicOut`:

```json
{
  "slug": "mlbb-roam",
  "game": "mlbb",
  "role": "roam",
  "title": "Тест по роли Roam",
  "description": "...",
  "questions": [
    {
      "id": 101,
      "image": null,
      "prompt": "Где чаще всего стоит Vision-вард на старте?",
      "multiple": false,
      "options": [ { "id": 1001, "text": "..." }, { "id": 1002, "text": "..." } ]
    }
  ]
}
```

`multiple = true` — у вопроса несколько правильных вариантов (в UI — чекбоксы).

### `POST /api/quizzes/{slug}/submit`

Тело `QuizSubmitIn`:

```json
{
  "lang": "ru",
  "answers": [
    { "question_id": 101, "option_ids": [1002] },
    { "question_id": 102, "option_ids": [2001, 2003] }
  ]
}
```

Ответ `200 QuizSubmitOut`:

```json
{
  "score": 17,
  "total": 20,
  "result": { "title": "Отличный результат", "body": "..." },
  "questions": [
    {
      "id": 101,
      "image": null,
      "prompt": "Где чаще всего стоит Vision-вард на старте?",
      "explanation": "...",
      "correct": true,
      "options": [ { "id": 1001, "text": "...", "is_correct": false, "selected": false },
                   { "id": 1002, "text": "...", "is_correct": true, "selected": true } ]
    }
  ]
}
```

- Балл за вопрос = 1 только при точном совпадении множества выбранных опций с множеством правильных.
- `result` — первый `QuizResult` с `min_correct <= score <= max_correct`, иначе `null`.
- Опции, не отмеченные пользователем, тоже возвращаются (для разбора); `answers` может быть неполным (пропущенные вопросы считаются неверными).
- Если передан `Authorization: Bearer <access>` — результат сохраняется пользователю (`_remember_score`, лучший/последний результат на пару пользователь-квиз) и будет виден в его профиле при `show_quiz_results = true`.
- Ошибки: `404` — квиз не найден/не опубликован; `400 "Unknown question"`; `400 "Question answered twice"`; `400 "Unknown answer"` (опция не принадлежит вопросу/не существует).

### Админские квизы (`/api/admin/quizzes`, `require_admin`)

| Метод и путь | Тело | Ответ |
|--------------|------|-------|
| `GET /api/admin/quizzes?page=&page_size=` | — | `200 QuizAdminPageOut {items: QuizAdminCardOut[], total, page, page_size}`; `QuizAdminCardOut`: `id, slug, status, game, role, title_ru, title_en, question_count` (по умолчанию `page_size=20`, максимум 100) |
| `POST /api/admin/quizzes` | `QuizWriteIn` | `201 QuizAdminOut`; дубль slug → `409 "A test with this slug already exists"` |
| `GET /api/admin/quizzes/{quiz_id}` | — | `200 QuizAdminOut`; `404` |
| `PUT /api/admin/quizzes/{quiz_id}` | `QuizWriteIn` | `200 QuizAdminOut`; полная замена переводов, вопросов, опций, результатов |
| `DELETE /api/admin/quizzes/{quiz_id}` | — | `204` |

`QuizWriteIn`:

```json
{
  "slug": "mlbb-roam",
  "status": "published",
  "game": "mlbb",
  "role": "roam",
  "cover_image": "/images/quiz/mlbb.svg",
  "translations": {
    "ru": { "title": "...", "description": "...", "seo_text": "..." },
    "en": { "title": "...", "description": "...", "seo_text": "..." }
  },
  "questions": [
    {
      "image": null,
      "translations": { "ru": { "prompt": "...", "explanation": "..." }, "en": { "prompt": "...", "explanation": "..." } },
      "options": [
        { "is_correct": false, "translations": { "ru": { "text": "..." }, "en": { "text": "..." } } },
        { "is_correct": true,  "translations": { "ru": { "text": "..." }, "en": { "text": "..." } } }
      ]
    }
  ],
  "results": [
    {
      "min_correct": 0,
      "max_correct": 9,
      "translations": { "ru": { "title": "Новичок", "body": "..." }, "en": { "title": "Beginner", "body": "..." } }
    }
  ]
}
```

`QuizAdminOut`: `id, slug, status, game, role, cover_image, cover_thumb, question_count, translations, questions[{image, translations, options[{is_correct, translations}]}], results[{min_correct, max_correct, translations}]`.

---

## 5. Админка — профили, статьи, категории (`/api/admin`, `require_admin`)

### Профили

| Метод и путь | Описание |
|--------------|----------|
| `GET /api/admin/profiles?page=&page_size=` | `AdminProfilePageOut {items: AdminProfileOut[], total, page, page_size}` (по умолчанию 20, максимум 100); включает все статусы модерации |
| `POST /api/admin/profiles/{user_id}/unlock` | `profile_edit_unlocked = true` → `AdminProfileOut`; `404` если профиля нет |
| `PATCH /api/admin/profiles/{user_id}` | Модерация; тело `ProfileModerateIn`, ответ `AdminProfileOut`; `404` если профиля нет |

`ProfileModerateIn`:

| Поле | Тип | Описание |
|------|-----|----------|
| `moderation_status` | str | `draft` / `pending` / `approved` / `rejected`; иначе `400 "Invalid moderation_status"` |
| `is_public` | bool? | Явно задать публичность; при `rejected` принудительно `false`, при `approved` — `true` (если не передан) |
| `moderation_note` | str? | Комментарий модератора; для `rejected` обязателен непустой (иначе `400`); при `approved` очищается |

`AdminProfileOut`: `id, user_id, nickname, bio, telegram_url, social_links, contacts, games, moderation_status, is_public, contact_status, is_vip, party_status, server_region, voice_chat, quiz_results, email, username, moderation_note, profile_edit_unlocked`.

### Статьи

| Метод и путь | Описание |
|--------------|----------|
| `GET /api/admin/articles?page=&page_size=&status=` | `ArticleAdminPageOut {items: ArticleAdminOut[], total, page, page_size}`; `status` — опциональный фильтр (`draft`/`published`); `page_size` по умолчанию 20 (максимум 100) |
| `POST /api/admin/articles` | Создать статью (`ArticleCreateIn`) → `ArticleAdminOut`; дубль slug → `400 "Slug already exists"` |
| `GET /api/admin/articles/{article_id}` | `ArticleAdminOut`; `404 "Article not found"` |
| `PUT /api/admin/articles/{article_id}` | Обновить (`ArticleUpdateIn`, все поля опциональны) → `ArticleAdminOut` |
| `PATCH /api/admin/articles/{article_id}` | То же, частичное обновление → `ArticleAdminOut` |
| `DELETE /api/admin/articles/{article_id}` | `204`; `404 "Article not found"` |

`ArticleCreateIn`:

```json
{
  "slug": "new-guide",
  "category_slug": "ranks",
  "status": "published",
  "cover_image": "/images/guide.png",
  "cover_thumb": null,
  "translations": {
    "ru": { "title": "...", "excerpt": "...", "content": "<h2>...</h2>", "mlbb_example": "..." },
    "en": { "title": "...", "excerpt": "...", "content": "<h2>...</h2>", "mlbb_example": "..." }
  }
}
```

- `status` по умолчанию `published`.
- `cover_thumb` вычисляется из `cover_image` (`derive_cover_thumb`), если не передан.
- `content` и `mlbb_example` очищаются `clean_article_html` при сохранении/отдаче.
- `ArticleUpdateIn`: те же поля, все опциональны; `translations` — словарь `lang → TranslationIn` (переданные языки заменяются).
- `ArticleAdminOut`: `id, slug, status, category, cover_image, cover_thumb, title_ru, title_en, excerpt_ru, excerpt_en, content_ru, content_en, mlbb_example_ru, mlbb_example_en`.
- При создании/обновлении **опубликованной** статьи запускается фоновый IndexNow-пинг (только для `https://mobauniverse.com`).

### `GET /api/admin/categories`

Ответ `200 CategoryOut[]` (все категории, включая созданные в демо-режиме).

---

## 6. Страница «О сайте» — `/api/pages` и `/api/admin/pages`

### `GET /api/pages/{slug}?lang=`

Допустимый `slug` — `about`. `lang` (`ru`/`en`, по умолчанию `ru`). Ответ `200 SitePageOut`:

```json
{
  "slug": "about",
  "lang": "ru",
  "title": "О сайте",
  "h1": "О проекте Moba Universe",
  "body": "текст...",
  "blocks": [
    { "kind": "link", "label": "Telegram", "url": "https://t.me/..." },
    { "kind": "image", "label": "", "url": "/images/..." },
    { "kind": "youtube", "label": "Обзор", "url": "https://www.youtube.com/watch?v=..." }
  ]
}
```

Ошибки: `404 "Page not found"` (неизвестный slug или нет строки для языка).

### `GET /api/admin/pages/{slug}` (admin)

Ответ `200 SitePageAdminOut {slug, copies: [SitePageCopy]}`:

```json
{
  "slug": "about",
  "copies": [
    { "lang": "ru", "title": "...", "h1": "...", "body": "...", "blocks": [ { "kind": "link", "label": "...", "url": "..." } ] },
    { "lang": "en", "title": "...", "h1": "...", "body": "...", "blocks": [] }
  ]
}
```

### `PUT /api/admin/pages/{slug}` (admin)

Тело `SitePageAdminIn {copies: [SitePageCopyIn {lang, title, h1, body, blocks: [PageBlockIn {kind, label, url}]}]}`.

- Обязательно наличие ровно двух копий: `ru` и `en`, иначе `422 "both ru and en copies are required"`.
- `blocks`: не более 40; `kind` ∈ `link`, `image`, `youtube`; для `youtube` извлекается `youtube_id` из URL (`watch?v=`, `youtu.be/`, `embed/`, `shorts/`), иначе `422` с пояснением.
- Пустые `title`/`h1` не затирают текущие значения.

Ответ `200 SitePageAdminOut`.

---

## 7. Почтовый ящик админки — `/api/admin/mailbox` (admin)

| Метод и путь | Параметры / тело | Ответ |
|--------------|------------------|-------|
| `GET /api/admin/mailbox` | `page` ≥1 (`1`), `page_size` 1…50 (`20`), `folder` = `inbox`/`sent` | `200 MailPage` |
| `GET /api/admin/mailbox/{uid}` | `folder` (`inbox`) | `200 MailMessage` |
| `POST /api/admin/mailbox/send` | `MailSendIn {to, subject, body}` | `200 MailSendOut {detail, saved}` |

`MailPage`:

```json
{
  "items": [ { "uid": "42", "from_addr": "a@b.c", "to_addr": "mail@mobauniverse.com", "subject": "...", "date": "..." } ],
  "total": 125,
  "page": 1,
  "page_size": 20,
  "configured": true,
  "folder": "inbox",
  "notice": ""
}
```

`MailMessage`: `uid, from_addr, to_addr, subject, date, body` (HTML-письмо преобразуется в текст). `MailSendIn`: `to` — EmailStr; `subject` 1…200 символов (пробелы схлопываются, одна строка); `body` 1…20000 символов. После отправки письмо сохраняется в папку «Sent» (если её удалось найти: `Sent`, `INBOX.Sent`, `Sent Items`, `INBOX.Sent Items`).

Ошибки: `503 "Mailbox is not configured"`, `503 "Mailbox login failed"`, `503 "Inbox is not available"`; `400 "Unknown folder"`; `400 "Bad message id"`; `404` — письмо не найдено.

---

## 8. SEO-эндпоинты (backend, вне `/api`)

### `GET/HEAD /robots.txt`

```text
User-agent: *
Allow: /
Disallow: /admin
Disallow: /admin/
Disallow: /profile
Disallow: /login
Disallow: /register
Disallow: /ru/admin
... (аналогично /en/...)
Disallow: /api/
Clean-param: utm_source&utm_medium&utm_campaign&utm_term&utm_content&fbclid&yclid&gclid
Sitemap: {SITE_URL}/sitemap.xml
```

Итог: закрыты разделы админки, кабинета, логина и регистрации на обоих языках, а также `/api/`; статьи, гайды, тесты, каталог и публичные страницы открыты.

### `GET/HEAD /sitemap.xml`

`Content-Type: application/xml; charset=utf-8`. Состав:
- **Хабы** (без `lastmod`): `/ru`, `/en`, `/ru/evergreen`, `/en/evergreen`, `/ru/users`, `/en/users`, `/ru/privacy`, `/en/privacy`, `/ru/terms`, `/en/terms`, `/ru/about`, `/en/about`.
- **Статьи** (`published`): `/ru/evergreen/{slug}`, `/en/evergreen/{slug}`, `lastmod = updated_at or created_at` (ISO).
- **Квизы** (`published`): `/ru/tests/{game}/{slug}`, `/en/tests/{game}/{slug}` (для MLBB — `/tests/mlbb/{slug}`).

Каждый `<url>` дополнен `xhtml:link` с `hreflang="ru"`, `hreflang="en"`, `hreflang="x-default"` (`x-default` → `ru`). При недоступности БД отдаётся только блок хабов.

### `GET/HEAD /feed.xml`

RSS 2.0 по опубликованным статьям (`<channel>` + `<item>` с `title`, `link`, `guid`, `pubDate`, `description`).

### `GET /seo/page/{lang}` · `/seo/page/{lang}/evergreen` · `/seo/page/{lang}/evergreen/{slug}`

Готовый HTML для краулеров и fallback nginx (см. 07-deployment.md). Содержит `<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">`, `canonical`, `alternate hreflang` (`ru`, `en`, `x-default`), Open Graph и JSON-LD (`WebSite` для главной, `CollectionPage` для хаба, `BlogPosting` + `BreadcrumbList` для статьи). Неизвестный язык → `404`.

---

## 9. Сводка кодов ошибок

| Код | Типичные причины |
|-----|------------------|
| `400` | Бизнес-правила: неверный статус/поле, дубль slug статьи, нельзя редактировать на модерации, «Already submitted for review», «Nothing to cancel», «Cannot request your own contacts», «Unknown question/answer», «Question answered twice», «Request is deleted», «Invalid moderation_status», невалидный/использованный токен email, `invalid contact view`, `Unknown folder`, `Bad message id` |
| `401` | Нет/просрочен/подменён access-токен (`Not authenticated`, `Invalid token`, `Access token required`, `User not found`); неверный логин (`Invalid email or password`); refresh (`Refresh token required`, `Invalid refresh token`) |
| `403` | `Admin only`, `Moderator or admin only`, `Email is not confirmed`, `Admin is not available from this network` (IP allowlist) |
| `404` | Не найдено: статья, пользователь, заявка, квиз, страница, письмо, категория |
| `409` | Регистрация: email/username занят; админ-квиз: `A test with this slug already exists` |
| `422` | Ошибки валидации Pydantic; `both ru and en copies are required`; недопустимый блок страницы |
| `429` | `Only one account per day from this IP` (+ `Retry-After`), `Too many login attempts` (+ `Retry-After: 900`) |
| `503` | SMTP не доставил письмо (`Confirmation email could not be sent`); почтовый ящик: `Mailbox is not configured` / `Mailbox login failed` / `Inbox is not available` |
