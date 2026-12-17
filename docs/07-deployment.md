# Production-деплой

Целевая схема: **VPS с nginx** (TLS Let's Encrypt) раздаёт статику фронтенда (`dist/`) и проксирует API/SEO на **backend в Docker** (`127.0.0.1:8000`), **PostgreSQL 16** — на хосте (или отдельном инстансе). Домен — `https://mobauniverse.com` (www → apex).

```
Интернет ──▶ nginx :80/:443 (mobauniverse.com)
               ├── /, /ru/..., /en/...        → статика dist/ (пререндер) или SPA shell
               │      fallback для хабов      → backend /seo/page/... (crawler HTML)
               ├── /api/, /health             → 127.0.0.1:8000 (Docker backend)
               ├── /sitemap.xml (кэш 5 мин)   → 127.0.0.1:8000
               ├── /robots.txt, /feed.xml     → 127.0.0.1:8000
               ├── /admin*                    → статика SPA + IP-allowlist
               └── 404                        → /404.ru.html или /404.en.html
Backend (Docker, порт только 127.0.0.1:8000) ──▶ PostgreSQL (хост:5432)
```

## 1. Backend: Docker

`Dockerfile` (`python:3.13-slim`):

```dockerfile
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000"]
```

При старте контейнер сам выполняет `alembic upgrade head` (схема + 100 MLBB-квизов из миграции 008 + обложки + страница About) и поднимает Uvicorn. Перезапуск (restart: unless-stopped) переживает падения.

`docker-compose.yml`:

```yaml
services:
  backend:
    build: .
    restart: unless-stopped
    env_file: [.env]
    environment:
      DATABASE_URL: ${DATABASE_URL:-postgresql+psycopg://moba:moba@host.docker.internal:5432/mobauniverse}
      JWT_SECRET: ${JWT_SECRET:?set JWT_SECRET in .env}
      CORS_ORIGINS: ${CORS_ORIGINS:-http://localhost:5173,https://mobauniverse.com}
      SITE_URL: ${SITE_URL:-http://localhost:5173}
      ADMIN_ALLOW_IPS: ${ADMIN_ALLOW_IPS:-}
    extra_hosts:
      - "host.docker.internal:host-gateway"
    ports:
      - "127.0.0.1:8000:8000"
```

Ключевые моменты:
- **PostgreSQL в compose не входит** — он на хосте; для Linux-докера `host.docker.internal` резолвится через `host-gateway` в `extra_hosts`. В `.env` на сервере укажите реальный `DATABASE_URL` (роль/пароль/хост; если Postgres слушает только `localhost`, используйте `host.docker.internal` или настройте `listen_addresses`/pg_hba).
- **Порт публикуется только на `127.0.0.1`** — снаружи виден только nginx. Это критично: backend доверяет заголовку `X-Real-IP` от приватного/loopback peer (для лимитов регистрации/логина); публичный bind позволил бы клиентам подменять IP.
- `JWT_SECRET` обязателен (`${JWT_SECRET:?…}` остановит compose, если пусто).
- `CORS_ORIGINS` в проде должен включать `https://mobauniverse.com` (и, при необходимости, `https://www.mobauniverse.com`).
- `SITE_URL=https://mobauniverse.com` — от него строятся ссылки в письмах, canonical/robots/sitemap и IndexNow. Для IndexNow `SITE_URL` должен быть задан **явно** в окружении (как в compose): без явного значения пинг не отправляется.
- **Предохранители локальной копии не мешают production:** remote-DB guard (`app/local_safety.py`) пропускает нелокальную БД, если процесс в контейнере (`/.dockerenv` существует) — то есть в Docker всё работает как раньше. Только при запуске backend **без Docker** с внешней БД (не `localhost`/`127.0.0.1`) нужно задать `ALLOW_REMOTE_DB=1`. SMTP/IMAP отключаются только при локальной БД, поэтому в production с `DATABASE_URL` на `host.docker.internal`/внешний хост они работают. Подробности — в 02-backend.md, раздел 3.1.
- `ADMIN_ALLOW_IPS` — необязательный дополнительный allowlist IP для `/api/admin` (пусто = без ограничений; на уровне nginx есть свой `/etc/nginx/admin-allow.conf`).
- `EXPOSE_API_DOCS` в проде **не задавайте** — Swagger/OpenAPI останутся выключенными.

Запуск на сервере (из каталога backend):

```bash
docker compose up -d --build
docker compose logs -f backend
curl -s http://127.0.0.1:8000/health     # {"status":"ok"}
```

Секреты (`.env` на сервере, в git не коммитится):

| Переменная | Значение в проде |
|------------|------------------|
| `DATABASE_URL` | `postgresql+psycopg://<роль>:<сильный пароль>@host.docker.internal:5432/<база>` (или IP/имя хоста БД) |
| `JWT_SECRET` | длинная случайная строка (после смены все сессии разлогиниваются) |
| `CORS_ORIGINS` | `https://mobauniverse.com,https://www.mobauniverse.com` |
| `SITE_URL` | `https://mobauniverse.com` |
| `ADMIN_PASSWORD` | только для первичного `seed.py`; можно убрать после создания админа |
| `ROOTOSS_PASSWORD` | только для первичного `seed.py` |
| `SMTP_HOST/PORT/USER/PASSWORD/FROM/TLS` | реальный SMTP (иначе письма не уходят, `503` при регистрации) |
| `IMAP_HOST/PORT/USER/PASSWORD` | ящик для админки (опционально) |
| `ADMIN_ALLOW_IPS` | опционально (через запятую) |

## 2. Первичная инициализация production-БД

```bash
# на хосте с backend (или внутри контейнера: docker compose exec backend ...)
alembic upgrade head          # выполняется автоматически при старте контейнера
python scripts/seed.py        # admin, Rootoss, 9 категорий (пароли из .env)
```

> **Демо-данные в production не запускаются.** `scripts/seed_demo.py` и `content/demo_seed_data.py` не подключены ни к `seed.py`, ни к миграциям, ни к Dockerfile; кроме того, скрипт отказывается работать с нелокальной БД (`_assert_local_database`: хост только `localhost`/`127.0.0.1`/`::1`). Статьи на проде добавляются через админку. Остальные предохранители локальной копии (remote-DB guard, отключение SMTP/IMAP/IndexNow при локальной БД, loopback-only прокси Vite и пререндера) описаны в 02-backend.md (3.1), 05-frontend.md (1, 8, 10) и 06-local-development.md (4.7); в production они не срабатывают, так как БД не локальная и процесс работает в контейнере.

Смена пароля существующего пользователя (админа, Rootoss и т.д.):

```bash
EMAIL=admin@mobauniverse.com NEW_PASSWORD='...' python scripts/set_password.py
```

Скрипт поднимает `token_version` — все старые сессии пользователя инвалидируются.

## 3. Frontend: сборка и выкладка

На сервере (или на CI, откуда `dist/` копируется на сервер):

```bash
cd moba-universe-frontend
npm ci
npx playwright install --with-deps chromium     # Linux: системные зависимости для Chromium
# backend должен быть доступен на 127.0.0.1:8000 (Docker уже поднят, БД с контентом)
PRERENDER_API_URL=http://127.0.0.1:8000 \
PRERENDER_PUBLIC_ORIGIN=https://mobauniverse.com \
npm run build
```

`npm run build` выполняет: `generate:favicons` → `promo:covers` → `tsc -b` → `vite build` → `node scripts/prerender.mjs`. Пререндер обходит публичные маршруты (хабы ru/en, все опубликованные статьи, превью квизов, публичные профили) и сохраняет `dist/{route}/index.html` с мета-тегами, JSON-LD и `__BOOT__`. Если API недоступен — пререндер завершается ошибкой (не хотите пререндерить — `SKIP_PRERENDER=1` или `npm run build:app`).

Выкладка статики:

```bash
sudo rsync -a --delete dist/ /usr/share/nginx/html/     # root сайта из nginx.conf
# или в любой каталог из `root` в nginx.conf
```

Важные детали:
- `public/images/**` (исходные обложки) и сгенерированные `thumbs/`, `promo/{mobile,tablet,desktop}/` попадают в `dist/images/...` и отдаются nginx; после добавления новых обложек нужен редеплой фронтенда (картинки раздаёт не API).
- `public/404.ru.html`, `public/404.en.html` копируются в корень `dist/`.
- `public/google1ea65b631dba39e9.html` — файл подтверждения Google Search Console.
- `public/og-image.png` (ru) и `public/og-image-en.jpg` (en), 1200×630.
- При каждом обновлении контента статьи/квиза пререндер нужно перезапускать (иначе краулер получит старый снапшот, хотя пользователь увидит свежие данные через API).
- IndexNow-пинг при сохранении опубликованной статьи уходит только для URL `https://mobauniverse.com` и только когда backend работает с нелокальной БД и `SITE_URL` задан явно (в compose `SITE_URL=https://mobauniverse.com` передаётся в окружение, так что в production пинг работает).

## 4. Nginx

Установка конфигов (из репозитория фронтенда):

| Файл | Куда |
|------|------|
| `nginx.conf` | `/etc/nginx/conf.d/mobauniverse.conf` |
| `nginx-security-headers.conf` | `/etc/nginx/security-headers.conf` |
| `deploy/admin-allow.conf` | `/etc/nginx/admin-allow.conf` |

```bash
sudo nginx -t && sudo systemctl reload nginx
```

### 4.1 Что делает `nginx.conf`

**Общие блоки:**
- `map $cookie_lang $home_lang { default ru; en en; ru ru; }` — выбор языка для редиректа с `/` по cookie `lang` (её ставит фронтенд).
- `map $uri $not_found_file { default /404.ru.html; ~^/en(/|$) /404.en.html; }` — локализованная 404-страница.
- `proxy_cache_path /tmp/nginx-sitemap-cache … keys_zone=sitemap_cache:1m max_size=8m inactive=30m` — кэш sitemap.
- `gzip on` (level 6, min 256 байт, типы: text/css/js/xml/json/rss, svg, wasm, woff2 и др.).

**Сервер :80** (`mobauniverse.com`, `www.mobauniverse.com`):
- `/.well-known/acme-challenge/` → `root /var/www/certbot;` (webroot для Let's Encrypt);
- всё остальное → `301 https://mobauniverse.com$request_uri`.

**Сервер :443 для `www.mobauniverse.com`** — `301 https://mobauniverse.com$request_uri` (сертификат тот же).

**Основной сервер :443 для `mobauniverse.com`**:
- `ssl_certificate /etc/letsencrypt/live/mobauniverse.com/fullchain.pem`, `ssl_certificate_key .../privkey.pem`;
- `include /etc/nginx/security-headers.conf;`;
- `root /usr/share/nginx/html; index index.html;`

| Location | Поведение |
|----------|-----------|
| `location /api/` | `proxy_pass http://127.0.0.1:8000` (HTTP/1.1, `Host`, `X-Real-IP $remote_addr`, `X-Forwarded-For`, `X-Forwarded-Proto`; connect 5s, read 30s) |
| `location /health` | прокси на `http://127.0.0.1:8000/health` |
| `location = /sitemap.xml` | прокси с кэшем `sitemap_cache` на 5 минут (`proxy_cache_valid 200 5m`, `proxy_cache_lock on`, `proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504`, `proxy_cache_background_update on`) |
| `location = /feed.xml` | прокси без кэша |
| `location = /robots.txt` | прокси без кэша (connect 5s, read 15s) |
| `location = /` | `301 /$home_lang` (ru/en по cookie) |
| `location = /index.html` | `Cache-Control: no-cache` |
| `location ^~ /assets/` | `Cache-Control: public, max-age=31536000, immutable` (Vite-бандлы с хэшами) |
| `~* \.(ico\|png\|jpe?g\|webp\|svg\|woff2)$` | `Cache-Control: public, max-age=604800` (7 дней) |
| `~ ^/(ru\|en)/?$` | `no-cache`, `X-Robots-Tag: index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1`; `try_files $uri $uri/index.html =404`; при 404 → `@hub_html` (backend `/seo/page/{lang}`) |
| `~ ^/(ru\|en)/evergreen/?$` | то же; fallback → `@hub_guides` (backend `/seo/page/{lang}/evergreen`) |
| `~ ^/(ru\|en)/(users\|about\|links\|login\|register\|verify-email\|forgot-password\|reset-password\|profile\|privacy\|terms)/?$` | `no-cache`, `try_files $uri $uri/index.html /index.html` (SPA shell) |
| `~ ^/(ru\|en)/tests(?:/.*)?$` | `no-cache`, SPA shell |
| `~ ^/(ru\|en)/evergreen/[^/]+/?$` | `no-cache`, `X-Robots-Tag: index, follow, …`; `try_files $uri $uri/index.html /index.html` (пререндер статьи или та же SPA, что и при клике внутри приложения) |
| `~ ^/(ru\|en)/user/[0-9]+/?$` | `no-cache`, `X-Robots-Tag: noindex, follow`; `try_files $uri $uri/index.html /index.html` |
| `~ ^/admin(?:/.*)?$` | `include /etc/nginx/admin-allow.conf` (по умолчанию `allow all;`; для ограничения — `allow <IP>; deny all;`), `no-cache`, SPA shell |
| `location /` | `try_files $uri $uri/ =404` — прочие пути не отдают SPA (настоящий 404) |
| `error_page 404` → `@notfound` | `Cache-Control: no-store`, отдаёт `$not_found_file` (`/404.ru.html` или `/404.en.html`) |

Внутренние `@hub_html` и `@hub_guides` переписывают URI в `/seo/page/...` и проксируют на backend без перехвата ошибок (`proxy_intercept_errors off`).

### 4.2 Security-заголовки (`nginx-security-headers.conf`)

```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

### 4.3 Ограничение доступа к админке

- На уровне nginx: отредактируйте `/etc/nginx/admin-allow.conf`, заменив `allow all;` на список `allow <ваш IP>;` и `deny all;` (и перезагрузите nginx) — тогда SPA-страницы `/admin*` будут доступны только с разрешённых IP.
- На уровне API: `ADMIN_ALLOW_IPS=1.2.3.4` в окружении backend (запросы к `/api/admin` с других IP → `403 "Admin is not available from this network"`; учитывается `client_ip()` — `X-Real-IP` от nginx).
- На уровне приложения: роли (`RequireStaff`/`RequireAdmin` на фронте, `require_admin` в API). Модератор (`moderator`) не существует как публичный сценарий регистрации — роль назначается только вручную в БД.

## 5. TLS-сертификат и продление

Порт 80 занят nginx сайта, поэтому certbot работает через **webroot** (`/var/www/certbot`), а не standalone. На VPS один раз от root:

```bash
sudo sh deploy/renew-cert.sh                  # проверить webroot и переключить renewal на webroot
sudo sh deploy/renew-cert.sh --install-cron   # + ежедневный cron (03:17, лог /var/log/moba-cert-renew.log)
```

Скрипт (`deploy/renew-cert.sh`):
- переменные `DOMAIN` (по умолчанию `mobauniverse.com`), `WEBROOT` (`/var/www/certbot`);
- проверяет, что пробный файл, положенный в `$WEBROOT/.well-known/acme-challenge/`, отдаётся по HTTP с `--resolve ${DOMAIN}:80:127.0.0.1`; если нет — завершается с пояснением, что порт 80 занят сайтом и standalone использовать нельзя;
- меняет сохранённый способ продления в `/etc/letsencrypt/renewal/{DOMAIN}.conf` на webroot;
- после успешного продления перезагружает nginx на хосте;
- флаги: `--install-cron`, `--quiet` (для cron).

Nginx должен сохранять на порту 80:
```nginx
location /.well-known/acme-challenge/ { root /var/www/certbot; }
```

## 6. Чек-лист деплоя

**Backend/БД**
- [ ] PostgreSQL 16 запущен, БД и роль созданы с сильным паролем.
- [ ] На сервере заполнен `.env` (секреты не в git): `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS=https://mobauniverse.com,…`, `SITE_URL=https://mobauniverse.com`, SMTP/IMAP.
- [ ] `docker compose up -d --build`; в логах `alembic upgrade head` без ошибок; `curl http://127.0.0.1:8000/health` → `{"status":"ok"}`.
- [ ] Выполнен `python scripts/seed.py` (admin, Rootoss, 9 категорий); пароли админа/Rootoss сменены.
- [ ] `scripts/seed_demo.py` **не запускался** на проде (и не может — guard по локальному хосту).
- [ ] Порт 8000 слушается только на `127.0.0.1` (проверить `ss -ltnp | grep 8000`).
- [ ] `EXPOSE_API_DOCS` не задан.

**Frontend**
- [ ] `npm ci && npx playwright install --with-deps chromium`.
- [ ] Backend на `127.0.0.1:8000` доступен (с БД и контентом).
- [ ] `PRERENDER_API_URL=http://127.0.0.1:8000 PRERENDER_PUBLIC_ORIGIN=https://mobauniverse.com npm run build` прошёл успешно.
- [ ] `dist/` скопирован в `root` nginx (`/usr/share/nginx/html`), есть `dist/404.ru.html`, `dist/404.en.html`, `dist/images/...`, `dist/assets/...`.
- [ ] При обновлении статей/квизов выполнен редеплой фронтенда (обновление пререндера и картинок).

**Nginx/TLS**
- [ ] `nginx.conf`, `nginx-security-headers.conf`, `admin-allow.conf` установлены, `nginx -t` успешен, nginx перезагружен.
- [ ] Сертификат Let's Encrypt на `mobauniverse.com` (и `www`), `sh deploy/renew-cert.sh --install-cron` выполнен.
- [ ] `/etc/nginx/admin-allow.conf` при необходимости ограничен списком IP; при желании задан `ADMIN_ALLOW_IPS`.

**Дымовая проверка**
- [ ] `curl -I https://mobauniverse.com/` → `301 /ru` или `/en` (по cookie).
- [ ] `https://mobauniverse.com/ru`, `/en`, `/ru/evergreen`, `/en/evergreen`, статья, `/tests/mlbb/<slug>`, `/users` открываются, отдают ожидаемый статус и мета-теги.
- [ ] `https://mobauniverse.com/robots.txt`, `/sitemap.xml` (видны статьи/квизы/хабы), `/feed.xml`, `/health`.
- [ ] `https://mobauniverse.com/admin` открывается (или отдаёт 403 при ограничении), вход админом работает; `/api/admin/*` недоступен без токена.
- [ ] `https://mobauniverse.com/api/evergreen/articles?paginated=true` возвращает опубликованные статьи.
- [ ] `https://mobauniverse.com/seo/page/ru/evergreen/<slug>` отдаёт crawler-HTML с JSON-LD.
- [ ] Регистрация нового пользователя: письмо приходит (SMTP настроен), ссылка подтверждения ведёт на `/ru|en/verify-email`.
- [ ] `https://mobauniverse.com/7f3a9c2e1b84d056a4e8c17b90d2f6a3.txt` отдаёт ключ IndexNow.
- [ ] Заголовки безопасности (HSTS, nosniff, X-Frame-Options, Referrer-Policy, Permissions-Policy) присутствуют; `X-Robots-Tag` на `/{lang}/user/<id>` — `noindex, follow`.

## 7. Обновление версии

1. Backend: `git pull`, `docker compose up -d --build` (миграции применятся автоматически).
2. Frontend: `npm ci && npm run build` (при наличии API) → `rsync dist/ /usr/share/nginx/html/`.
3. Проверить `curl http://127.0.0.1:8000/health` и ключевые страницы.
4. Если менялись типы данных или контракты API — согласованно раскатывать backend и frontend.
