"""Build unique start-page copy for every MLBB quiz."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data" / "mlbb_quizzes.json"
OUT = ROOT / "app" / "data" / "mlbb_quiz_seo.json"

ROLE_RU = {
    "roam": "роума",
    "mid": "мидера",
    "jungle": "лесника",
    "exp": "бойца на линии опыта",
    "gold": "стрелка",
}
ROLE_EN = {
    "roam": "a roamer",
    "mid": "a mid laner",
    "jungle": "a jungler",
    "exp": "an exp laner",
    "gold": "a marksman",
}


def _sentence(text: str) -> str:
    clean = " ".join(text.split()).strip()
    if not clean:
        return ""
    return clean if clean[-1] in ".!?" else clean + "."


def build(quiz: dict) -> dict:
    role = quiz["role"]
    slug = quiz["slug"]
    ru = quiz["translations"]["ru"]
    en = quiz["translations"]["en"]
    prompts_ru = [q["translations"]["ru"]["prompt"] for q in quiz["questions"]]
    prompts_en = [q["translations"]["en"]["prompt"] for q in quiz["questions"]]
    explain_ru = quiz["questions"][0]["translations"]["ru"]["explanation"]
    explain_en = quiz["questions"][0]["translations"]["en"]["explanation"]
    low_ru = quiz["results"][0]["translations"]["ru"]["title"]
    low_en = quiz["results"][0]["translations"]["en"]["title"]
    high_ru = quiz["results"][-1]["translations"]["ru"]["title"]
    high_en = quiz["results"][-1]["translations"]["en"]["title"]
    q1, q2, q3 = prompts_ru[0], prompts_ru[min(2, len(prompts_ru) - 1)], prompts_ru[-1]
    e1, e2, e3 = prompts_en[0], prompts_en[min(2, len(prompts_en) - 1)], prompts_en[-1]
    count = len(quiz["questions"])
    # Five openings so neighboring tests do not share one skeleton.
    kind = sum(ord(ch) for ch in slug) % 5
    ru_open = [
        f"«{ru['title']}» — отдельная проверка для {ROLE_RU[role]}",
        f"Этот старт про {ROLE_RU[role]}: «{ru['title']}»",
        f"Если вы играете {ROLE_RU[role]}, «{ru['title']}» разбирает именно вашу работу",
        f"«{ru['title']}» не мешает в одну кучу все роли: речь про {ROLE_RU[role]}",
        f"Перед кнопкой старта у «{ru['title']}» одна тема — решения {ROLE_RU[role]}",
    ][kind]
    en_open = [
        f"“{en['title']}” is a separate check for {ROLE_EN[role]}",
        f"This start page is about {ROLE_EN[role]}: “{en['title']}”",
        f"If you play {ROLE_EN[role]}, “{en['title']}” stays on that job",
        f"“{en['title']}” does not mix every role together. It is about {ROLE_EN[role]}",
        f"Before you start “{en['title']}”, the subject is the decisions of {ROLE_EN[role]}",
    ][kind]
    ru_close = [
        "Вход не нужен. Ответы на сервере не остаются, и тот же тест можно пройти ещё раз",
        "Аккаунт для этой страницы не требуется. Сервер не пишет ответы, повтор открыт сразу",
        "Гость проходит тест так же, как вошедший игрок. Ответы не хранятся",
        "После результата можно начать заново. Учётная запись и сохранение ответов тут не нужны",
        "Письмо и регистрация для старта не нужны. Выбранные варианты на сервер не уходят",
    ][kind]
    en_close = [
        "No sign-in is required. Answers are not kept, and the same test can be taken again",
        "An account is not required for this page. The server does not store answers, and a retake is open immediately",
        "A guest takes the test the same way as a signed-in player. Answers are not stored",
        "After the result you can start again. An account and saved answers are not part of this page",
        "You do not need a letter or a registration to start. The chosen options are not sent to the server for storage",
    ][kind]
    ru_text = " ".join(
        [
            _sentence(ru_open),
            _sentence(ru["description"]),
            _sentence(f"Вопросов {count}, верный вариант в каждом один"),
            _sentence(f"Сначала встречается вопрос «{q1.rstrip('?')}?»"),
            _sentence(f"Позже ситуация другая: «{q2.rstrip('?')}?»"),
            _sentence(f"Последний вопрос такой: «{q3.rstrip('?')}?»"),
            _sentence(f"Пояснение к первому ответу говорит прямо: {explain_ru.rstrip('.')}"),
            _sentence(f"Низкий результат назван так: {low_ru.rstrip('.')}"),
            _sentence(f"Высокий результат называется иначе: {high_ru.rstrip('.')}"),
            _sentence(ru_close),
        ]
    )
    en_text = " ".join(
        [
            _sentence(en_open),
            _sentence(en["description"]),
            _sentence(f"There are {count} questions, with one correct option each"),
            _sentence(f"The first question you meet is “{e1.rstrip('?')}?”"),
            _sentence(f"A later situation is different: “{e2.rstrip('?')}?”"),
            _sentence(f"The last question is “{e3.rstrip('?')}?”"),
            _sentence(f"The note on the first answer says it plainly: {explain_en.rstrip('.')}"),
            _sentence(f"The low result is named: {low_en.rstrip('.')}"),
            _sentence(f"The high result has another name: {high_en.rstrip('.')}"),
            _sentence(en_close),
        ]
    )
    return {"slug": slug, "ru": ru_text, "en": en_text}


def main() -> None:
    quizzes = json.loads(DATA.read_text(encoding="utf-8"))
    rows = [build(quiz) for quiz in quizzes]
    OUT.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(rows), min(len(row["ru"]) for row in rows), min(len(row["en"]) for row in rows))


if __name__ == "__main__":
    main()
