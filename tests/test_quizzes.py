"""Public quizzes, the editor limits, and the MLBB catalog."""

from sqlalchemy import func, select

from app.models import Quiz, QuizQuestion
from app.quiz_seed import seed_mlbb_quizzes
from tests.conftest import auth_header, error_text
from tests.support import quiz_body

def test_public_quiz_hides_answers_until_submit(client, admin_user):
    headers = auth_header(client, "admin@mobauniverse.com", "adminpass")
    created = client.post("/api/admin/quizzes", json=quiz_body(), headers=headers)
    assert created.status_code == 201, created.text

    listing = client.get("/api/quizzes?lang=ru")
    assert listing.status_code == 200
    assert listing.json()[0]["title"] == "Основы роума"
    assert listing.json()[0]["question_count"] == 1

    preview = client.get("/api/quizzes/roam-basics/preview?lang=en")
    assert preview.status_code == 200
    assert preview.json()["title"] == "Roam basics"
    assert "questions" not in preview.json()

    public = client.get("/api/quizzes/roam-basics?lang=en")
    assert public.status_code == 200
    payload = public.json()
    assert payload["title"] == "Roam basics"
    # The flag can hide inside an option. The whole body has to be clean.
    assert '"is_correct"' not in public.text
    assert '"explanation"' not in public.text
    question_id = payload["questions"][0]["id"]
    wrong_id = payload["questions"][0]["options"][0]["id"]
    right_id = payload["questions"][0]["options"][1]["id"]

    missed = client.post(
        "/api/quizzes/roam-basics/submit",
        json={"lang": "ru", "answers": [{"question_id": question_id, "option_ids": [wrong_id]}]},
    )
    assert missed.status_code == 200, missed.text
    assert missed.json()["score"] == 0
    assert missed.json()["questions"][0]["correct"] is False
    assert '"is_correct"' in missed.text

    submitted = client.post(
        "/api/quizzes/roam-basics/submit",
        json={"lang": "ru", "answers": [{"question_id": question_id, "option_ids": [right_id]}]},
    )
    assert submitted.status_code == 200, submitted.text
    review = submitted.json()
    assert review["score"] == 1
    assert review["result"]["title"] == "Готово"
    assert review["questions"][0]["correct"] is True
    assert review["questions"][0]["explanation"] == "Роум помогает линии, которой тяжело."

def test_draft_is_hidden_and_twenty_one_questions_are_rejected(client, admin_user):
    headers = auth_header(client, "admin@mobauniverse.com", "adminpass")
    draft = client.post("/api/admin/quizzes", json=quiz_body(status="draft", slug="draft-roam"), headers=headers)
    assert draft.status_code == 201, draft.text
    assert client.get("/api/quizzes/draft-roam").status_code == 404

    questions = []
    for index in range(21):
        questions.append(
            {
                "image": None,
                "translations": {
                    "ru": {"prompt": f"Вопрос {index}", "explanation": "Пояснение"},
                    "en": {"prompt": f"Question {index}", "explanation": "Explanation"},
                },
                "options": [
                    {"is_correct": True, "translations": {"ru": {"text": "Да"}, "en": {"text": "Yes"}}},
                    {"is_correct": False, "translations": {"ru": {"text": "Нет"}, "en": {"text": "No"}}},
                ],
            }
        )
    rejected = client.post(
        "/api/admin/quizzes",
        json=quiz_body(slug="too-long", questions=questions, results=[]),
        headers=headers,
    )
    assert rejected.status_code == 422
    assert error_text(rejected) == "List should have at most 20 items after validation, not 21"

def test_quiz_duplicate_slug_and_delete(client, admin_user, regular_user):
    admin = auth_header(client, admin_user.email, "adminpass")
    player = auth_header(client, regular_user.email, "player1")
    forbidden = client.post("/api/admin/quizzes", json=quiz_body(), headers=player)
    assert forbidden.status_code == 403

    created = client.post("/api/admin/quizzes", json=quiz_body(), headers=admin)
    assert created.status_code == 201, created.text
    quiz_id = created.json()["id"]
    again = client.post("/api/admin/quizzes", json=quiz_body(), headers=admin)
    assert again.status_code == 409

    deleted = client.delete(f"/api/admin/quizzes/{quiz_id}", headers=admin)
    assert deleted.status_code == 204
    assert client.get("/api/quizzes/roam-basics").status_code == 404
    assert client.delete(f"/api/admin/quizzes/{quiz_id}", headers=admin).status_code == 404

def test_quiz_submit_rejects_bad_answers_and_counts_a_skip(client, admin_user):
    headers = auth_header(client, admin_user.email, "adminpass")
    assert client.post("/api/admin/quizzes", json=quiz_body(), headers=headers).status_code == 201
    public = client.get("/api/quizzes/roam-basics").json()
    question_id = public["questions"][0]["id"]
    option_id = public["questions"][0]["options"][0]["id"]

    unknown = client.post(
        "/api/quizzes/roam-basics/submit",
        json={"lang": "ru", "answers": [{"question_id": 999999, "option_ids": [option_id]}]},
    )
    assert unknown.status_code == 400

    twice = client.post(
        "/api/quizzes/roam-basics/submit",
        json={
            "lang": "ru",
            "answers": [
                {"question_id": question_id, "option_ids": [option_id]},
                {"question_id": question_id, "option_ids": [option_id]},
            ],
        },
    )
    assert twice.status_code == 400

    foreign = client.post(
        "/api/quizzes/roam-basics/submit",
        json={"lang": "ru", "answers": [{"question_id": question_id, "option_ids": [999999]}]},
    )
    assert foreign.status_code == 400

    skipped = client.post("/api/quizzes/roam-basics/submit", json={"lang": "en", "answers": []})
    assert skipped.status_code == 200, skipped.text
    assert skipped.json()["score"] == 0
    assert skipped.json()["total"] == 1
    assert skipped.json()["questions"][0]["correct"] is False

def test_mlbb_catalog_loads_and_plays(client, db_session, admin_user):
    seed_mlbb_quizzes(db_session.connection())
    db_session.commit()

    total = db_session.scalar(select(func.count()).select_from(Quiz).where(Quiz.game == "mlbb"))
    questions = db_session.scalar(
        select(func.count())
        .select_from(QuizQuestion)
        .join(Quiz, Quiz.id == QuizQuestion.quiz_id)
        .where(Quiz.game == "mlbb")
    )
    assert total == 100
    assert questions == 802

    roam = client.get("/api/quizzes?game=mlbb&role=roam&lang=ru")
    assert roam.status_code == 200
    roam_rows = roam.json()
    assert len(roam_rows) == 20
    assert roam_rows[0]["slug"] == "roam-basics"
    assert roam_rows[0]["question_count"] == 10
    assert roam_rows[0]["cover_image"] == "/images/roam-basics.jpg"

    for role, count in (("mid", 20), ("jungle", 20), ("exp", 20), ("gold", 20)):
        body = client.get(f"/api/quizzes?game=mlbb&role={role}&lang=en").json()
        assert len(body) == count
        assert {row["role"] for row in body} == {role}

    preview = client.get("/api/quizzes/roam-basics/preview?lang=ru")
    assert preview.status_code == 200
    assert preview.json()["question_count"] == 10
    assert "questions" not in preview.json()

    played = client.get("/api/quizzes/mid-basics?lang=en")
    quiz = played.json()
    assert quiz["game"] == "mlbb"
    assert len(quiz["questions"]) == 8
    assert '"is_correct"' not in played.text
    assert '"explanation"' not in played.text

    answers = []
    stored = db_session.scalar(select(Quiz).where(Quiz.slug == "mid-basics"))
    for question in stored.questions:
        correct = [option.id for option in question.options if option.is_correct]
        answers.append({"question_id": question.id, "option_ids": correct})
    submitted = client.post("/api/quizzes/mid-basics/submit", json={"lang": "ru", "answers": answers})
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["score"] == result["total"] == 8
    assert result["result"]["title"]

    headers = auth_header(client, admin_user.email, "adminpass")
    page = client.get("/api/admin/quizzes?page=1&page_size=20", headers=headers)
    assert page.status_code == 200
    payload = page.json()
    assert payload["total"] == 100
    assert len(payload["items"]) == 20
    assert payload["page"] == 1

    again = seed_mlbb_quizzes(db_session.connection())
    db_session.commit()
    assert again == 0
