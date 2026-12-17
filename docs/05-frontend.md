# Frontend (`D:\Projects\moba-universe-frontend`)

SPA на **React 19 + TypeScript + Vite 8 + React Router 7** с двуязычностью (ru/en) через **i18next**, статическим пререндером публичных маршрутов (Playwright) и SEO-разметкой на клиенте. Сборка — статика в `dist/`, раздаётся nginx (см. [07-deployment.md](07-deployment.md)); в development `/api` проксируется на backend `127.0.0.1:8000`.

## 1. Стек и скрипты

| Зависимость | Версия | Роль |
|-------------|--------|------|
| `react`, `react-dom` | ^19.2.8 | UI |
| `react-router-dom` | ^7.13.0 | Маршрутизация (`createBrowserRouter`) |
| `i18next` / `react-i18next` | ^25.8 / ^16.5 | Переводы ru/en |
| `vite` + `@vitejs/plugin-react` | ^8.2 / ^6.0 | Сборка и dev-сервер |
| `typescript` | ~6.0 | Типизация (`tsc -b`) |
| `vitest` + `jsdom` | ^4.1 / ^29.1 | Юнит-тесты |
| `playwright` | 1.62.1 | Пререндер (`scripts/prerender.mjs`) и генерация favicon PNG/ICO |
| `sharp` | ^0.35.5 | Генерация миниатюр и promo-обложек из исходных картинок |

`package.json` scripts:

| Скрипт | Что делает |
|--------|------------|
| `npm run dev` | `sync:vue` + `vite` → dev-сервер `http://localhost:5173` с проксированием `/api`, `/health`, `/sitemap.xml`, `/robots.txt`, `/feed.xml` на локальный backend (`PRERENDER_API_URL`, только loopback-хост; иначе игнорируется с предупреждением и используется `http://127.0.0.1:8000`) |
| `npm run build` | `generate:favicons` → `promo:covers` → `tsc -b` → `vite build` → `node scripts/prerender.mjs` (полная прод-сборка) |
| `npm run build:app` | То же без пререндера (favicons → tsc → vite build) |
| `npm run preview` | `vite preview` (порт 4173) с теми же прокси |
| `npm run generate:favicons` | `scripts/generate-favicons.mjs` — из `public/favicon.svg` через Playwright рендерит `favicon-16/32/120.png`, `apple-touch-icon.png`, `favicon.ico` (16+32) |
| `npm run promo:covers` | `scripts/promo-covers.mjs` — через sharp создаёт недостающие `public/images/thumbs/{stem}.jpg` (ширина 320, q74, mozjpeg) и `public/images/promo/{mobile(640×360),tablet(1024×576),desktop(1280×720)}/{stem}.jpg` (q76, cover, центр) из исходников `public/images/{stem}.(png\|jpg\|webp)`. Существующие файлы не перезаписываются |
| `npm run copy:covers` | `scripts/copy-covers.mjs` — легаси-копирование обложек из старых cursor-ассетов |
| `npm run prerender` | `node scripts/prerender.mjs` (отдельный запуск пререндера поверх готового `dist/`) |
| `npm run test` / `test:watch` | Vitest (jsdom, `src/**/*.{test,spec}.{ts,tsx}`). Обёртка `scripts/run-tests.mjs` выставляет воркерам `NODE_OPTIONS=--no-experimental-webstorage` (Node 24 иначе подменяет `localStorage` из jsdom своим нерабочим глобалом) |
| `npm run sync:vue` | `scripts/sync-from-vue.mjs` — копирует `privacy.ts`, `ru/en.json`, `global.css` из соседнего `moba-universe-fe-old/src`, если он существует; иначе молча пропускает (если ассеты уже есть) |

`vite.config.ts`: `fs.allow: [path.resolve(configDir, '..')]`, proxy для dev и preview (`/api`, `/health`, `/sitemap.xml`, `/robots.txt`, `/feed.xml`), блок `test` (jsdom, globals, include). **Цель прокси — только loopback** (`localhost`, `127.0.0.1`, `::1`): если `PRERENDER_API_URL` указывает на другой хост (например, `https://mobauniverse.com`), значение игнорируется с предупреждением `[vite] Ignoring PRERENDER_API_URL=…` и используется `http://127.0.0.1:8000`. Благодаря этому локальный dev/preview-сервер физически не может проксировать записи (регистрацию, логин, визиты, правки) на боевой API.

## 2. Структура `src/`

```
src/
├── main.tsx                 # точка входа: I18nextProvider → ThemeProvider → CookieConsentProvider → RouterProvider
├── App.tsx                  # общий layout: header/footer/cookie banner, robots-meta, scroll-restore, запись визитов
├── router/
│   ├── index.tsx            # все маршруты (createBrowserRouter)
│   └── guards.tsx           # LangLayout, AuthGate, RequireAuth, RequireStaff, RequireAdmin
├── pages/                   # 19 публичных страниц + admin/ (9 страниц)
├── components/              # 12 общих компонентов
├── contexts/
│   ├── ThemeContext.tsx     # тема dark/light (localStorage `theme`, data-theme на <html>)
│   └── CookieConsentContext.tsx  # cookie-баннер (localStorage `cookie_consent` = accepted/rejected, класс body `has-cookie-banner`)
├── hooks/
│   ├── useSeoRoute.ts       # canonical, hreflang ru/en/x-default, RSS-link
│   ├── usePageTitle.ts      # <title>, description, OG/Twitter, robots
│   ├── useJsonLd.ts         # JSON-LD в <script id="seo-json-ld">
│   ├── usePrerenderReady.ts # сигнал готовности для Playwright-пререндера
│   └── useMobileMenu.ts
├── api/
│   ├── auth.ts              # токены, login/refresh/me/logout/register/verify/forgot/reset, ApiError
│   ├── cache.ts             # TTL-кэш 60 с + дедупликация одинаковых запросов
│   ├── prefetch.ts          # предзагрузка категорий, статей, игроков, квизов
│   ├── articles.ts, categories.ts, users.ts, quizzes.ts, pages.ts, admin.ts, profile.ts
├── types/                   # TS-типы: article, profile, quiz, sitePage
├── utils/
│   ├── lang.ts              # getStoredLang, normalizeLang, localizePath, setLocale...
│   ├── adminAuth.ts         # resolveAuthUser, isAdmin, isStaff
│   ├── articleCategories.ts # порядок категорий (MLBB всегда последняя), categoryDisplayName
│   ├── gameLabels.ts        # mlbb→Mobile Legends, lol→LoL, wildrift→Wild Rift, dota2→Dota 2, aov→AoV, hok→Honor of Kings, smite→Smite
│   ├── roleLabel.ts         # название роли по slug (срезает ведущую цифру)
│   ├── formatDate.ts        # Intl.DateTimeFormat ru-RU / en-US
│   ├── quizMetaDescription.ts # RU/EN шаблон meta description для квизов (~140–158 символов)
│   ├── mediaUrl.ts          # resolveMediaUrl, absoluteMediaUrl, resolvePromoCoverUrl, resolveListCoverUrl, coverCandidateUrls
│   ├── prerender.ts         # PRODUCTION_ORIGIN, isPrerender, readPrerenderBoot, canonicalizeOrigin, siteOrigin, clear/markPrerenderReady
│   ├── consent.ts           # хелперы cookie-согласия
│   └── siteCopy.ts          # статические тексты сайта (проверяются тестом)
├── data/
│   ├── testGames.ts         # TEST_GAMES (сейчас mlbb: kicker 'MLBB', image /images/quiz/mlbb.svg, роли roam/mid/jungle/exp/gold), testGame(slug)
│   └── serverRegions.ts     # коды и подписи регионов серверов
├── content/                 # privacy.ts, terms.ts (статические тексты Privacy/Terms, ru/en)
├── i18n/index.ts            # i18next: ресурсы ru.json/en.json, fallback en, setLocale (localStorage `lang`, cookie `lang`, html lang)
├── locales/                 # ru.json, en.json
└── styles/global.css        # единая таблица стилей (CSS-переменные, темы)
```

## 3. Маршрутизация

`src/router/index.tsx`, `createBrowserRouter`. Всё под layout `<App />`.

### 3.1 Локализованные маршруты `/:lang` (`LangLayout`)

`LangLayout` проверяет `lang` (`ru`/`en`, иначе `<NotFoundPage />`) и вызывает `setLocale(routeLang)` в `useLayoutEffect`, затем рендерит `<Outlet />`.

| Путь | Компонент | Описание |
|------|-----------|----------|
| `/:lang` | `HomePage` | Главная |
| `/:lang/evergreen` | `ArticlesListPage` | Каталог гайдов: поиск, фильтр по категории, пагинация |
| `/:lang/evergreen/:slug` | `ArticlePage` | Статья: HTML-контент, обложка, `mlbb_example`, похожие (related) |
| `/:lang/users` | `UsersListPage` | Каталог игроков: фильтры (игра, ранг, роль, пати, регион, голос, поиск), пагинация |
| `/:lang/user/:id` | `UserProfilePage` | Публичная анкета игрока, заявка на контакты, запрос контактов |
| `/:lang/about` | `InfoPage slug="about"` | «О сайте» — контент из API `/api/pages/about` + JSON-LD |
| `/:lang/tests` | `TestsListPage` | Выбор игры для тестов (карточки из `TEST_GAMES`) |
| `/:lang/tests/:game` | `LegacyQuizRedirect` | Если `:game` — известная игра (например `mlbb`) → `GameTestsPage`, иначе редирект на `/:lang/tests/mlbb/:game` (старый формат URL квиза) |
| `/:lang/tests/:game/:slug` | `TestPreviewPage` | Превью теста: описание, SEO-текст, число вопросов, кнопка «Начать» |
| `/:lang/tests/:game/:slug/play` | `TestPage` | Прохождение теста: вопросы, одиночный/множественный выбор, результат с разбором |
| `/:lang/tests/:slug/play` | `LegacyQuizPlayRedirect` | Старый URL → `/:lang/tests/mlbb/:slug/play` |
| `/:lang/login` | `LoginPage` | Вход (поддерживает `?redirect=`) |
| `/:lang/register` | `RegisterPage` | Регистрация (согласие с политикой) |
| `/:lang/verify-email` | `VerifyEmailPage` | Подтверждение email по `?token=` |
| `/:lang/forgot-password` | `ForgotPasswordPage` | Запрос сброса пароля |
| `/:lang/reset-password` | `ResetPasswordPage` | Установка нового пароля по `?token=` |
| `/:lang/profile` | `ProfileCabinetPage` (под `RequireAuth`) | Личный кабинет: данные профиля, игры/ранги/роли, пати/регион/голос, контакты, тесты, видимость результатов, заявки на контакты, отправка/отмена модерации, VIP-прогресс |
| `/:lang/privacy` | `PrivacyPage` | Политика конфиденциальности (контент `src/content/privacy.ts`) |
| `/:lang/terms` | `TermsPage` | Пользовательское соглашение (`src/content/terms.ts`) |
| `/:lang/*` | `NotFoundPage` | Внутри языкового пространства |

### 3.2 Корневой редирект и удалённые легаси-URL

| Путь | Поведение |
|------|-----------|
| `/` | `Navigate` на `/{getStoredLang()}` (язык из `localStorage`) |
| `/evergreen`, `/evergreen/:slug`, `/user/:id`, `/users`, `/about`, `/login`, `/register`, `/profile`, `/privacy`, `/terms` | Маршрутов больше нет — срабатывает внешний `*` → `NotFoundPage` (404). Легаси-редиректы без языкового префикса удалены из роутера |

### 3.3 Админка (без языкового префикса)

| Путь | Компонент | Доступ |
|------|-----------|--------|
| `/admin/login` | `AdminLoginPage` | публично; форма входа staff, `?redirect=` |
| `/admin` | `AdminCabinetPage` (lazy) | `RequireStaff` — admin или moderator |
| `/admin/profiles` | `AdminProfilesPage` (lazy) | `RequireStaff` — модерация анкет, разблокировка, список игроков |
| `/admin/articles` | `AdminArticlesPage` (lazy) | `RequireAdmin` — список статей |
| `/admin/articles/new`, `/admin/articles/:id/edit` | `AdminArticleFormPage` (lazy) | `RequireAdmin` — создание/редактирование статьи (ru/en, обложка, категория, статус) |
| `/admin/quizzes` | `AdminQuizzesPage` (lazy) | `RequireAdmin` — список квизов |
| `/admin/quizzes/new`, `/admin/quizzes/:id/edit` | `AdminQuizFormPage` (lazy) | `RequireAdmin` — конструктор квиза (вопросы, варианты, правильные ответы, результаты, ru/en) |
| `/admin/pages/:slug` | `AdminInfoPage` (lazy) | `RequireAdmin` — редактор страницы «О сайте» (обе локали, блоки link/image/youtube) |
| `/admin/mail` | `AdminMailboxPage` (lazy) | `RequireAdmin` — IMAP-ящик: входящие/отправленные, чтение, отправка |
| `*` | `NotFoundPage` | Внешний fallback |

Все админские страницы, кроме `AdminLoginPage`, загружаются лениво (`React.lazy` + `Suspense`).

### 3.4 Guards (`src/router/guards.tsx`, `src/utils/adminAuth.ts`)

- `LangLayout` — валидация языка и синхронизация i18n с URL.
- `AuthGate` — служебный компонент: при монтировании/смене пути вызывает `resolveAuthUser()` (достаёт пользователя из токена / `GET /api/auth/me` с refresh-fallback; кэширует результат в модуле), пока грузит — показывает `<div className="state">…</div>`, при отказе — `<Navigate>` на redirect.
- `RequireAuth` — требует любого авторизованного пользователя; редирект на `/{lang}/login?redirect=<path+search>` (язык берётся из URL или `localStorage`).
- `RequireStaff` — `isStaff(user)` (роли `admin` или `moderator`), иначе `/admin/login?redirect=...`.
- `RequireAdmin` — `isAdmin(user)` (только `admin`), иначе `/admin/login?redirect=...`.

## 4. Оболочка приложения `App.tsx`

- Определяет `isAdminLayout = pathname.startsWith('/admin') && pathname !== '/admin/login'`. В админ-режиме рендерятся `<AdminBar />` + `<Outlet />` и класс `layout--admin`; в публичном — `<AppHeader />`, `<Outlet />`, `<AppFooter />`, `<CookieBanner />`.
- **robots-meta по маршруту** (обновляет/создаёт `<meta name="robots">`):
  - `noindex, nofollow`: админ-страницы (кроме `/admin/login` и `/admin`? — фактически любой `/admin*`, кроме `/admin/login`), `/{lang}/user/...` (личные анкеты), `/{lang}/tests/.../play`, приватные суффиксы `login`, `register`, `profile`, `verify-email`, `forgot-password`, `reset-password`, а также любой путь, содержащий `/profile`.
  - `noindex, follow`: `/{lang}/tests` и `/{lang}/tests/mlbb` (хабы списков).
  - `index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1`: всё остальное (главная, `/evergreen`, статьи, `/users`, `/about`, `/privacy`, `/terms`, превью тестов).
- `useSeoRoute()` — canonical/hreflang/RSS-link (см. ниже).
- **Сброс скролла** при смене пути (`useLayoutEffect` + `scrollRestoration = 'manual'`, двойной `scrollTo(0,0)` + `requestAnimationFrame`), кроме перехода между `/{lang}/profile` и `/{lang}/user/:id` одного и того же профиля.
- **VIP-визиты:** если не пререндер, есть access-токен и путь матчится `^/(ru|en)(/|$)` — `POST /api/me/visits {path: pathname+search}` (в фоне, ошибки игнорируются).
- Порядок провайдеров в `main.tsx`: `I18nextProvider → ThemeProvider → CookieConsentProvider → RouterProvider`.

## 5. Страницы и компоненты

### 5.1 Публичные страницы (`src/pages/`)

| Файл | Назначение |
|------|------------|
| `HomePage.tsx` | Главная: hero, карточки разделов (гайды, пользователи, тесты), последние гайды, SEO |
| `ArticlesListPage.tsx` | Каталог гайдов: поиск (`q`), чипсы категорий («теги»), сетка `ArticleCard`, пагинация, пустое состояние |
| `ArticlePage.tsx` | Статья: заголовок, дата, категория, обложка (`GuideCover`), HTML-контент (`dangerouslySetInnerHTML` после серверной очистки), блок `mlbb_example`, related-статьи (`fetchRelatedArticles`), JSON-LD `Article`/`BreadcrumbList` |
| `UsersListPage.tsx` | Каталог игроков: фильтры (поиск, игра, ранг, роль, пати, регион, голос), пагинация (`USERS_PAGE_SIZE = 20`), карточки с играми/рангами/ролями, `VipBadge` |
| `UserProfilePage.tsx` | Анкета: ник, био, игры, пати/регион/голос, публичные контакты, результаты тестов, кнопка заявки на контакты и статусы заявки, отображение открытых контактов после принятия |
| `TestsListPage.tsx` | Страница «Тесты»: выбор игры (одна карточка MLBB из `TEST_GAMES`) |
| `GameTestsPage.tsx` | Список тестов игры (MLBB): карточки квизов по ролям (roam/mid/jungle/exp/gold), обложки, число вопросов, SEO-текст |
| `TestPreviewPage.tsx` | Превью квиза перед стартом: обложка, описание, SEO-текст, число вопросов, кнопка «Начать тест» → `/play` |
| `TestPage.tsx` | Прохождение: прогресс, вопросы (radio/checkbox при `multiple`), отправка `submitQuiz`, экран результата (балл, текст результата), разбор ответов, авторизованным — сохранение результата |
| `ProfileCabinetPage.tsx` | Личный кабинет (самая большая страница, ~900 строк): блоки профиля (ник/био), игры/ранги/роли, пати/регион/голос, контакты (Telegram/Discord с публичностью), тесты (видимость результатов), VIP-прогресс, отправка/отмена модерации, сообщение модератора, заявки на контакты (вкладки unapproved/approved/deleted/sent, accept/decline/delete) |
| `LoginPage.tsx`, `RegisterPage.tsx`, `VerifyEmailPage.tsx`, `ForgotPasswordPage.tsx`, `ResetPasswordPage.tsx` | Auth-сценарии; формы с валидацией, обработка `?token=`/`?redirect=` |
| `InfoPage.tsx` | Универсальная страница из `/api/pages/{slug}` (сейчас `about`): h1, параграфы body, блоки ссылок/картинок/YouTube, JSON-LD `AboutPage`/`WebPage` |
| `PrivacyPage.tsx`, `TermsPage.tsx` | Юридические тексты из `src/content/{privacy,terms}.ts` |
| `NotFoundPage.tsx` | 404 |

### 5.2 Админские страницы (`src/pages/admin/`)

| Файл | Назначение |
|------|------------|
| `AdminLoginPage.tsx` | Вход staff (`login` в `api/admin.ts`), редирект на `?redirect=` или `/admin` |
| `AdminCabinetPage.tsx` | Меню админки: ссылки на разделы (статьи, квизы, профили, «О сайте», почта) |
| `AdminProfilesPage.tsx` | Список профилей (все статусы), модерация (approve/reject с обязательной причиной), разблокировка редактирования |
| `AdminArticlesPage.tsx` | Список статей с фильтром по статусу, пагинация, переход к созданию/редактированию/удалению |
| `AdminArticleFormPage.tsx` | Форма статьи: slug, категория, статус, обложка (+превью), вкладки ru/en (title, excerpt, content, mlbb_example) |
| `AdminQuizzesPage.tsx` | Список квизов, создание/удаление |
| `AdminQuizFormPage.tsx` | Конструктор квиза: slug, игра, роль, статус, обложка, переводы, вопросы с вариантами и флагами правильности, диапазоны результатов |
| `AdminInfoPage.tsx` | Редактор страницы `about` для ru и en: title, h1, body, блоки (link/image/youtube) |
| `AdminMailboxPage.tsx` | Почтовый ящик: папки inbox/sent, список писем, просмотр, форма отправки, предупреждение при `configured: false` |

### 5.3 Общие компоненты (`src/components/`)

| Компонент | Назначение |
|-----------|------------|
| `AppHeader.tsx` | Шапка: логотип, навигация (гайды, игроки, тесты, о сайте), `LangSwitch`, `ThemeToggle`, меню пользователя/вход, мобильное меню |
| `AppFooter.tsx` | Подвал: ссылки разделов, Privacy/Terms, RSS |
| `AdminBar.tsx` | Верхняя панель админки (назад в админку/на сайт) |
| `AdminPager.tsx` | Пагинация в админке |
| `ArticleCard.tsx` | Карточка гайда (обложка, категория, заголовок, excerpt, дата) |
| `GuideCover.tsx` | Обложка гайда: `resolvePromoCoverUrl`/`resolveListCoverUrl`, fallback-кандидаты, `FadeImage` |
| `FadeImage.tsx` | `<img>` с плавным появлением после загрузки и обработкой ошибок |
| `VipBadge.tsx` | VIP-бейдж |
| `CookieBanner.tsx` | Баннер cookie-согласия (accept/reject) |
| `LangSwitch.tsx` | Переключатель ru/en с сохранением текущего пути |
| `ThemeToggle.tsx` | Переключатель dark/light |
| `ErrorState.tsx` | Состояние ошибки с кнопкой повтора |

## 6. API-слой (`src/api/`)

- **`auth.ts`** — ключи `localStorage`: `moba_access_token`, `moba_refresh_token`, легаси `moba_admin_token`. Класс `ApiError` парсит `detail` FastAPI (строка или массив валидации). Функции: `login`, `refreshToken` (одиночный in-flight refresh с очередью запросов), `fetchMe`, `logout` (вызывает API и чистит токены), `register`, `verifyEmail`, `forgotPassword`, `resetPassword`, `getAccessToken`. При 401 на защищённом запросе выполняется попытка refresh и повтор запроса.
- **`cache.ts`** — `cachedJson(key, fetcher, ttl=60_000)`: Map с TTL 60 с и дедупликацией одновременных запросов; `peekCached(key)` — чтение без запроса.
- **`prefetch.ts`** — фоновая предзагрузка в кэш: категории, первая страница статей (`pageSize 40`), первая страница игроков, квизы `lang=..., game=mlbb`.
- **`articles.ts`** — `GUIDES_LIST_PAGE_SIZE = 40`, `fetchArticles` (pageSize по умолчанию 6 в URL-билдере), `fetchArticle(slug)` (без `lang` — многоязычный ответ), `fetchRelatedArticles(slug, lang, limit=4)`.
- **`categories.ts`** — `fetchCategories`.
- **`users.ts`** — `USERS_PAGE_SIZE = 20`, `fetchUsers({page, game, rank, role, party, region, voice, q})`.
- **`quizzes.ts`** — билдеры путей `/{lang}/tests/{game || 'mlbb'}/{slug}[/play]`, `quizzesUrl`, `fetchQuizzes` (кэш), `fetchQuizPreview`, `fetchQuiz`, `submitQuiz` (с токеном, если есть).
- **`pages.ts`** — публичное чтение и админское чтение/обновление страниц.
- **`admin.ts`** — `fetchPublicProfile` (с refresh-fallback), `login`, CRUD статей, квизов, категорий.
- **`profile.ts`** — `fetchOwnProfile(lang)`, `updateOwnProfile`, `updateOwnParty`, `updateOwnGames`, `submitOwnProfile`, `cancelOwnProfile`, `updateOwnContacts`, `recordVisit`, `fetchMyContacts(view, page)`, `updateOwnTests`, `requestUserContacts`, `acceptContactRequest`, `declineContactRequest`, `deleteContactRequest`, `fetchProfileOptions`, `fetchAdminProfiles`, `unlockAdminProfile`, `moderateProfile`.

Типы — `src/types/article.ts`, `profile.ts`, `quiz.ts`, `sitePage.ts`.

## 7. SEO на клиенте

- **`useSeoRoute`** — для текущего пути выставляет `<link rel="canonical">` (срезая `/play`), `alternate` `hreflang` `ru`/`en`/`x-default` для локализованных путей, `<link rel="alternate" type="application/rss+xml" href="{origin}/feed.xml">`.
- **`usePageTitle`** — `<title>{title} | Moba Universe</title>` (по умолчанию «Moba Universe — путеводитель твоего скилла» / «…your skill guidebook»), `meta description` (обрезается до 300 символов), Open Graph (`og:title`, `og:description`, `og:image`, `og:url`, `og:type`), Twitter Card; OG-картинка по умолчанию — `/og-image.png` (ru), `/og-image-en.jpg` (en), 1200×630.
- **`useJsonLd`** — вставляет/обновляет `<script type="application/ld+json" id="seo-json-ld">`.
- **`quizMetaDescription.ts`** — шаблон meta description для тестов по ролям (RU/EN, ~140–158 символов).
- **`prerender.ts`** — `PRODUCTION_ORIGIN = 'https://mobauniverse.com'`; `isPrerender()` (флаг `window.__PRERENDER__`); `readPrerenderBoot()` — читает JSON из `<script type="application/json" id="__BOOT__">`; `canonicalizeOrigin(origin)`; `siteOrigin()` — приоритет `window.__PRERENDER_PUBLIC_ORIGIN__` → `VITE_PUBLIC_ORIGIN` → `location.origin`; `clearPrerenderReady()` / `markPrerenderReady()`.
- **`usePrerenderReady(ready)`** — во время пререндера выставляет `window.__PRERENDER_READY__ = true`, когда данные страницы загружены; Playwright ждёт этот флаг (или таймаут).

## 8. Пререндер (`scripts/prerender.mjs`)

Запускается в конце `npm run build`. Поднимает `vite preview` на `PRERENDER_ORIGIN` (по умолчанию `http://127.0.0.1:4173`), открывает Chromium (Playwright), обходит публичные маршруты и сохраняет готовый HTML в `dist/{route}/index.html`.

**Переменные окружения:**

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `PRERENDER_API_URL` | `http://127.0.0.1:8000` | Origin backend для `/api` (если недоступен, пробуется `http://127.0.0.1:8000`; если API вообще недоступен — сборка падает с ошибкой). **Допускаются только loopback-хосты** (`localhost`, `127.0.0.1`, `::1`): при другом хосте скрипт сразу завершается с кодом 1 и сообщением, что пререндер читает только локальный API |
| `PRERENDER_ORIGIN` | `http://127.0.0.1:4173` | Origin preview-сервера Vite |
| `PRERENDER_PUBLIC_ORIGIN` / `SITE_URL` | `https://mobauniverse.com` | Публичный origin для canonical/OG |
| `SKIP_PRERENDER=1` | — | Выйти с кодом 0 без пререндера |
| `PRERENDER_TIMEOUT_MS` | `20000` | Таймаут ожидания готовности одной страницы |

**Обход:** хабы `/{lang}`, `/{lang}/evergreen`, `/{lang}/tests`, `/{lang}/tests/mlbb`, `/{lang}/users`, `/{lang}/privacy`, `/{lang}/terms`, `/{lang}/about`; все опубликованные статьи (собираются через `/api/evergreen/articles?paginated=true&page_size=100`) для ru и en; опубликованные квизы (`/{lang}/tests/{game}/{slug}` — превью); все публичные пользователи (`/api/users`, `/{lang}/user/{id}`).

**В браузере перед загрузкой приложения** скрипт выставляет: `window.__PRERENDER__ = true`, `window.__PRERENDER_READY__ = false`, `window.__PRERENDER_PUBLIC_ORIGIN__ = <PUBLIC_ORIGIN>`, `localStorage.cookie_consent = 'rejected'` (чтобы баннер не перекрывал разметку). После ожидания `window.__PRERENDER_READY__` (до `PRERENDER_TIMEOUT_MS`) сериализует DOM, вставляет `<script type="application/json" id="__BOOT__">` (состояние, нужное приложению для мгновенного first paint), сохраняет в `dist/{route}/index.html`. Для каждого маршрута сохраняется и каталог с завершающим `index.html`, чтобы nginx мог отдать статику напрямую.

## 9. Работа с изображениями (`utils/mediaUrl.ts`, `scripts/promo-covers.mjs`)

- `resolveMediaUrl(url)` — относительный путь медиа → абсолютный/нормализованный URL с учётом origin; `absoluteMediaUrl` — всегда с публичным origin (для OG/JSON-LD).
- `resolvePromoCoverUrl` / `resolveListCoverUrl` — выбор promo-варианта обложки для карточки/страницы.
- `coverCandidateUrls` — список кандидатов для `<picture>`/fallback; для обложек квизов `roam/mid/jungle/exp/gold` добавляется версионирование `?v=2` (сброс кэша после обновления обложек в миграциях 011/014).
- **`promo-covers.mjs`** (sharp): для каждого исходника `public/images/{stem}.(png|jpg|jpeg|webp)` создаёт (если отсутствуют):
  - `public/images/thumbs/{stem}.jpg` — ширина 320, `quality 74`, `mozjpeg`;
  - `public/images/promo/mobile/{stem}.jpg` — 640×360 (16:9), `quality 76`, `fit: cover`, `position: centre`;
  - `public/images/promo/tablet/{stem}.jpg` — 1024×576;
  - `public/images/promo/desktop/{stem}.jpg` — 1280×720.

  Эти файлы соответствуют разметке, которую backend генерирует из `[[img src=/images/x.png ...]]` (см. 02-backend.md, `html_clean.py`).
- **`generate-favicons.mjs`** (Playwright): рендерит `public/favicon.svg` в PNG 16/32/120 (`favicon-16.png`, `favicon-32.png`, `favicon-120.png`), `apple-touch-icon.png` (120×120) и собирает `favicon.ico` из 16+32.
- `index.html` подключает `favicon.ico`, `favicon.svg`, `favicon-120.png`, `apple-touch-icon.png`, шрифты Google Fonts (`DM Sans`, `Outfit`), RSS-ссылку, OG-теги по умолчанию и инлайн-скрипт, который до загрузки React применяет сохранённые `theme` и `lang` (и ставит cookie `lang`), плюс критический CSS для фона (#0c0e14 тёмная / #f4f6fb светлая) против FOUC.

## 10. Темы, язык, cookie

- **Тема** (`ThemeContext`): `theme` в `localStorage` (`dark` по умолчанию / `light`), атрибут `data-theme` на `<html>`; CSS-переменные в `global.css`.
- **Язык** (`i18n/index.ts`, `utils/lang.ts`): `lang` в `localStorage` и cookie `lang=` (для nginx `map $cookie_lang $home_lang`), `html lang`; `getStoredLang()` (по умолчанию `ru`), `normalizeLang`, `localizePath(path, lang?)`; `setLocale(lang)` синхронизирует i18next и хранилища. Ресурсы — `src/locales/ru.json`, `en.json`, fallback — `en`.
- **Cookie-согласие** (`CookieConsentContext`): `cookie_consent` = `accepted`/`rejected` в `localStorage`, класс `has-cookie-banner` на `body`, компонент `CookieBanner`. **Согласие полностью клиентское**: `accept()`/`reject()` только пишут ключ в `localStorage` и обновляют состояние React; никаких `fetch`/XHR/`sendBeacon` и серверных эндпоинтов согласия нет (на backend нет и маршрутов про cookie — есть лишь поле `privacy_consent` в теле регистрации). Кнопки баннера — `type="button"`, форма не отправляется. Это закреплено тестом `src/contexts/CookieConsentContext.test.tsx`: клик по «Принять»/«Отклонить» не вызывает сеть и оставляет в `localStorage` единственный ключ `cookie_consent`. Нажатие «Принять» на локальной копии, таким образом, ничего не сообщает на сервер (тем более на прод).

## 11. Тесты фронтенда (Vitest)

`npm test` (или `npm run test:watch`). Конфиг — в `vite.config.ts` (`environment: 'jsdom'`, `globals: true`).

| Файл | Что проверяет |
|------|---------------|
| `src/api/cache.test.ts` | TTL-кэш, дедупликация запросов, `peekCached` |
| `src/api/paths.test.ts` | Построение путей квизов (`/{lang}/tests/{game}/{slug}[/play]`) |
| `src/api/prefetch.test.ts` | Предзагрузка кладёт данные в кэш |
| `src/router/routes.test.ts` | Конфигурация маршрутов (наличие ключевых путей; отсутствие удалённых легаси-маршрутов без языкового префикса) |
| `src/utils/lang.test.ts` | `getStoredLang`, `normalizeLang`, `localizePath` |
| `src/utils/mediaUrl.test.ts` | Резолвинг медиа-URL, кандидаты обложек, `?v=2` |
| `src/utils/prerender.test.ts` | `canonicalizeOrigin`, `isPrerender`, boot-чтение, готовность |
| `src/utils/quizMetaDescription.test.ts` | Шаблоны meta description для квизов |
| `src/hooks/usePageTitle.test.tsx` | Установка title/description/OG-мета |
| `src/data/serverRegions.test.ts` | Справочник регионов |
| `src/locales/catalog.test.ts` | Полнота и согласованность ключей ru/en |
| `src/utils/siteCopy.test.ts` | Статические тексты сайта, хелперы `utils/consent.ts` |
| `src/contexts/CookieConsentContext.test.tsx` | Cookie-баннер: accept/reject пишут только `localStorage.cookie_consent`, не вызывают `fetch`/XHR/`sendBeacon`, кнопки имеют `type="button"` |

## 12. Сборка и деплой (кратко)

Типичный прод-цикл на сервере (подробно — [07-deployment.md](07-deployment.md)):

```bash
npm ci
npx playwright install --with-deps chromium   # для пререндера и favicons
# backend уже запущен на 127.0.0.1:8000 (миграции + сиды)
npm run build                                  # favicons → promo covers → tsc → vite build → prerender
# содержимое dist/ копируется в web-root nginx (например /var/www/mobauniverse)
```

Файлы деплоя в репозитории: `nginx.conf` (основной конфиг сайта), `nginx-security-headers.conf` (HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy), `deploy/admin-allow.conf` (allowlist для `/admin`, по умолчанию `allow all;`), `deploy/renew-cert.sh` (продление Let's Encrypt через webroot + cron + reload nginx), `public/404.ru.html`, `public/404.en.html`.
