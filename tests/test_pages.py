"""The editable About page."""

from tests.conftest import auth_header

def test_about_page(client, admin_user):
    from tests.conftest import auth_header

    about = client.get("/api/pages/about?lang=ru")
    assert about.status_code == 200
    assert about.json()["h1"] == "О сайте"
    assert about.json()["body"] == (
        "Moba Universe — неофициальный фан-сайт. Его ведут игроки для друзей и тех, "
        "кто играет рядом. Здесь можно почитать гайд, пройти тест и оставить свою "
        "страницу в каталоге. Деньги за это не берём."
    )
    english = client.get("/api/pages/about?lang=en")
    assert english.status_code == 200
    assert english.json()["body"] == (
        "Moba Universe is an unofficial fan site. Players run it for friends and for "
        "people who play nearby. You can read a guide, take a test, and add your page "
        "to the directory. We do not charge for this."
    )
    missing = client.get("/api/pages/links?lang=en")
    assert missing.status_code == 404

    headers = auth_header(client, admin_user.email, "adminpass")
    saved = client.put(
        "/api/admin/pages/about",
        headers=headers,
        json={
            "copies": [
                {
                    "lang": "ru",
                    "title": "О сайте",
                    "h1": "О нас",
                    "body": "Текст",
                    "blocks": [
                        {"kind": "link", "label": "YouTube", "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
                        {"kind": "youtube", "label": "Ролик", "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
                        {"kind": "image", "label": "Обложка", "url": "/images/roles-03.png"},
                    ],
                },
                {"lang": "en", "title": "About", "h1": "About", "body": "Text", "blocks": []},
            ]
        },
    )
    assert saved.status_code == 200, saved.text
    public = client.get("/api/pages/about?lang=ru")
    kinds = [block["kind"] for block in public.json()["blocks"]]
    assert kinds == ["link", "youtube", "image"]
    assert public.json()["blocks"][1]["url"] == "dQw4w9WgXcQ"

    rejected = client.put(
        "/api/admin/pages/about",
        headers=headers,
        json={
            "copies": [
                {"lang": "ru", "title": "О сайте", "h1": "О сайте", "body": "Текст", "blocks": [{"kind": "youtube", "label": "", "url": "https://example.com"}]},
                {"lang": "en", "title": "About", "h1": "About", "body": "Text", "blocks": []},
            ]
        },
    )
    assert rejected.status_code == 422
    kept = client.get("/api/pages/about?lang=ru")
    assert kept.json()["h1"] == "О нас"
    assert [block["kind"] for block in kept.json()["blocks"]] == ["link", "youtube", "image"]
    gone = client.put(
        "/api/admin/pages/links",
        headers=headers,
        json={
            "copies": [
                {"lang": "ru", "title": "Ссылки", "h1": "Ссылки", "body": "", "blocks": []},
                {"lang": "en", "title": "Links", "h1": "Links", "body": "", "blocks": []},
            ]
        },
    )
    assert gone.status_code == 404
