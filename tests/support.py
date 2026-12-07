"""Helpers shared by the API tests. Fixtures stay in conftest.py."""

from app.mailer import outbox
from app.models import ModerationStatus, UserGameRank, UserProfile


def capture_mail(monkeypatch):
    """Keep outgoing mail in memory. The test does not open SMTP."""

    def fake_send(to: str, subject: str, text: str) -> None:
        outbox.append({"to": to, "subject": subject, "text": text})

    monkeypatch.setattr("app.routers.auth.send_email", fake_send)
    outbox.clear()
    return outbox


def mail_token(message: dict[str, str]) -> str:
    return message["text"].split("token=", 1)[1].split()[0]


def register(client, **overrides):
    body = {
        "email": "edge@example.com",
        "username": "EdgeUser",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    body.update(overrides)
    return client.post("/api/auth/register", json=body)


def publish_profile(db_session, user, nickname, games=None, contacts=None):
    profile = UserProfile(
        user_id=user.id,
        nickname=nickname,
        bio="bio",
        moderation_status=ModerationStatus.approved.value,
        is_public=True,
        social_links=contacts or [],
    )
    db_session.add(profile)
    db_session.flush()
    for index, game in enumerate(games or []):
        db_session.add(
            UserGameRank(
                profile_id=profile.id,
                game=game["game"],
                rank=game["rank"],
                roles=game.get("roles") or [],
                sort_order=index,
            )
        )
    db_session.commit()
    db_session.refresh(profile)
    return profile


def quiz_body(**overrides):
    body = {
        "slug": "roam-basics",
        "status": "published",
        "translations": {
            "ru": {"title": "Основы роума", "description": "Короткий тест по роуму"},
            "en": {"title": "Roam basics", "description": "A short roam quiz"},
        },
        "questions": [
            {
                "image": None,
                "translations": {
                    "ru": {"prompt": "Куда идти после лининга?", "explanation": "Роум помогает линии, которой тяжело."},
                    "en": {"prompt": "Where do you rotate after laning?", "explanation": "The roamer helps the lane that is losing."},
                },
                "options": [
                    {
                        "is_correct": False,
                        "translations": {"ru": {"text": "В фонтан"}, "en": {"text": "To the fountain"}},
                    },
                    {
                        "is_correct": True,
                        "translations": {"ru": {"text": "На слабую линию"}, "en": {"text": "To the losing lane"}},
                    },
                ],
            }
        ],
        "results": [
            {
                "min_correct": 1,
                "max_correct": 1,
                "translations": {
                    "ru": {"title": "Готово", "body": "База роума на месте."},
                    "en": {"title": "Ready", "body": "The roam basics are in place."},
                },
            }
        ],
    }
    body.update(overrides)
    return body
