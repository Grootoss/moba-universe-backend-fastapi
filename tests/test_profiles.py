"""Cabinet, catalog, contacts, and saved quiz scores."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.config import Settings
from app.models import ContactRequest, User, UserGameRank, UserProfile, UserQuizResult, UserRole
from app.security import verify_password
from scripts.seed import FIRST, _upsert_profile
from tests.conftest import auth_header, make_user
from tests.support import publish_profile, quiz_body

def test_first_password_is_loaded_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("FIRST_PASSWORD", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("FIRST_PASSWORD=file-secret12\n", encoding="utf-8")
    settings = Settings(_env_file=env_file, JWT_SECRET="test-secret")
    assert settings.first_password == "file-secret12"

    monkeypatch.setenv("FIRST_PASSWORD", "override-secret12")
    assert Settings(_env_file=env_file, JWT_SECRET="test-secret").first_password == "override-secret12"


def test_first_seed_creates_a_public_profile(client, db_session):
    user = _upsert_profile(db_session, {**FIRST, "password": "first-secret12"})
    db_session.commit()
    assert user.id == 1
    assert user.email == "first@mobauniverse.com"
    assert user.username == "first"
    assert user.email_verified is True
    assert verify_password("first-secret12", user.password_hash)
    public = client.get(f"/api/users/{user.id}")
    assert public.status_code == 200
    assert public.json()["nickname"] == "First"
    assert public.json()["games"][0]["rank"] == "Mythic 18 stars"
    assert auth_header(client, user.email, "first-secret12")["Authorization"].startswith("Bearer ")


def test_first_seed_skips_creation_without_a_password(db_session, capsys):
    assert _upsert_profile(db_session, {**FIRST, "password": " "}) is None
    assert db_session.scalar(select(func.count()).select_from(User)) == 0
    assert "FIRST_PASSWORD" in capsys.readouterr().out


def test_first_seed_updates_existing_profile_without_duplicates(db_session):
    user = _upsert_profile(db_session, {**FIRST, "password": "first-secret12"})
    db_session.commit()
    user_id = user.id
    password_hash = user.password_hash
    user.profile.nickname = "PreviousNick"
    db_session.commit()
    updated = _upsert_profile(db_session, FIRST)
    db_session.commit()
    assert updated.id == user_id
    assert updated.password_hash == password_hash
    assert updated.profile.nickname == "First"
    assert db_session.scalar(select(func.count()).select_from(User)) == 1
    assert db_session.scalar(select(func.count()).select_from(UserProfile)) == 1
    assert db_session.scalar(select(func.count()).select_from(UserGameRank)) == 1


def test_first_seed_renames_legacy_player_without_changing_id(db_session):
    legacy = make_user(db_session, email="player1@mobauniverse.com", username="player1")
    publish_profile(db_session, legacy, "PreviousNick")
    user_id = legacy.id
    password_hash = legacy.password_hash
    updated = _upsert_profile(db_session, FIRST)
    db_session.commit()
    assert updated.id == user_id
    assert updated.email == "first@mobauniverse.com"
    assert updated.username == "first"
    assert updated.password_hash == password_hash
    assert updated.profile.nickname == "First"
    assert db_session.scalar(select(func.count()).select_from(User)) == 1


def test_first_seed_preserves_legacy_player_when_first_exists(db_session):
    legacy = make_user(db_session, email="player1@mobauniverse.com", username="player1")
    first = make_user(db_session, email="first@mobauniverse.com", username="first")
    updated = _upsert_profile(db_session, FIRST)
    db_session.commit()
    assert updated.id == first.id
    assert legacy.email == "player1@mobauniverse.com"
    assert legacy.username == "player1"
    assert db_session.scalar(select(func.count()).select_from(User)) == 2


def test_profile_options_include_roles(client):
    res = client.get("/api/profile/options")
    assert res.status_code == 200
    data = res.json()
    assert [role["slug"] for role in data["roles"]["mlbb"]] == ["1", "2", "3", "4", "5"]
    assert [role["name_ru"] for role in data["roles"]["mlbb"]] == ["Эксп", "Лес", "Мид", "Золото", "Роум"]

def test_role_names_hide_the_stored_number(client):
    options = client.get("/api/profile/options")
    assert options.status_code == 200
    roam = options.json()["roles"]["mlbb"][4]
    assert roam["slug"] == "5"
    assert roam["number"] == 5
    assert roam["name_en"] == "Roam"
    assert roam["name_ru"] == "Роум"

def test_list_public_users(client, db_session, regular_user):
    from tests.conftest import make_user

    other = make_user(db_session, email="midlaner@example.com", username="midlaner")

    publish_profile(
        db_session,
        regular_user,
        "GoldCarry",
        games=[{"game": "mlbb", "rank": "Mythic", "roles": []}],
    )
    publish_profile(
        db_session,
        other,
        "MidOnly",
        games=[{"game": "lol", "rank": "Gold", "roles": []}],
    )

    res = client.get("/api/users")
    assert res.status_code == 200
    body = res.json()
    assert body["page"] == 1
    assert body["page_size"] == 20
    assert body["total"] == 2
    assert [user["nickname"] for user in body["items"]] == ["GoldCarry", "MidOnly"]
    gold = next(u for u in body["items"] if u["nickname"] == "GoldCarry")
    assert gold["games"][0]["rank"] == "Mythic"

    second = client.get("/api/users?page=2")
    assert second.status_code == 200
    assert second.json()["items"] == []
    assert second.json()["total"] == 2

    found = client.get("/api/users?q=gold")
    assert found.status_code == 200
    assert [u["nickname"] for u in found.json()["items"]] == ["GoldCarry"]

def test_nickname_search_escapes_underscore(client, db_session, regular_user):
    from tests.conftest import make_user

    other = make_user(db_session, email="plain@example.com", username="plainuser")
    publish_profile(db_session, regular_user, "A_B")
    publish_profile(db_session, other, "Solo")

    found = client.get("/api/users?q=_")
    assert found.status_code == 200
    assert [row["nickname"] for row in found.json()["items"]] == ["A_B"]

def test_staff_is_absent_from_the_player_catalog(client, db_session, regular_user, admin_user):
    publish_profile(db_session, regular_user, "Listed")
    publish_profile(db_session, admin_user, "HiddenStaff")
    res = client.get("/api/users")
    assert res.status_code == 200
    nicks = {row["nickname"] for row in res.json()["items"]}
    assert nicks == {"Listed"}

def test_guest_cannot_open_a_draft_profile(client, regular_user):
    headers = auth_header(client, regular_user.email, "player1")
    saved = client.put(
        "/api/me/profile",
        headers=headers,
        json={"nickname": "DraftNick", "bio": "not public yet"},
    )
    assert saved.status_code == 200, saved.text
    assert client.get(f"/api/users/{regular_user.id}").status_code == 404
    owner = client.get(f"/api/users/{regular_user.id}", headers=headers)
    assert owner.status_code == 200
    assert owner.json()["nickname"] == "DraftNick"

def test_games_and_party_filter_the_catalog_without_remoderation(client, db_session, regular_user):
    other = make_user(db_session, email="duo@example.com", username="duolaner")
    publish_profile(db_session, regular_user, "GoldCarry")
    publish_profile(db_session, other, "DuoNick")

    gold = auth_header(client, regular_user.email, "player1")
    saved_games = client.put(
        "/api/me/profile/games",
        headers=gold,
        json={"games": [{"game": "mlbb", "rank": "Mythic", "roles": ["5", "5"]}]},
    )
    assert saved_games.status_code == 200, saved_games.text
    assert saved_games.json()["moderation_status"] == "approved"
    assert saved_games.json()["games"][0]["roles"] == ["5"]

    party = client.put(
        "/api/me/profile/party",
        headers=gold,
        json={"party_status": "duo", "server_region": "SEA", "voice_chat": "with"},
    )
    assert party.status_code == 200, party.text
    assert party.json()["party_status"] == "duo"
    assert party.json()["server_region"] == "sea"
    assert party.json()["voice_chat"] == "with"
    assert party.json()["moderation_status"] == "approved"

    duo = auth_header(client, other.email, "secret12")
    other_party = client.put(
        "/api/me/profile/party",
        headers=duo,
        json={"party_status": "full", "server_region": "europe", "voice_chat": "without"},
    )
    assert other_party.status_code == 200, other_party.text
    other_games = client.put(
        "/api/me/profile/games",
        headers=duo,
        json={"games": [{"game": "lol", "rank": "Gold", "roles": ["3"]}]},
    )
    assert other_games.status_code == 200, other_games.text

    by_game = client.get("/api/users?game=mlbb")
    assert [row["nickname"] for row in by_game.json()["items"]] == ["GoldCarry"]
    by_region = client.get("/api/users?region=sea&party=duo&voice=with")
    assert [row["nickname"] for row in by_region.json()["items"]] == ["GoldCarry"]
    assert by_region.json()["items"][0]["server_region"] == "sea"

    bad_region = client.put(
        "/api/me/profile/party",
        headers=gold,
        json={"party_status": "duo", "server_region": "moon", "voice_chat": "with"},
    )
    assert bad_region.status_code == 422
    bad_rank = client.put(
        "/api/me/profile/games",
        headers=gold,
        json={"games": [{"game": "mlbb", "rank": "Challenger", "roles": ["1"]}]},
    )
    assert bad_rank.status_code == 422
    still = client.get("/api/users?game=mlbb")
    assert still.json()["items"][0]["games"][0]["rank"] == "Mythic"
    assert still.json()["items"][0]["server_region"] == "sea"

def test_pending_text_is_locked_and_moderator_cannot_edit_articles(client, db_session, regular_user, category):
    moderator = make_user(
        db_session,
        email="mod@example.com",
        username="moderator",
        password="modpass1",
        role=UserRole.moderator.value,
    )

    player = auth_header(client, regular_user.email, "player1")
    named = client.put(
        "/api/me/profile",
        headers=player,
        json={"nickname": "PendingNick", "bio": "looking for a team"},
    )
    assert named.status_code == 200, named.text
    submitted = client.post("/api/me/profile/submit", headers=player)
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["moderation_status"] == "pending"

    locked = client.put(
        "/api/me/profile",
        headers=player,
        json={"nickname": "Changed", "bio": "nope"},
    )
    assert locked.status_code == 403
    games = client.put(
        "/api/me/profile/games",
        headers=player,
        json={"games": [{"game": "mlbb", "rank": "Epic", "roles": ["2"]}]},
    )
    assert games.status_code == 200, games.text

    mod = auth_header(client, moderator.email, "modpass1")
    assert client.get("/api/admin/profiles", headers=player).status_code == 403
    listing = client.get("/api/admin/profiles", headers=mod)
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1

    rejected = client.patch(
        f"/api/admin/profiles/{regular_user.id}",
        headers=mod,
        json={"moderation_status": "rejected"},
    )
    assert rejected.status_code == 400

    approved = client.patch(
        f"/api/admin/profiles/{regular_user.id}",
        headers=mod,
        json={"moderation_status": "approved"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["is_public"] is True

    public = client.get(f"/api/users/{regular_user.id}")
    assert public.status_code == 200
    assert public.json()["nickname"] == "PendingNick"
    assert public.json()["games"][0]["rank"] == "Epic"

    article = client.post(
        "/api/admin/articles",
        headers=mod,
        json={
            "slug": "mod-article",
            "category_slug": category.slug,
            "status": "published",
            "translations": {
                "ru": {"title": "t", "excerpt": "", "content": "<p>c</p>"},
                "en": {"title": "t", "excerpt": "", "content": "<p>c</p>"},
            },
        },
    )
    assert article.status_code == 403

def test_player_can_cancel_a_pending_profile(client, regular_user):
    headers = auth_header(client, regular_user.email, "player1")
    assert client.post("/api/me/profile/submit", headers=headers).status_code == 200
    early = client.put(
        "/api/me/profile",
        headers=headers,
        json={"nickname": "Locked", "bio": "no"},
    )
    assert early.status_code == 403

    cancelled = client.post("/api/me/profile/cancel", headers=headers)
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["moderation_status"] == "draft"
    edited = client.put(
        "/api/me/profile",
        headers=headers,
        json={"nickname": "OpenAgain", "bio": "yes"},
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["nickname"] == "OpenAgain"
    assert client.post("/api/me/profile/cancel", headers=headers).status_code == 400

def test_profile_can_hide_quiz_results(client, db_session, regular_user):
    from tests.conftest import auth_header

    publish_profile(db_session, regular_user, "ScoreNick")
    headers = auth_header(client, regular_user.email, "player1")
    hidden = client.put("/api/me/profile/tests", headers=headers, json={"show_quiz_results": False})
    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["show_quiz_results"] is False

    public = client.get(f"/api/users/{regular_user.id}")
    assert public.status_code == 200
    assert public.json()["quiz_results"] == []

    owner = client.get(f"/api/users/{regular_user.id}", headers=headers)
    assert owner.status_code == 200
    assert owner.json()["quiz_results"] == []
    mine = client.get("/api/me/profile", headers=headers)
    assert mine.status_code == 200
    assert mine.json()["show_quiz_results"] is False

def _play(client, headers, question_id: int, option_id: int):
    return client.post(
        "/api/quizzes/roam-basics/submit",
        headers=headers,
        json={"lang": "ru", "answers": [{"question_id": question_id, "option_ids": [option_id]}]},
    )


def test_signed_in_score_is_saved_once_and_answers_stay_private(client, db_session, admin_user, regular_user):
    admin = auth_header(client, admin_user.email, "adminpass")
    created = client.post("/api/admin/quizzes", json=quiz_body(), headers=admin)
    assert created.status_code == 201, created.text

    public = client.get("/api/quizzes/roam-basics?lang=ru").json()
    question_id = public["questions"][0]["id"]
    wrong_id = public["questions"][0]["options"][0]["id"]
    right_id = public["questions"][0]["options"][1]["id"]

    guest = client.post(
        "/api/quizzes/roam-basics/submit",
        json={"lang": "ru", "answers": [{"question_id": question_id, "option_ids": [right_id]}]},
    )
    assert guest.status_code == 200
    assert guest.json()["score"] == 1
    db_session.expire_all()
    assert db_session.scalar(select(func.count()).select_from(UserQuizResult)) == 0

    publish_profile(db_session, regular_user, "ScoreNick")
    player = auth_header(client, regular_user.email, "player1")
    first = _play(client, player, question_id, wrong_id)
    assert first.status_code == 200, first.text
    assert first.json()["score"] == 0

    second = _play(client, player, question_id, right_id)
    assert second.status_code == 200, second.text
    assert second.json()["score"] == 1
    db_session.expire_all()
    rows = db_session.scalars(select(UserQuizResult).where(UserQuizResult.user_id == regular_user.id)).all()
    assert len(rows) == 1
    assert rows[0].score == 1
    assert rows[0].total == 1
    assert not hasattr(rows[0], "answers")

    visible = client.get(f"/api/users/{regular_user.id}?lang=ru")
    assert visible.status_code == 200
    card = visible.json()["quiz_results"][0]
    assert card == {
        "slug": "roam-basics",
        "game": "mlbb",
        "role": "roam",
        "title": "Основы роума",
        "score": 1,
        "total": 1,
    }
    assert '"is_correct"' not in visible.text
    assert '"option_ids"' not in visible.text
    assert '"selected"' not in visible.text

    hidden = client.put("/api/me/profile/tests", headers=player, json={"show_quiz_results": False})
    assert hidden.status_code == 200
    assert client.get(f"/api/users/{regular_user.id}").json()["quiz_results"] == []
    mine = client.get("/api/me/profile", headers=player)
    assert mine.status_code == 200
    assert mine.json()["quiz_results"][0]["score"] == 1
    assert mine.json()["show_quiz_results"] is False

def test_save_only_telegram_and_discord(client, regular_user):
    from tests.conftest import auth_header

    headers = auth_header(client, regular_user.email, "player1")
    saved = client.put(
        "/api/me/profile/contacts",
        headers=headers,
        json={
            "contacts": [
                {"label": "telegram", "url": "https://t.me/player", "is_public": False},
                {"label": "Discord", "url": "https://discord.gg/abc", "is_public": True},
            ]
        },
    )
    assert saved.status_code == 200, saved.text
    labels = {c["label"]: c["is_public"] for c in saved.json()["contacts"]}
    assert labels == {"Telegram": False, "Discord": True}

    rejected = client.put(
        "/api/me/profile/contacts",
        headers=headers,
        json={"contacts": [{"label": "Steam", "url": "https://steamcommunity.com/id/x", "is_public": True}]},
    )
    assert rejected.status_code == 422

def test_contact_request_flow(client, db_session, regular_user):
    from tests.conftest import auth_header, make_user

    other = make_user(db_session, email="target@example.com", username="targetu")
    publish_profile(
        db_session,
        other,
        "TargetNick",
        contacts=[
            {"label": "Telegram", "url": "https://t.me/secret", "is_public": False},
            {"label": "Discord", "url": "https://discord.gg/public", "is_public": True},
        ],
    )

    public = client.get(f"/api/users/{other.id}")
    assert public.status_code == 200
    assert [item["label"] for item in public.json()["contacts"]] == ["Discord"]

    headers = auth_header(client, regular_user.email, "player1")
    req = client.post(f"/api/users/{other.id}/contact-request", headers=headers)
    assert req.status_code == 200, req.text
    assert req.json()["status"] == "pending"
    assert req.json()["contacts"] is None

    other_headers = auth_header(client, other.email, "secret12")
    inbox = client.get("/api/me/contacts?view=unapproved", headers=other_headers)
    assert inbox.status_code == 200
    assert inbox.json()["page_size"] == 20
    assert inbox.json()["total"] == 1
    request_id = inbox.json()["items"][0]["request_id"]

    accepted = client.post(f"/api/me/contacts/{request_id}/accept", headers=other_headers)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"

    mine = client.get("/api/me/contacts?view=sent", headers=headers)
    assert mine.status_code == 200
    outgoing = mine.json()["items"]
    assert outgoing[0]["status"] == "accepted"
    assert {item["url"] for item in outgoing[0]["contacts"]} == {
        "https://t.me/secret",
        "https://discord.gg/public",
    }

    shared = client.get(f"/api/users/{other.id}", headers=headers)
    assert shared.status_code == 200
    assert shared.json()["contact_status"] == "accepted"
    assert {item["url"] for item in shared.json()["contacts"]} == {
        "https://t.me/secret",
        "https://discord.gg/public",
    }

    removed = client.delete(f"/api/me/contacts/{request_id}", headers=other_headers)
    assert removed.status_code == 200
    assert removed.json()["status"] == "deleted"
    closed = client.get(f"/api/users/{other.id}", headers=headers)
    assert [item["label"] for item in closed.json()["contacts"]] == ["Discord"]
    deleted = client.get("/api/me/contacts?view=deleted", headers=other_headers)
    assert deleted.json()["total"] == 1
    sent = client.get("/api/me/contacts?view=sent", headers=headers)
    assert sent.json()["total"] == 0

def test_cannot_request_own_contacts(client, regular_user):
    headers = auth_header(client, regular_user.email, "player1")
    res = client.post(f"/api/users/{regular_user.id}/contact-request", headers=headers)
    assert res.status_code == 400
    assert res.json()["detail"] == "Cannot request your own contacts"

def test_declined_request_can_be_sent_again(client, db_session, regular_user):
    from tests.conftest import make_user

    target = make_user(db_session, email="target2@example.com", username="targettwo")
    player = auth_header(client, regular_user.email, "player1")
    owner = auth_header(client, target.email, "secret12")
    first = client.post(f"/api/users/{target.id}/contact-request", headers=player)
    assert first.status_code == 200, first.text
    request_id = first.json()["request_id"]

    stranger = client.post(f"/api/me/contacts/{request_id}/decline", headers=player)
    assert stranger.status_code == 404

    declined = client.post(f"/api/me/contacts/{request_id}/decline", headers=owner)
    assert declined.status_code == 200
    assert declined.json()["status"] == "declined"

    again = client.post(f"/api/users/{target.id}/contact-request", headers=player)
    assert again.status_code == 200, again.text
    assert again.json()["status"] == "pending"
    assert again.json()["request_id"] == request_id

def test_deleted_contact_requests_expire(client, db_session, regular_user):
    from datetime import datetime, timedelta, timezone

    from app.models import ContactRequest
    from tests.conftest import auth_header, make_user

    other = make_user(db_session, email="expire@example.com", username="expireu")
    db_session.add(
        ContactRequest(
            requester_id=regular_user.id,
            target_id=other.id,
            status="deleted",
            deleted_at=datetime.now(timezone.utc) - timedelta(days=31),
        )
    )
    db_session.commit()
    headers = auth_header(client, regular_user.email, "player1")
    page = client.get("/api/me/contacts?view=deleted", headers=headers)
    assert page.status_code == 200
    assert page.json()["total"] == 0

def test_ten_page_visits_grant_vip(client, db_session, regular_user):
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from app.models import UserProfile
    from tests.conftest import auth_header

    headers = auth_header(client, regular_user.email, "player1")
    for index in range(9):
        res = client.post("/api/me/visits", json={"path": f"/ru/page-{index}"}, headers=headers)
        assert res.status_code == 200, res.text
        assert res.json()["is_vip"] is False
        assert res.json()["nav_count"] == index + 1

    repeat = client.post("/api/me/visits", json={"path": "/ru/page-8"}, headers=headers)
    assert repeat.status_code == 200
    assert repeat.json()["nav_count"] == 9

    done = client.post("/api/me/visits", json={"path": "/ru/page-9"}, headers=headers)
    assert done.status_code == 200, done.text
    body = done.json()
    assert body["is_vip"] is True
    assert body["nav_count"] == 0
    until = datetime.fromisoformat(body["vip_until"])
    assert until > datetime.now(timezone.utc) + timedelta(hours=23)

    profile = db_session.scalar(select(UserProfile).where(UserProfile.user_id == regular_user.id))
    assert profile is not None
    profile.moderation_status = "approved"
    profile.is_public = True
    profile.nickname = profile.nickname or "Player"
    db_session.commit()

    public = client.get(f"/api/users/{regular_user.id}")
    assert public.status_code == 200
    assert public.json()["is_vip"] is True
