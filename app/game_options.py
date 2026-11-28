"""Selectable MOBA games and ranks for profile cabinet."""

GAMES: list[dict[str, str]] = [
    {"slug": "mlbb", "name_ru": "Mobile Legends", "name_en": "Mobile Legends"},
    {"slug": "lol", "name_ru": "League of Legends", "name_en": "League of Legends"},
    {"slug": "wildrift", "name_ru": "Wild Rift", "name_en": "Wild Rift"},
    {"slug": "dota2", "name_ru": "Dota 2", "name_en": "Dota 2"},
    {"slug": "aov", "name_ru": "Arena of Valor", "name_en": "Arena of Valor"},
    {"slug": "hok", "name_ru": "Honor of Kings", "name_en": "Honor of Kings"},
    {"slug": "smite", "name_ru": "Smite", "name_en": "Smite"},
]

GAME_SLUGS: frozenset[str] = frozenset(g["slug"] for g in GAMES)

# Five lanes/roles per game, numbered 1–5 with logical labels.
ROLES: dict[str, list[dict[str, str | int]]] = {
    "mlbb": [
        {"slug": "1", "number": 1, "name_ru": "Эксп", "name_en": "Exp"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "Золото", "name_en": "Gold"},
        {"slug": "5", "number": 5, "name_ru": "Роум", "name_en": "Roam"},
    ],
    "lol": [
        {"slug": "1", "number": 1, "name_ru": "Топ", "name_en": "Top"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "АДК", "name_en": "ADC"},
        {"slug": "5", "number": 5, "name_ru": "Поддержка", "name_en": "Support"},
    ],
    "wildrift": [
        {"slug": "1", "number": 1, "name_ru": "Топ", "name_en": "Top"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "АДК", "name_en": "ADC"},
        {"slug": "5", "number": 5, "name_ru": "Поддержка", "name_en": "Support"},
    ],
    "dota2": [
        {"slug": "1", "number": 1, "name_ru": "Керри", "name_en": "Carry"},
        {"slug": "2", "number": 2, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "3", "number": 3, "name_ru": "Сложная", "name_en": "Offlane"},
        {"slug": "4", "number": 4, "name_ru": "Частичная поддержка", "name_en": "Soft support"},
        {"slug": "5", "number": 5, "name_ru": "Полная поддержка", "name_en": "Hard support"},
    ],
    "aov": [
        {"slug": "1", "number": 1, "name_ru": "Дарк Слейер", "name_en": "Dark Slayer"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "Эбиссл", "name_en": "Abyssal"},
        {"slug": "5", "number": 5, "name_ru": "Роум", "name_en": "Roam"},
    ],
    "hok": [
        {"slug": "1", "number": 1, "name_ru": "Клэш", "name_en": "Clash"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "Фарм", "name_en": "Farm"},
        {"slug": "5", "number": 5, "name_ru": "Роум", "name_en": "Roam"},
    ],
    "smite": [
        {"slug": "1", "number": 1, "name_ru": "Соло", "name_en": "Solo"},
        {"slug": "2", "number": 2, "name_ru": "Лес", "name_en": "Jungle"},
        {"slug": "3", "number": 3, "name_ru": "Мид", "name_en": "Mid"},
        {"slug": "4", "number": 4, "name_ru": "Керри", "name_en": "Carry"},
        {"slug": "5", "number": 5, "name_ru": "Поддержка", "name_en": "Support"},
    ],
}

ROLE_SLUGS: dict[str, frozenset[str]] = {
    game: frozenset(str(r["slug"]) for r in items) for game, items in ROLES.items()
}

RANKS: dict[str, list[str]] = {
    "mlbb": [
        "Warrior",
        "Elite",
        "Master",
        "Grandmaster",
        "Epic",
        "Legend",
        "Mythic",
        "Mythic 1-24 stars",
        "Mythical Honor",
        "Mythical Glory",
        "Mythical Immortal",
    ],
    "lol": [
        "Iron",
        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Emerald",
        "Diamond",
        "Master",
        "Grandmaster",
        "Challenger",
    ],
    "wildrift": [
        "Iron",
        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Emerald",
        "Diamond",
        "Master",
        "Grandmaster",
        "Challenger",
        "Sovereign",
    ],
    "dota2": [
        "Herald",
        "Guardian",
        "Crusader",
        "Archon",
        "Legend",
        "Ancient",
        "Divine",
        "Immortal",
        "Immortal Top 1000",
        "Immortal Top 100",
    ],
    "aov": [
        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Diamond",
        "Master",
        "Conqueror",
        "Grand Conqueror",
        "Legendary Conqueror",
        "Glorious Conqueror",
    ],
    "hok": [
        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Diamond",
        "Starlight",
        "King",
        "High King",
        "Glory",
        "Mythic",
    ],
    "smite": [
        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Diamond",
        "Masters",
        "Grandmaster",
    ],
}
