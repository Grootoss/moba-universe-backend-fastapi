"""Public guides and the admin editor."""

from app.models import Category
from tests.conftest import auth_header

def test_list_articles_published_only(client, published_article, draft_article):
    res = client.get("/api/evergreen/articles")
    assert res.status_code == 200
    items = res.json()
    assert isinstance(items, list)
    assert {a["slug"] for a in items} == {"mythic-guide"}
    mythic = next(a for a in items if a["slug"] == "mythic-guide")
    assert mythic["title"] == "Как апнуть миф"
    assert mythic["excerpt"] == "Кратко"
    assert "translations" not in mythic
    assert "text" not in mythic
    assert "<p>Текст</p>" not in res.text

    en = client.get("/api/evergreen/articles?lang=en")
    assert en.status_code == 200
    en_item = next(a for a in en.json() if a["slug"] == "mythic-guide")
    assert en_item["title"] == "How to reach Mythic"
    assert "<p>Text</p>" not in en.text

def test_get_article_by_slug(client, published_article):
    res = client.get("/api/evergreen/articles/mythic-guide")
    assert res.status_code == 200
    assert res.headers["cache-control"] == "public, max-age=60"
    data = res.json()
    assert data["slug"] == "mythic-guide"
    assert set(data["translations"]) == {"ru", "en"}
    assert data["translations"]["ru"]["title"] == "Как апнуть миф"
    assert data["translations"]["ru"]["text"] == "<p>Текст</p>"
    assert data["translations"]["ru"]["mlbb_example"] == ""
    assert data["translations"]["en"]["text"] == "<p>Text</p>"
    assert data["created_at"]
    assert data["updated_at"]

def test_get_article_missing_slug(client):
    res = client.get("/api/evergreen/articles/no-such-slug")
    assert res.status_code == 404

def test_list_categories_public(client, category):
    res = client.get("/api/evergreen/categories")
    assert res.status_code == 200
    assert res.json() == [
        {"slug": "guides", "name_ru": "Гайды", "name_en": "Guides"},
        {"slug": "mlbb", "name_ru": "MLBB", "name_en": "MLBB"},
    ]

def test_filter_articles_by_category(client, published_article, category, admin_user, db_session):
    other = Category(slug="empty-cat", name_ru="Пусто", name_en="Empty")
    db_session.add(other)
    db_session.commit()

    res = client.get(f"/api/evergreen/articles?paginated=true&category={category.slug}")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert [item["slug"] for item in body["items"]] == ["mythic-guide"]

    res_empty = client.get("/api/evergreen/articles?paginated=true&category=empty-cat")
    assert res_empty.status_code == 200
    assert res_empty.json()["total"] == 0
    assert res_empty.json()["items"] == []

def test_article_search_uses_the_active_language(client, published_article, draft_article):
    ru = client.get("/api/evergreen/articles?paginated=true&lang=ru&q=Текст")
    assert ru.status_code == 200
    assert [item["slug"] for item in ru.json()["items"]] == ["mythic-guide"]

    en = client.get("/api/evergreen/articles?paginated=true&lang=en&q=Текст")
    assert en.status_code == 200
    assert en.json()["items"] == []

    draft = client.get("/api/evergreen/articles?paginated=true&q=Черновик")
    assert draft.json()["total"] == 0

def test_related_articles_skip_self_and_drafts(client, published_article, draft_article, db_session, admin_user, category):
    from app.models import Article, ArticleStatus, ArticleTranslation

    other = Article(
        slug="second-guide",
        category_id=category.id,
        author_id=admin_user.id,
        status=ArticleStatus.published.value,
    )
    other.translations.append(
        ArticleTranslation(lang="ru", title="Второй гайд", excerpt="Ещё", content="<p>body</p>")
    )
    db_session.add(other)
    db_session.commit()

    res = client.get("/api/evergreen/articles/mythic-guide/related?lang=ru")
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    slugs = [item["slug"] for item in res.json()]
    assert slugs == ["second-guide"]
    assert res.json()[0]["title"] == "Второй гайд"
    assert "text" not in res.json()[0]
    assert "<p>body</p>" not in res.text

def test_related_limit_caps_the_list(client, admin_user, published_article, category):
    headers = auth_header(client, admin_user.email, "adminpass")
    created = client.post(
        "/api/admin/articles",
        headers=headers,
        json={
            "slug": "second-public",
            "category_slug": category.slug,
            "status": "published",
            "translations": {
                "ru": {"title": "Второй", "excerpt": "", "content": "<p>b</p>"},
                "en": {"title": "Second", "excerpt": "", "content": "<p>b</p>"},
            },
        },
    )
    assert created.status_code == 200, created.text
    res = client.get("/api/evergreen/articles/mythic-guide/related?limit=1")
    assert res.status_code == 200
    slugs = [item["slug"] for item in res.json()]
    assert slugs == ["second-public"]

def test_flat_lang_returns_one_translation(client, published_article):
    res = client.get("/api/evergreen/articles/mythic-guide?lang=en")
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "How to reach Mythic"
    assert data["translations"] is None
    assert "Text" in data["text"]
    assert "Текст" not in data["text"]

def test_crud_requires_auth(client):
    res = client.post(
        "/api/admin/articles",
        json={
            "slug": "x",
            "status": "published",
            "translations": {
                "ru": {"title": "t", "excerpt": "", "content": "c"},
                "en": {"title": "t", "excerpt": "", "content": "c"},
            },
        },
    )
    assert res.status_code == 401

def test_crud_forbidden_for_user(client, regular_user):
    headers = auth_header(client, regular_user.email, "player1")
    res = client.post(
        "/api/admin/articles",
        headers=headers,
        json={
            "slug": "user-article",
            "status": "published",
            "translations": {
                "ru": {"title": "t", "excerpt": "", "content": "c"},
                "en": {"title": "t", "excerpt": "", "content": "c"},
            },
        },
    )
    assert res.status_code == 403

def test_create_article_as_admin(client, admin_user, category):
    headers = auth_header(client, admin_user.email, "adminpass")
    res = client.post(
        "/api/admin/articles",
        headers=headers,
        json={
            "slug": "admin-created",
            "category_slug": category.slug,
            "status": "published",
            "cover_image": "https://example.com/c.jpg",
            "translations": {
                "ru": {"title": "Заголовок", "excerpt": "e", "content": "<p>ru</p>"},
                "en": {"title": "Title", "excerpt": "e", "content": "<p>en</p>"},
            },
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["slug"] == "admin-created"
    assert data["status"] == "published"
    assert data["title_ru"] == "Заголовок"

    public = client.get("/api/evergreen/articles/admin-created")
    assert public.status_code == 200
    assert public.json()["cover_image"] == "https://example.com/c.jpg"

def test_admin_mlbb_example_roundtrip(client, admin_user, category):
    headers = auth_header(client, admin_user.email, "adminpass")
    res = client.post(
        "/api/admin/articles",
        headers=headers,
        json={
            "slug": "mlbb-block-test",
            "category_slug": category.slug,
            "status": "published",
            "translations": {
                "ru": {
                    "title": "RU",
                    "excerpt": "",
                    "content": "<p>ru</p>",
                    "mlbb_example": "<p>mlbb ru</p>",
                },
                "en": {
                    "title": "EN",
                    "excerpt": "",
                    "content": "<p>en</p>",
                    "mlbb_example": "<p>mlbb en</p>",
                },
            },
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["mlbb_example_ru"] == "<p>mlbb ru</p>"
    assert data["mlbb_example_en"] == "<p>mlbb en</p>"

    public = client.get("/api/evergreen/articles/mlbb-block-test")
    assert public.status_code == 200
    tr = public.json()["translations"]
    assert tr["ru"]["mlbb_example"] == "<p>mlbb ru</p>"
    assert tr["en"]["mlbb_example"] == "<p>mlbb en</p>"

def test_admin_unpublish_hides_the_guide(client, admin_user, published_article):
    headers = auth_header(client, admin_user.email, "adminpass")
    updated = client.patch(
        f"/api/admin/articles/{published_article.id}",
        headers=headers,
        json={"status": "draft"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "draft"
    assert client.get("/api/evergreen/articles/mythic-guide").status_code == 404

def test_duplicate_article_slug_is_rejected(client, admin_user, published_article, category):
    headers = auth_header(client, admin_user.email, "adminpass")
    res = client.post(
        "/api/admin/articles",
        headers=headers,
        json={
            "slug": "mythic-guide",
            "category_slug": category.slug,
            "status": "draft",
            "translations": {
                "ru": {"title": "Ещё", "excerpt": "", "content": "<p>a</p>"},
                "en": {"title": "Again", "excerpt": "", "content": "<p>a</p>"},
            },
        },
    )
    assert res.status_code == 400
    assert res.json()["detail"] == "Slug already exists"

def test_admin_delete_removes_the_guide(client, admin_user, published_article):
    headers = auth_header(client, admin_user.email, "adminpass")
    deleted = client.delete(f"/api/admin/articles/{published_article.id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True
    assert client.get("/api/evergreen/articles/mythic-guide").status_code == 404
    missing = client.delete("/api/admin/articles/999999", headers=headers)
    assert missing.status_code == 404
