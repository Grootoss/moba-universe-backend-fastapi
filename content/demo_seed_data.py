"""Local-only demo content for `scripts/seed_demo.py`.

Not imported by production seed or migrations.
"""

from __future__ import annotations

from typing import Any

DEMO_PASSWORD = "demo12345"

# Tenth category, created only together with the demo articles.
DEMO_CATEGORY: dict[str, str] = {
    "slug": "items",
    "name_ru": "Предметы",
    "name_en": "Items",
}

DEMO_USERS: list[dict[str, Any]] = [
    {
        "email": "demo1@example.com",
        "username": "shadowfox",
        "nickname": "ShadowFox",
        "bio": "Играю в MLBB с третьего сезона. Люблю быстрый фарм и ротации через лес, всегда открыт к совместным каткам.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_shadowfox", "is_public": True},
            {"label": "Discord", "url": "https://discord.com/users/100000000000000001", "is_public": False},
        ],
        "party_status": "duo",
        "server_region": "cis",
        "voice_chat": "with",
        "vip_days": 0,
        "games": [{"game": "mlbb", "rank": "Mythical Honor", "roles": ["2", "3"]}],
    },
    {
        "email": "demo2@example.com",
        "username": "lunawave",
        "nickname": "LunaWave",
        "bio": "Роам-мейн. Обожаю ставить вижн, разменивать ульты и спасать союзников. Ищу стабильную пятёрку для ранкеда.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_lunawave", "is_public": True},
        ],
        "party_status": "full",
        "server_region": "europe",
        "voice_chat": "with",
        "vip_days": 0,
        "games": [{"game": "mlbb", "rank": "Mythical Glory", "roles": ["5"]}],
    },
    {
        "email": "demo3@example.com",
        "username": "ironpanda",
        "nickname": "IronPanda",
        "bio": "Перешёл в Dota 2 из мобильных MOBA. Играю на сложной и в миду, стараюсь держать темп и не терять карту из виду.",
        "social_links": [
            {"label": "Discord", "url": "https://discord.com/users/100000000000000003", "is_public": True},
        ],
        "party_status": "trio",
        "server_region": "cis",
        "voice_chat": "with",
        "vip_days": 0,
        "games": [{"game": "dota2", "rank": "Divine", "roles": ["3", "2"]}],
    },
    {
        "email": "demo4@example.com",
        "username": "zephyr",
        "nickname": "Zephyr",
        "bio": "ADK-игрок в LoL. Могу сыграть и мид, если нужно закрыть драфт. Спокойно отношусь к поражениям и люблю разбирать матчи.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_zephyr", "is_public": False},
            {"label": "Discord", "url": "https://discord.com/users/100000000000000004", "is_public": True},
        ],
        "party_status": "party",
        "server_region": "europe",
        "voice_chat": "without",
        "vip_days": 0,
        "games": [{"game": "lol", "rank": "Diamond", "roles": ["4", "3"]}],
    },
    {
        "email": "demo5@example.com",
        "username": "mirage",
        "nickname": "Mirage",
        "bio": "Играю в Wild Rift на топе, ценю короткие размены и контроль волны. Свободен по вечерам в будни.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_mirage", "is_public": True},
        ],
        "party_status": "party",
        "server_region": "mena",
        "voice_chat": "without",
        "vip_days": 0,
        "games": [{"game": "wildrift", "rank": "Master", "roles": ["1"]}],
    },
    {
        "email": "demo6@example.com",
        "username": "kraken",
        "nickname": "Kraken",
        "bio": "Лесник из Юго-Восточной Азии. Держу темп ранних ганков и всегда слежу за таймингом черепахи и лорда.",
        "social_links": [
            {"label": "Discord", "url": "https://discord.com/users/100000000000000006", "is_public": True},
        ],
        "party_status": "duo",
        "server_region": "sea",
        "voice_chat": "with",
        "vip_days": 0,
        "games": [{"game": "mlbb", "rank": "Mythic 1-24 stars", "roles": ["2"]}],
    },
    {
        "email": "demo7@example.com",
        "username": "nova",
        "nickname": "Nova",
        "bio": "Honor of Kings, мид и фарм-лейн. Люблю гибкие пики, которые можно переставить под драфт команды.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_nova", "is_public": True},
            {"label": "Discord", "url": "https://discord.com/users/100000000000000007", "is_public": True},
        ],
        "party_status": "party",
        "server_region": "ea",
        "voice_chat": "with",
        "vip_days": 0,
        "games": [{"game": "hok", "rank": "King", "roles": ["3", "4"]}],
    },
    {
        "email": "demo8@example.com",
        "username": "raven",
        "nickname": "Raven",
        "bio": "Arena of Valor, играю на стрелке. Всегда на связи в Telegram, отвечаю быстро.",
        "social_links": [
            {"label": "Telegram", "url": "https://t.me/demo_raven", "is_public": True},
        ],
        "party_status": "party",
        "server_region": "na",
        "voice_chat": "with",
        "vip_days": 7,
        "games": [{"game": "aov", "rank": "Conqueror", "roles": ["4"]}],
    },
    {
        "email": "demo9@example.com",
        "username": "tundra",
        "nickname": "Tundra",
        "bio": "Smite, поддержка и лес. Спокойный тиммейт, который не тильтует после первой ошибки.",
        "social_links": [
            {"label": "Discord", "url": "https://discord.com/users/100000000000000009", "is_public": False},
        ],
        "party_status": "none",
        "server_region": "oce",
        "voice_chat": "without",
        "vip_days": 0,
        "games": [{"game": "smite", "rank": "Diamond", "roles": ["5", "2"]}],
    },
]

DEMO_ARTICLES: list[dict[str, Any]] = [
    {
        "slug": "how-to-climb-to-mythic",
        "category": "ranks",
        "cover_image": "/images/season-07.png",
        "translations": {
            "ru": {
                "title": "Как стабильно подняться в Mythic: план на сезон",
                "excerpt": (
                    "Разбираем, как перестать буксовать в ранкеде: выбор цели, короткий пул героев, "
                    "дисциплина по таймингам и разбор поражений, которые приводят в Mythic."
                ),
                "content": (
                    "<p>Ранкед редко ломается из-за одного героя или одной катки. Чаще всего игрок "
                    "застревает, потому что играет много, но без системы: меняет героев каждый матч, "
                    "злится после поражений и не делает выводов. Ниже — план, который работает "
                    "в соло-очереди и не требует играть по восемь часов в день.</p>"
                    "<h2>1. Определите одну цель на сезон</h2>"
                    "<p>Цель должна быть измеримой и привязанной к действиям, а не к цифре рейтинга. "
                    "«Подняться в Mythic» — это результат, а не план. План звучит так:</p>"
                    "<ul><li>играть не более трёх ранкед-матчей подряд за сессию;</li>"
                    "<li>каждый матч заканчивать коротким выводом в заметках;</li>"
                    "<li>раз в неделю смотреть один свой реплей целиком.</li></ul>"
                    "<h2>2. Сократите пул героев</h2>"
                    "<p>До Mythic достаточно двух-трёх героев на основную роль и одного запасного на "
                    "случай, когда основного забирают или он не вписывается в драфт. Глубина "
                    "владения важнее ширины: на одном герое вы быстрее начинаете замечать тайминги "
                    "и перестаёте тратить внимание на управление.</p>"
                    "<h2>3. Играйте по таймингам, а не по эмоциям</h2>"
                    "<p>У каждой роли есть повторяющийся каркас матча: первые минуты на линии, "
                    "борьба за черепаху, ротации к миду, лорд. Когда вы знаете, что будет через "
                    "тридцать секунд, вам проще отказаться от плохого размена и не гнаться за "
                    "случайным фрагом.</p>"
                    "[[img src=/images/season-07.png w=1280 h=720 alt=План сезона для подъёма в Mythic]]"
                    "<h2>4. Ведите дневник поражений</h2>"
                    "<p>После каждого поражения записывайте одну повторяющуюся ошибку — не "
                    "«тиммейты плохие», а конкретное действие: «пошёл в лес без вижна», «не "
                    "забрал волну перед ротацией», «профукал ульту на танка». Через десять "
                    "записей вы увидите одну-две привычки, которые стоят вам большинства "
                    "поражений.</p>"
                    "<h2>5. Отдыхайте после двух поражений</h2>"
                    "<p>Вторая-третья неудача подряд почти всегда ухудшает решения. Короткий "
                    "перерыв на десять минут, вода и растяжка экономят больше очков, чем ещё один "
                    "матч «на злости».</p>"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> вы проиграли три матча подряд на разных героях. "
                    "Остановитесь, откройте реплей последнего боя и выпишите одну повторяющуюся "
                    "ошибку — например, смерть на линии без видения вражеского леса. На следующую "
                    "сессию ставьте цель: не умирать на линии первые четыре минуты.</p>"
                ),
            },
            "en": {
                "title": "How to Climb to Mythic Consistently: A Season Plan",
                "excerpt": (
                    "Why ranked plateaus happen and how to fix it: one clear goal, a short hero pool, "
                    "timing discipline and a simple loss journal that gets you to Mythic."
                ),
                "content": (
                    "<p>Ranked rarely breaks because of a single hero or a single match. Players "
                    "usually stall because they play a lot without a system: swapping heroes every "
                    "game, tilting after losses and never drawing conclusions. Here is a plan that "
                    "works in solo queue and does not require playing eight hours a day.</p>"
                    "<h2>1. Pick one goal for the season</h2>"
                    "<p>The goal must be measurable and tied to actions, not to a rank number. "
                    "&quot;Reach Mythic&quot; is an outcome, not a plan. A plan sounds like this:</p>"
                    "<ul><li>play no more than three ranked matches in a row per session;</li>"
                    "<li>end every match with a one-line takeaway in your notes;</li>"
                    "<li>review one full replay of your own once a week.</li></ul>"
                    "<h2>2. Shrink your hero pool</h2>"
                    "<p>Up to Mythic, two or three heroes on your main role plus one backup is "
                    "enough for the rare cases when your pick is taken or does not fit the draft. "
                    "Depth beats width: on one hero you start noticing timings sooner and stop "
                    "spending attention on basic controls.</p>"
                    "<h2>3. Play by timings, not by emotion</h2>"
                    "<p>Every role has a repeating match skeleton: the first lane minutes, the "
                    "fight for the turtle, rotations to mid, the Lord. When you know what happens "
                    "thirty seconds from now, it is easier to skip a bad trade and stop chasing "
                    "random kills.</p>"
                    "[[img src=/images/season-07.png w=1280 h=720 alt=Season plan for climbing to Mythic]]"
                    "<h2>4. Keep a loss journal</h2>"
                    "<p>After every loss, write down one repeating mistake — not &quot;bad "
                    "teammates&quot;, but a concrete action: &quot;entered the jungle without "
                    "vision&quot;, &quot;missed the wave before rotating&quot;, &quot;wasted my "
                    "ultimate on a tank&quot;. Ten entries later you will see one or two habits "
                    "costing you most of your losses.</p>"
                    "<h2>5. Take a break after two losses</h2>"
                    "<p>A second or third loss in a row almost always hurts your decisions. A ten "
                    "minute break with water and a stretch saves more points than one more "
                    "&quot;angry&quot; game.</p>"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> you lost three matches in a row on different "
                    "heroes. Stop, open the replay of the last game and write down one repeating "
                    "mistake — for instance, dying in lane without seeing the enemy jungle. For the "
                    "next session, set one goal: do not die in lane for the first four minutes.</p>"
                ),
            },
        },
    },
    {
        "slug": "how-to-review-replays",
        "category": "replays",
        "cover_image": "/images/replay-04.png",
        "translations": {
            "ru": {
                "title": "Как разбирать реплеи: 5 шагов от ошибки до вывода",
                "excerpt": (
                    "Пошаговый разбор собственного реплея: на что смотреть в первые минуты, "
                    "как находить повторяющиеся ошибки и превращать их в план тренировок."
                ),
                "content": (
                    "<p>Реплей — самый недооценённый инструмент роста. Один матч, разобранный "
                    "внимательно, даёт больше, чем пять сыгранных на автопилоте. Главное — "
                    "смотреть запись с конкретным вопросом, а не перематывать красивые моменты.</p>"
                    "<h2>Шаг 1. Выберите один вопрос</h2>"
                    "<p>Не пытайтесь разобрать всё сразу. Сфокусируйтесь на одном: «почему я "
                    "умирал на линии», «как я терял преимущество после первого убийства», "
                    "«куда я ротировался перед черепахой». Один вопрос — один просмотр.</p>"
                    "<h2>Шаг 2. Смотрите со свободной камерой</h2>"
                    "<p>Отключите слежение за героем и посмотрите, что происходит на карте в "
                    "момент вашего решения. Часто выясняется, что вражеский лесник был виден "
                    "пять секунд назад, а мид уже ушёл в сторону вашей линии.</p>"
                    "<h2>Шаг 3. Остановитесь за 5 секунд до ошибки</h2>"
                    "<p>Ошибка редко начинается в момент смерти. Она начинается там, где вы "
                    "вышли из-под башни, потратили мигание или пошли через реку без вижна. "
                    "Остановите запись до принятия решения и спросите себя, какие варианты "
                    "были доступны.</p>"
                    "[[img src=/images/replay-04.png w=1280 h=720 alt=Разбор реплея с открытой картой]]"
                    "<h2>Шаг 4. Сформулируйте вывод одной фразой</h2>"
                    "<p>Хороший вывод звучит как инструкция: «если вражеский лес пропал с "
                    "миникарты, не толкаю волну дальше реки без вижна». Плохой — «надо играть "
                    "аккуратнее». Инструкцию можно проверить в следующем матче.</p>"
                    "<h2>Шаг 5. Проверьте вывод в игре</h2>"
                    "<p>Возьмите один вывод на следующую сессию. Если он подтвердился — "
                    "запишите его в постоянный список правил. Если нет — вернитесь к реплею и "
                    "уточните формулировку.</p>"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> вы посмотрели реплей и увидели, что три из "
                    "четырёх смертей случились после того, как вы толкали волну к вражеской "
                    "башне без видения леса. Вывод: «после 3:00 не перехожу центр реки, пока "
                    "лесник врага не засветится».</p>"
                ),
            },
            "en": {
                "title": "How to Review Replays: 5 Steps from Mistake to Insight",
                "excerpt": (
                    "A step-by-step method for reviewing your own replay: what to look at in the "
                    "first minutes, how to spot repeating mistakes and turn them into a practice plan."
                ),
                "content": (
                    "<p>A replay is the most underrated improvement tool. One match watched "
                    "carefully teaches more than five games played on autopilot. The key is to "
                    "watch with a specific question instead of skipping to flashy moments.</p>"
                    "<h2>Step 1. Pick one question</h2>"
                    "<p>Do not try to analyse everything at once. Focus on one thing: &quot;why "
                    "did I keep dying in lane&quot;, &quot;how did I throw my first-kill "
                    "lead&quot;, &quot;where did I rotate before the turtle&quot;. One question "
                    "per viewing.</p>"
                    "<h2>Step 2. Watch with a free camera</h2>"
                    "<p>Turn off hero lock and look at what the map was doing when you made your "
                    "decision. You will often find that the enemy jungler was visible five seconds "
                    "earlier and that mid had already moved toward your lane.</p>"
                    "<h2>Step 3. Pause five seconds before the mistake</h2>"
                    "<p>A mistake rarely starts at the moment of death. It starts when you stepped "
                    "out from under the tower, spent your dash or walked through the river without "
                    "vision. Pause before the decision and ask what options were available.</p>"
                    "[[img src=/images/replay-04.png w=1280 h=720 alt=Reviewing a replay with the map open]]"
                    "<h2>Step 4. Write the takeaway as one sentence</h2>"
                    "<p>A good takeaway reads like an instruction: &quot;when the enemy jungler "
                    "disappears from the minimap, stop pushing the wave past the river without "
                    "vision&quot;. A bad one is &quot;play safer&quot;. An instruction can be "
                    "tested in the next match.</p>"
                    "<h2>Step 5. Test the takeaway in a game</h2>"
                    "<p>Take one takeaway into your next session. If it holds up, move it to your "
                    "permanent list of rules. If not, go back to the replay and sharpen the "
                    "wording.</p>"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> your replay shows that three of four deaths "
                    "happened after you pushed the wave to the enemy tower without jungle vision. "
                    "The takeaway: &quot;after 3:00 I never cross the river centre until the enemy "
                    "jungler shows&quot;.</p>"
                ),
            },
        },
    },
    {
        "slug": "mlbb-roles-guide",
        "category": "roles",
        "cover_image": "/images/roles-03.png",
        "translations": {
            "ru": {
                "title": "Роли в MLBB: кто за что отвечает на карте",
                "excerpt": (
                    "Эксп, лес, мид, золото и роам: обязанности каждой роли, типичные ошибки "
                    "и что важно понимать союзникам, чтобы играть слаженно."
                ),
                "content": (
                    "<p>В Mobile Legends пять ролей, и каждая отвечает за свой участок карты и "
                    "свой тип ресурсов. Понимание зон ответственности помогает не только играть "
                    "на своей роли, но и правильно читать намерения союзников.</p>"
                    "<h2>Эксп — стабильность и давление на линии</h2>"
                    "<p>Эксп-лейнер держит сложную боковую линию, собирает опыт и старается "
                    "выиграть размен один на один. Его задача — не дать вражескому лесу "
                    "безнаказанно заходить в вашу половину и вовремя подключаться к целям.</p>"
                    "<h2>Лес — темп и контроль целей</h2>"
                    "<p>Лесник задаёт темп первых минут: чистит лагеря, ищет ганки и следит за "
                    "таймингом черепахи и лорда. Хороший лес не гонится за каждым фрагом, а "
                    "выбирает ганки, после которых команда получает ресурс или башню.</p>"
                    "<h2>Мид — центр карты</h2>"
                    "<p>Мид быстрее всех добирается до любой стычки. Он контролирует реку, "
                    "помогает лесу на инвейдах и первым приходит на помощь к боковым линиям. "
                    "Ошибка мида — застрять на линии, когда рядом идёт драка.</p>"
                    "<h2>Золото — урон и масштабирование</h2>"
                    "<p>Золотая линия отвечает за основной урон в поздней игре. Ей важно "
                    "выживать в первые минуты, добирать волны и не лезть в драки без "
                    "поддержки роама.</p>"
                    "<h2>Роам — информация и защита</h2>"
                    "<p>Роам жертвует фармом ради контроля карты: ставит вижн, ищет вражеского "
                    "лесника, прикрывает золотую линию и инициирует драки. Хороший роам — это "
                    "глаза и щит команды.</p>"
                    "[[img src=/images/roles-03.png w=1280 h=720 alt=Роли в Mobile Legends Bang Bang]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> роам уходит в лес к вражескому баффу на "
                    "первой минуте, светит маршрут лесника и возвращается к золотой линии. "
                    "В это время мид толкает волну и смещается к реке — команда одновременно "
                    "получает информацию и контроль центра карты.</p>"
                ),
            },
            "en": {
                "title": "MLBB Roles: Who Does What on the Map",
                "excerpt": (
                    "Exp, jungle, mid, gold and roam: the responsibilities of each role, common "
                    "mistakes and what teammates need to know to play together."
                ),
                "content": (
                    "<p>Mobile Legends has five roles, and each one owns a part of the map and a "
                    "type of resource. Understanding responsibilities helps you play your role "
                    "and read your teammates' intentions.</p>"
                    "<h2>Exp — stability and lane pressure</h2>"
                    "<p>The exp laner holds the tough side lane, collects experience and tries to "
                    "win one-on-one trades. His job is to deny the enemy jungle free entry into "
                    "your side and to join objectives on time.</p>"
                    "<h2>Jungle — tempo and objective control</h2>"
                    "<p>The jungler sets the pace of the early game: clears camps, looks for "
                    "ganks and tracks turtle and Lord timings. A good jungler does not chase every "
                    "kill, but picks ganks that earn the team a resource or a tower.</p>"
                    "<h2>Mid — the centre of the map</h2>"
                    "<p>Mid reaches any skirmish first. He controls the river, helps the jungle "
                    "on invades and rotates to the side lanes earliest. A mid mistake is getting "
                    "stuck in lane while a fight is happening nearby.</p>"
                    "<h2>Gold — damage and scaling</h2>"
                    "<p>The gold lane provides the main late-game damage. It needs to survive the "
                    "first minutes, catch waves and avoid fights without roam support.</p>"
                    "<h2>Roam — information and protection</h2>"
                    "<p>The roamer gives up farm for map control: places vision, hunts the enemy "
                    "jungler, covers the gold lane and starts fights. A good roamer is the "
                    "team's eyes and shield.</p>"
                    "[[img src=/images/roles-03.png w=1280 h=720 alt=Roles in Mobile Legends Bang Bang]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> the roamer walks to the enemy buff at minute "
                    "one, reveals the jungler's route and returns to the gold lane. Meanwhile mid "
                    "pushes the wave and moves toward the river — the team gains both information "
                    "and control of the map centre.</p>"
                ),
            },
        },
    },
    {
        "slug": "ranked-hero-pool",
        "category": "heroes",
        "cover_image": "/images/mainrole-01.png",
        "translations": {
            "ru": {
                "title": "Пул героев для ранкеда: сколько и каких героев держать",
                "excerpt": (
                    "Как собрать рабочий пул героев под свою роль: основная, запасная и "
                    "ситуативная опции, критерии выбора и типичные ошибки при расширении пула."
                ),
                "content": (
                    "<p>Вопрос «сколько героев нужно уметь» обычно решается просто: столько, "
                    "чтобы вас не выбило из игры драфтом и чтобы вы успевали наиграть на каждом "
                    "достаточно матчей.</p>"
                    "<h2>Базовый пул: 2 + 1</h2>"
                    "<p>Для большинства игроков достаточно двух комфортных героев на основной "
                    "роли и одного запасного. Первый — тот, которого вы знаете лучше всего, "
                    "второй — герой с другим типом урона или контроля, чтобы не страдать от "
                    "контрпика.</p>"
                    "<h2>Критерии выбора</h2>"
                    "<ul><li>герой вам нравится — иначе вы быстро бросите его после серии поражений;</li>"
                    "<li>у него понятный план на игру: вы знаете, что делать в первые минуты;</li>"
                    "<li>он не требует идеальной координации с командой на каждом шаге.</li></ul>"
                    "<h2>Запасной герой</h2>"
                    "<p>Запасной нужен на случай, когда основного забирают или он плохо "
                    "вписывается в драфт. Выбирайте того, кто закрывает слабое место пула, "
                    "а не просто модного героя из патча.</p>"
                    "<h2>Когда расширять пул</h2>"
                    "<p>Когда вы стабильно отыгрываете свои матчи и чувствуете, что упираетесь "
                    "в потолок конкретного героя. Добавляйте по одному новому герою за раз и "
                    "давайте себе хотя бы 10–15 матчей, прежде чем делать выводы.</p>"
                    "[[img src=/images/mainrole-01.png w=1280 h=720 alt=Пул героев для ранкеда]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> вы играете на золотой линии. Основной пул — "
                    "дальний стрелок с сильным лейт-геймом, запасной — гибкий боец, которого "
                    "можно взять, если вражеская команда собрала много брони и рывков.</p>"
                ),
            },
            "en": {
                "title": "Ranked Hero Pool: How Many Heroes to Master and Which Ones",
                "excerpt": (
                    "How to build a working hero pool for your role: main, backup and situational "
                    "picks, selection criteria and common mistakes when widening your pool."
                ),
                "content": (
                    "<p>The question &quot;how many heroes do I need&quot; usually has a simple "
                    "answer: enough that the draft cannot push you off your role, and few enough "
                    "that you play each of them often.</p>"
                    "<h2>The base pool: 2 + 1</h2>"
                    "<p>For most players, two comfortable heroes on the main role plus one backup "
                    "is enough. The first is the hero you know best, the second has a different "
                    "damage or control profile so counters hurt less.</p>"
                    "<h2>Selection criteria</h2>"
                    "<ul><li>you actually enjoy the hero — otherwise you will drop it after a losing streak;</li>"
                    "<li>the hero has a clear game plan: you know what to do in the first minutes;</li>"
                    "<li>the hero does not need perfect team coordination at every step.</li></ul>"
                    "<h2>The backup hero</h2>"
                    "<p>A backup covers the case when your main is taken or does not fit the "
                    "draft. Pick the hero who covers a weakness of the pool, not just the most "
                    "popular flavor-of-the-patch hero.</p>"
                    "<h2>When to widen the pool</h2>"
                    "<p>When you perform consistently and feel capped on a specific hero. Add one "
                    "new hero at a time and give yourself at least 10–15 matches before judging "
                    "the result.</p>"
                    "[[img src=/images/mainrole-01.png w=1280 h=720 alt=Ranked hero pool]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> you play the gold lane. Your main pool is a "
                    "long-range marksman with strong late game; the backup is a flexible fighter "
                    "you can pick when the enemy team stacks armour and dashes.</p>"
                ),
            },
        },
    },
    {
        "slug": "macro-rotations-and-timings",
        "category": "macro",
        "cover_image": "/images/minimap-06.png",
        "translations": {
            "ru": {
                "title": "Макро-основы: ротации, тайминги и контроль целей",
                "excerpt": (
                    "Что такое макро в MOBA и как оно выглядит на практике: волны, ротации, "
                    "видение карты и подготовка к черепахе и лорду без хаотичных драк."
                ),
                "content": (
                    "<p>Макро — это умение принимать решения на карте: куда идти, когда "
                    "толкать волну и какую цель забирать следующей. Хорошее макро превращает "
                    "случайные убийства в башни, черепах и лорда.</p>"
                    "<h2>Волна — основа ротаций</h2>"
                    "<p>Перед тем как уйти с линии, задайте вопрос: что будет с волной? Если "
                    "вы уходите, оставив большую волну у вражеской башни, вы теряете опыт и "
                    "дарите врагу инициативу. Сначала толкните волну, потом ротируйтесь.</p>"
                    "<h2>Тайминги целей</h2>"
                    "<p>Черепаха и лорд — это не просто монстры, а причина меняться сторонами "
                    "карты. За 20–30 секунд до респауна команда должна знать, где стоит враг, "
                    "и заранее занять позиции. Начинать готовиться в момент, когда цель уже "
                    "появилась, обычно поздно.</p>"
                    "<h2>Видение — информация до драки</h2>"
                    "<p>Глаз на реке или в вражеском лесу часто ценнее одного убийства. Он "
                    "позволяет увидеть ротацию врага и либо принять бой выгодно, либо "
                    "спокойно забрать башню с другой стороны карты.</p>"
                    "<h2>Размен целей</h2>"
                    "<p>Если вы не можете забрать цель, заберите что-то другое: башню, волну, "
                    "вражеский лагерь. Постоянная работа с картой важнее, чем попытка выиграть "
                    "один идеальный бой.</p>"
                    "[[img src=/images/minimap-06.png w=1280 h=720 alt=Макро и контроль карты в MOBA]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> до респауна лорда остаётся 25 секунд. Роам "
                    "ставит вижн в реке и у входа в лордову яму, мид толкает волну и "
                    "смещается к центру, а эксп и золото не заходят на вражескую половину — "
                    "команда встречает лорда в полном составе.</p>"
                ),
            },
            "en": {
                "title": "Macro Basics: Rotations, Timings and Objective Control",
                "excerpt": (
                    "What macro means in a MOBA and how it looks in practice: waves, rotations, "
                    "map vision and preparing for the turtle and Lord without chaotic fights."
                ),
                "content": (
                    "<p>Macro is the skill of making decisions on the map: where to go, when to "
                    "push a wave and which objective to take next. Good macro turns random kills "
                    "into towers, turtles and Lords.</p>"
                    "<h2>The wave is the basis of rotations</h2>"
                    "<p>Before leaving a lane, ask what happens to the wave. If you leave a big "
                    "wave at the enemy tower, you lose experience and hand over initiative. Push "
                    "the wave first, rotate second.</p>"
                    "<h2>Objective timings</h2>"
                    "<p>The turtle and the Lord are not just monsters — they change which side "
                    "of the map matters. Twenty to thirty seconds before a respawn, the team "
                    "should know where the enemy is and take positions early. Starting to get "
                    "ready when the objective has already spawned is usually too late.</p>"
                    "<h2>Vision is information before the fight</h2>"
                    "<p>A ward on the river or in the enemy jungle is often worth more than a "
                    "kill. It reveals enemy rotations so you can either take a favourable fight "
                    "or calmly take a tower on the other side of the map.</p>"
                    "<h2>Trading objectives</h2>"
                    "<p>If you cannot take an objective, take something else: a tower, a wave, "
                    "an enemy camp. Constant map pressure matters more than trying to win one "
                    "perfect fight.</p>"
                    "[[img src=/images/minimap-06.png w=1280 h=720 alt=Macro and map control in a MOBA]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> the Lord respawns in 25 seconds. The roamer "
                    "places vision on the river and at the Lord pit entrance, mid pushes the "
                    "wave and moves toward the centre, and exp and gold avoid the enemy side — "
                    "the team meets the Lord at full strength.</p>"
                ),
            },
        },
    },
    {
        "slug": "controlling-tilt",
        "category": "mental",
        "cover_image": "/images/tilt-08.png",
        "translations": {
            "ru": {
                "title": "Тильт в ранкеде: как вернуть концентрацию после поражений",
                "excerpt": (
                    "Почему тильт рушит решения и какие приёмы помогают вернуться в игру: "
                    "правило двух поражений, дыхание, фокус на действиях и уважение к "
                    "собственному времени."
                ),
                "content": (
                    "<p>Тильт — это не слабость характера, а нормальная реакция на серию "
                    "неудач. Проблема в том, что в этом состоянии вы принимаете решения хуже, "
                    "чем могли бы, и теряете очки, которые легко было бы сохранить.</p>"
                    "<h2>Замечайте ранние признаки</h2>"
                    "<p>Тильт начинается задолго до того, как вы напишете что-то в чат. Первые "
                    "звоночки: ускоренный темп кликов, желание отомстить конкретному врагу, "
                    "потеря счёта времени и игнорирование миникарты.</p>"
                    "<h2>Правило двух поражений</h2>"
                    "<p>Договоритесь с собой: после двух поражений подряд — стоп. Даже если "
                    "кажется, что «ещё одна катка всё исправит», статистически она чаще "
                    "заканчивается хуже.</p>"
                    "<h2>Фокус на действиях, а не на результате</h2>"
                    "<p>В матче, который уже складывается плохо, переключитесь на выполнимые "
                    "цели: не умирать, ставить вижн, толкать волну перед дракой. Маленькие "
                    "выполненные задачи возвращают чувство контроля.</p>"
                    "<h2>Пауза на десять минут</h2>"
                    "<p>Встаньте из-за компьютера, выпейте воды, сделайте растяжку. Короткая "
                    "физическая пауза снижает напряжение и помогает вернуться к игре с чистой "
                    "головой.</p>"
                    "[[img src=/images/tilt-08.png w=1280 h=720 alt=Контроль тильта в ранкеде]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> вы проиграли два матча подряд, и третий "
                    "начинается с неудачной драки на первой минуте. Вместо того чтобы "
                    "продолжать гнаться за фрагами, вы переключаетесь на безопасный фарм, "
                    "помогаете роаму с вижном и ждёте ошибки врага — это и есть игра без "
                    "тильта.</p>"
                ),
            },
            "en": {
                "title": "Tilt in Ranked: How to Regain Focus After Losses",
                "excerpt": (
                    "Why tilt ruins decisions and which habits bring you back: the two-loss rule, "
                    "breathing, focusing on actions and respecting your own time."
                ),
                "content": (
                    "<p>Tilt is not a character flaw — it is a normal reaction to a losing "
                    "streak. The problem is that in this state you make worse decisions than you "
                    "could and lose points that were easy to keep.</p>"
                    "<h2>Notice the early signs</h2>"
                    "<p>Tilt starts long before you type anything in chat. Early signals: faster "
                    "clicking, a wish to get revenge on one specific enemy, losing track of time "
                    "and ignoring the minimap.</p>"
                    "<h2>The two-loss rule</h2>"
                    "<p>Make a deal with yourself: after two losses in a row, stop. Even if it "
                    "feels like &quot;one more game will fix everything&quot;, statistically "
                    "that game tends to end worse.</p>"
                    "<h2>Focus on actions, not on the result</h2>"
                    "<p>In a match that is already going badly, switch to achievable goals: do "
                    "not die, place vision, push a wave before a fight. Small completed tasks "
                    "bring back a sense of control.</p>"
                    "<h2>A ten-minute break</h2>"
                    "<p>Stand up from your computer, drink water, stretch. A short physical "
                    "break lowers tension and helps you return with a clear head.</p>"
                    "[[img src=/images/tilt-08.png w=1280 h=720 alt=Controlling tilt in ranked]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> you lost two games in a row and the third "
                    "starts with a bad fight at minute one. Instead of chasing revenge kills, "
                    "you switch to safe farming, help the roamer with vision and wait for the "
                    "enemy's mistake — that is playing without tilt.</p>"
                ),
            },
        },
    },
    {
        "slug": "draft-picks-and-bans",
        "category": "draft",
        "cover_image": "/images/pool-05.png",
        "translations": {
            "ru": {
                "title": "Драфт в MLBB: как читать пики и баны",
                "excerpt": (
                    "Как устроен драфт в Mobile Legends: порядок пиков, роль банов, "
                    "синергии, контрпики и простые правила, которые помогают не проиграть "
                    "игру ещё до старта."
                ),
                "content": (
                    "<p>Драфт — это первая настоящая дуэль матча. Даже сильная команда может "
                    "проиграть на этапе выбора героев, если собрать пять одинаковых по задаче "
                    "персонажей или оставить без ответа ключевую угрозу врага.</p>"
                    "<h2>Порядок пиков</h2>"
                    "<p>В стандартном драфте каждая команда делает по пять пиков и по три "
                    "бана. Первые пики обычно забирают гибких героев, которых сложно "
                    "контрить, последние — тех, кто закрывает конкретные потребности команды: "
                    "танка, инициатора или урон по броне.</p>"
                    "<h2>Зачем нужны баны</h2>"
                    "<p>Баны убирают из игры героев, которые слишком сильно влияют на матч "
                    "или неудобны вашей команде. Не тратьте баны на «модных» героев, если "
                    "никто в команде не умеет против них играть — лучше баньте то, с чем "
                    "действительно возникают проблемы.</p>"
                    "<h2>Синергия важнее индивидуальной силы</h2>"
                    "<p>Команда с контролем и инициацией выигрывает драки даже без самого "
                    "большого урона. Смотрите, чтобы в составе были: кто начинает бой, кто "
                    "наносит основной урон и кто защищает стрелка.</p>"
                    "<h2>Контрпики</h2>"
                    "<p>Последние пики — лучшее время, чтобы ответить на самые опасные угрозы "
                    "врага. Если у соперника много мобильных героев, берите контроль; если "
                    "много танков — урон по процентам здоровья.</p>"
                    "[[img src=/images/pool-05.png w=1280 h=720 alt=Драфт и выбор героев в MLBB]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> враг первым пиком берёт мобильного убийцу. "
                    "Ваша команда не паникует, а в последних пиках добирает героя с жёстким "
                    "контролем и танка с инициацией — убийце просто некуда входить в драку.</p>"
                ),
            },
            "en": {
                "title": "MLBB Draft: How to Read Picks and Bans",
                "excerpt": (
                    "How the Mobile Legends draft works: pick order, the role of bans, "
                    "synergies, counter-picks and simple rules that stop you from losing the "
                    "game before it starts."
                ),
                "content": (
                    "<p>The draft is the first real duel of the match. Even a strong team can "
                    "lose at the hero selection stage by picking five heroes with the same job "
                    "or leaving a key enemy threat unanswered.</p>"
                    "<h2>Pick order</h2>"
                    "<p>In a standard draft each team makes five picks and three bans. Early "
                    "picks usually take flexible heroes who are hard to counter; late picks "
                    "fill specific team needs: a tank, an initiator or armour shred.</p>"
                    "<h2>Why bans matter</h2>"
                    "<p>Bans remove heroes that swing matches too hard or are uncomfortable for "
                    "your team. Do not spend bans on &quot;popular&quot; heroes if nobody on "
                    "your team can play against them — ban what actually gives you trouble.</p>"
                    "<h2>Synergy beats individual power</h2>"
                    "<p>A team with control and initiation wins fights even without the highest "
                    "damage. Make sure your lineup has someone who starts the fight, someone who "
                    "deals the main damage and someone who protects the marksman.</p>"
                    "<h2>Counter-picks</h2>"
                    "<p>Last picks are the best time to answer the enemy's most dangerous "
                    "threats. Against many mobile heroes, pick control; against heavy tanks, "
                    "pick percentage-health damage.</p>"
                    "[[img src=/images/pool-05.png w=1280 h=720 alt=Draft and hero selection in MLBB]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> the enemy first-picks a mobile assassin. Your "
                    "team does not panic and uses the last picks for a hard-control hero and an "
                    "initiating tank — now the assassin has no safe way into a fight.</p>"
                ),
            },
        },
    },
    {
        "slug": "first-steps-mlbb",
        "category": "beginners",
        "cover_image": "/images/article-9.png",
        "translations": {
            "ru": {
                "title": "Первые шаги в MLBB: что выучить до первого ранкеда",
                "excerpt": (
                    "С чего начать новичку в Mobile Legends: управление, одна роль, "
                    "простые правила фарма и поведения на линии, чтобы первый ранкед не "
                    "превратился в хаос."
                ),
                "content": (
                    "<p>Mobile Legends прощает многое, но первые недели лучше потратить не на "
                    "погоню за рангом, а на базовые навыки. Они ускорят прогресс сильнее "
                    "любого гайда на конкретного героя.</p>"
                    "<h2>1. Настройте управление</h2>"
                    "<p>Проверьте раскладку кнопок и режимы прицеливания. Включите отображение "
                    "здоровья героев над головой и выберите удобный размер миникарты — "
                    "информация на экране важнее красивой картинки.</p>"
                    "<h2>2. Выберите одну роль и одного героя</h2>"
                    "<p>Для старта отлично подходит золотая линия или мид: там проще понять "
                    "фарм и размены. Возьмите одного простого героя и отыграйте на нём "
                    "десяток матчей, прежде чем пробовать других.</p>"
                    "<h2>3. Учитесь фармить</h2>"
                    "<p>Убийства приятны, но ресурс даёт волна и лагеря. Старайтесь не "
                    "пропускать волны без причины: каждая пропущенная линия — это отставание "
                    "в опыте и золоте, которое потом трудно догнать.</p>"
                    "<h2>4. Смотрите на миникарту</h2>"
                    "<p>Приучите себя смотреть на карту каждые несколько секунд и после "
                    "каждого убийства. Если вражеский герой пропал из виду — отойдите ближе "
                    "к башне, пока он снова не появится.</p>"
                    "<h2>5. Не геройствуйте в одиночку</h2>"
                    "<p>В начале играйте рядом с командой и не заходите далеко на вражескую "
                    "половину без видения. Побеждает не тот, кто больше рискует, а тот, кто "
                    "реже дарит врагу бесплатные очки.</p>"
                    "[[img src=/images/article-9.png w=1280 h=720 alt=Первые шаги в Mobile Legends]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> первые три минуты новичок не идёт за "
                    "фрагами, а спокойно добирает волны у своей башни, ставит вижн в кустах "
                    "у реки и отходит назад, когда вражеский лес пропал с карты. Уже этих "
                    "привычек достаточно, чтобы не отставать по ресурсу.</p>"
                ),
            },
            "en": {
                "title": "First Steps in MLBB: What to Learn Before Your First Ranked Game",
                "excerpt": (
                    "Where a Mobile Legends beginner should start: controls, one role, simple "
                    "farming rules and lane discipline so your first ranked games are not chaos."
                ),
                "content": (
                    "<p>Mobile Legends forgives a lot, but the first weeks are better spent on "
                    "fundamentals than on chasing a rank. These basics speed up progress more "
                    "than any hero-specific guide.</p>"
                    "<h2>1. Set up your controls</h2>"
                    "<p>Check button layout and aiming modes. Turn on hero health bars and pick "
                    "a minimap size you can read comfortably — information on screen matters "
                    "more than a pretty picture.</p>"
                    "<h2>2. Pick one role and one hero</h2>"
                    "<p>The gold lane or mid is a great start: farming and trading are easier "
                    "to understand there. Take one simple hero and play ten matches on it before "
                    "trying others.</p>"
                    "<h2>3. Learn to farm</h2>"
                    "<p>Kills feel good, but waves and camps provide the resources. Avoid "
                    "missing waves for no reason: every skipped lane is a experience and gold "
                    "deficit that is hard to recover later.</p>"
                    "<h2>4. Watch the minimap</h2>"
                    "<p>Train yourself to glance at the map every few seconds and after every "
                    "kill. If an enemy hero disappears from view, step closer to your tower "
                    "until they show again.</p>"
                    "<h2>5. Do not play hero alone</h2>"
                    "<p>Early on, stay near your team and do not walk deep into the enemy side "
                    "without vision. Wins come not from taking the most risks, but from giving "
                    "away the fewest free points.</p>"
                    "[[img src=/images/article-9.png w=1280 h=720 alt=First steps in Mobile Legends]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> for the first three minutes a beginner does "
                    "not chase kills, calmly catches waves near their tower, places vision in "
                    "the river bushes and steps back when the enemy jungler disappears from the "
                    "map. These habits alone are enough to stay even in resources.</p>"
                ),
            },
        },
    },
    {
        "slug": "mlbb-patch-adaptation",
        "category": "mlbb",
        "cover_image": "/images/article-10.png",
        "translations": {
            "ru": {
                "title": "Патчи MLBB: что меняется и как быстро адаптироваться",
                "excerpt": (
                    "Как читать патчноуты Mobile Legends без паники: какие изменения "
                    "действительно важны, как проверить их в игре и когда менять свой пул "
                    "героев и сборки."
                ),
                "content": (
                    "<p>Каждый патч приносит десятки изменений, но на ваш результат влияет "
                    "лишь небольшая их часть. Задача не в том, чтобы запомнить все цифры, а "
                    "в том, чтобы быстро понять, что меняется в вашей игре.</p>"
                    "<h2>Смотрите на изменения своей роли</h2>"
                    "<p>Начните с героев и предметов, которыми вы пользуетесь. Если патч "
                    "затронул вашего основного героя, проверьте, изменились ли его сильные "
                    "стороны: урон, дальность, перезарядка или время контроля.</p>"
                    "<h2>Читайте не только цифры, но и контекст</h2>"
                    "<p>Снижение урона на 5% может быть почти незаметным, а изменение "
                    "перезарядки ульты на одну секунду — сильно поменять тайминги. Важно "
                    "понимать, насколько часто вы используете изменённый параметр.</p>"
                    "<h2>Проверяйте в тренировке и обычных матчах</h2>"
                    "<p>Не делайте выводы по одному матчу. Дайте герою или сборке несколько "
                    "игр: в тренировочном режиме проверьте урон по манекену, а в обычных "
                    "матчах — насколько комфортно играется на линии.</p>"
                    "<h2>Не меняйте всё сразу</h2>"
                    "<p>Если патч не сломал вашего героя, не спешите переучиваться. "
                    "Стабильность пула и привычек часто даёт больше, чем погоня за каждым "
                    "изменением баланса.</p>"
                    "[[img src=/images/article-10.png w=1280 h=720 alt=Патчи и обновления Mobile Legends]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> патч усилил предмет, который снижает "
                    "перезарядку. Вы проверяете, сколько раз за матч ваш герой использует "
                    "скиллы, и тестируете сборку в тренировке. Если урон и выживаемость не "
                    "просели — оставляете новую сборку как основную.</p>"
                ),
            },
            "en": {
                "title": "MLBB Patches: What Changes and How to Adapt Quickly",
                "excerpt": (
                    "How to read Mobile Legends patch notes without panic: which changes really "
                    "matter, how to test them and when to change your hero pool and builds."
                ),
                "content": (
                    "<p>Every patch brings dozens of changes, but only a few affect your "
                    "results. The goal is not to memorise every number but to quickly understand "
                    "what changes in your own game.</p>"
                    "<h2>Look at changes for your role</h2>"
                    "<p>Start with the heroes and items you actually use. If the patch touched "
                    "your main hero, check whether their strengths changed: damage, range, "
                    "cooldowns or crowd-control duration.</p>"
                    "<h2>Read context, not just numbers</h2>"
                    "<p>A 5% damage reduction may be barely noticeable, while one second off an "
                    "ultimate cooldown can change timings a lot. What matters is how often you "
                    "use the changed value in real games.</p>"
                    "<h2>Test in practice and normal games</h2>"
                    "<p>Do not judge from a single match. Give a hero or build several games: "
                    "check damage on a target dummy in practice mode, then see how comfortable "
                    "the lane feels in normal matches.</p>"
                    "<h2>Do not change everything at once</h2>"
                    "<p>If the patch did not break your hero, do not rush to relearn. A stable "
                    "pool and stable habits often bring more than chasing every balance tweak.</p>"
                    "[[img src=/images/article-10.png w=1280 h=720 alt=Mobile Legends patches and updates]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> a patch buffs an item that reduces cooldowns. "
                    "You check how many times your hero casts skills per match and test the "
                    "build in practice. If damage and survivability do not drop, the new build "
                    "stays as your default.</p>"
                ),
            },
        },
    },
    {
        "slug": "item-builds-guide",
        "category": "items",
        "cover_image": "/images/gold-items.jpg",
        "translations": {
            "ru": {
                "title": "Предметы и сборки: как собирать героя под матч",
                "excerpt": (
                    "Основы сборок в MOBA: зачем нужны разные предметы, как читать состав "
                    "врага и почему одну и ту же сборку нельзя брать в каждом матче."
                ),
                "content": (
                    "<p>Сборка — это не список предметов из гайда, а ответ на вопрос: что "
                    "нужно вашей команде в этом конкретном матче. Один и тот же герой может "
                    "играть через урон, выживаемость или контроль — всё зависит от врага и "
                    "течения игры.</p>"
                    "<h2>Смотрите на состав врага</h2>"
                    "<p>Перед покупкой предметов оцените, из чего состоит команда "
                    "соперника: сколько физического и магического урона, есть ли тяжёлые "
                    "танки, сколько героев с сильным лечением и щитами.</p>"
                    "<h2>Базовые категории предметов</h2>"
                    "<ul><li>предметы на урон — ускоряют фарм и позволяют забирать цели;</li>"
                    "<li>предметы на выживаемость — дают здоровье, броню или магическую защиту;</li>"
                    "<li>предметы поддержки и контроля — усиливают команду и мешают врагу играть.</li></ul>"
                    "<h2>Порядок покупки важнее списка</h2>"
                    "<p>Даже правильный набор предметов можно собрать не вовремя. Если враг "
                    "давит на вашу линию физическим уроном, предмет на броню нужен раньше, "
                    "чем дорогой предмет на урон. Смотрите, что происходит в игре здесь и "
                    "сейчас.</p>"
                    "<h2>Не копируйте сборки слепо</h2>"
                    "<p>Сборка из топ-игры может не работать в вашем матче из-за другого "
                    "драфта и темпа. Используйте её как ориентир, но оставляйте место для "
                    "одного-двух ситуативных предметов.</p>"
                    "[[img src=/images/gold-items.jpg w=1280 h=720 alt=Предметы и сборки в MOBA]]"
                ),
                "mlbb_example": (
                    "<p><strong>Пример:</strong> вражеская команда собрала двух лечащих "
                    "героев. Вы не покупаете третий предмет на чистый урон, а берёте предмет "
                    "с антилечением — и ваши драки перестают затягиваться в пользу "
                    "соперника.</p>"
                ),
            },
            "en": {
                "title": "Items and Builds: How to Itemize for Every Match",
                "excerpt": (
                    "MOBA build basics: what different items are for, how to read the enemy "
                    "lineup and why the same build cannot be used in every match."
                ),
                "content": (
                    "<p>A build is not a shopping list from a guide — it is the answer to what "
                    "your team needs in this specific match. The same hero can play for damage, "
                    "survivability or control depending on the enemy and the flow of the game.</p>"
                    "<h2>Read the enemy lineup</h2>"
                    "<p>Before buying items, assess what the enemy team is made of: how much "
                    "physical and magic damage they have, whether they have heavy tanks and how "
                    "many heroes rely on healing and shields.</p>"
                    "<h2>Basic item categories</h2>"
                    "<ul><li>damage items — speed up farming and help take objectives;</li>"
                    "<li>survivability items — grant health, armour or magic defence;</li>"
                    "<li>support and control items — strengthen the team and disrupt the enemy.</li></ul>"
                    "<h2>Purchase order matters more than the list</h2>"
                    "<p>Even a correct item set can be built at the wrong time. If the enemy "
                    "pressures your lane with physical damage, an armour item is needed before "
                    "an expensive damage item. Look at what is happening right now.</p>"
                    "<h2>Do not copy builds blindly</h2>"
                    "<p>A build from a top game may fail in yours because of a different draft "
                    "and tempo. Treat it as a guideline and leave room for one or two "
                    "situational items.</p>"
                    "[[img src=/images/gold-items.jpg w=1280 h=720 alt=Items and builds in a MOBA]]"
                ),
                "mlbb_example": (
                    "<p><strong>Example:</strong> the enemy team has two healers. You skip a "
                    "third pure-damage item and buy an anti-heal item instead — and fights stop "
                    "dragging on in the enemy's favour.</p>"
                ),
            },
        },
    },
]
