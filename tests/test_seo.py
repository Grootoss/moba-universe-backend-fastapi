"""Health, robots, sitemap, feed, and the HTML snapshot."""

import re
from datetime import date, datetime, timezone

from app.config import get_settings
from app.routers.seo import _hub_entries, _lastmod, _render, _xml
from tests.support import publish_profile

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_robots_txt(client):
    res = client.get("/robots.txt")
    assert res.status_code == 200
    base = get_settings().site_url.rstrip("/")
    assert f"Sitemap: {base}/sitemap.xml" in res.text
    assert "Allow: /" in res.text
    assert "Disallow: /admin" in res.text
    assert "Disallow: /admin/" in res.text
    assert "Disallow: /api/" in res.text
    assert "Clean-param:" in res.text

def test_sitemap_includes_published_article(client, published_article):
    res = client.get("/sitemap.xml")
    assert res.status_code == 200
    assert "application/xml" in res.headers["content-type"]
    assert "/ru/evergreen/mythic-guide" in res.text
    assert "/en/evergreen/mythic-guide" in res.text
    assert "/ru/evergreen" in res.text
    assert "/en/evergreen" in res.text
    assert "/ru/about" in res.text
    assert "/en/links" not in res.text
    assert "/ru</loc>" in res.text
    assert "/en</loc>" in res.text
    base = get_settings().site_url.rstrip("/")
    assert f'hreflang="x-default" href="{base}/ru"' in res.text
    xdefaults = re.findall(r'hreflang="x-default" href="([^"]+)"', res.text)
    assert xdefaults
    assert all("/ru" in href for href in xdefaults)
    # Hubs must not fake lastmod=today; only dated records get <lastmod>
    assert res.text.count("<lastmod>") == 2
    stamp = (published_article.updated_at or published_article.created_at).date().isoformat()
    assert f"<lastmod>{stamp}</lastmod>" in res.text

def test_sitemap_head_and_db_outage(client, monkeypatch):
    head = client.head("/sitemap.xml")
    assert head.status_code == 200
    assert "xml" in head.headers["content-type"]

    def boom(_db):
        raise RuntimeError("db down")

    monkeypatch.setattr("app.routers.seo._load_entries", boom)
    res = client.get("/sitemap.xml")
    assert res.status_code == 200
    assert "application/xml" in res.headers["content-type"]
    assert "/ru</loc>" in res.text
    assert "/en</loc>" in res.text

def test_sitemap_includes_public_user_not_admin(client, db_session, regular_user, admin_user):
    publish_profile(db_session, regular_user, "GoldCarry")
    publish_profile(db_session, admin_user, "SiteAdmin")

    res = client.get("/sitemap.xml")
    assert res.status_code == 200
    assert f"/ru/user/{regular_user.id}" not in res.text
    assert f"/en/user/{regular_user.id}" not in res.text
    assert f"/user/{admin_user.id}" not in res.text

def test_feed_and_article_html_are_indexable(client, published_article):
    feed = client.get("/feed.xml")
    assert feed.status_code == 200
    assert "application/rss+xml" in feed.headers["content-type"]
    assert "/ru/evergreen/mythic-guide" in feed.text
    assert "/en/evergreen/mythic-guide" in feed.text

    page = client.get("/seo/page/ru/evergreen/mythic-guide")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert "index, follow" in page.text
    assert "Как апнуть миф" in page.text
    assert 'rel="canonical"' in page.text
    assert 'hreflang="x-default"' in page.text
    assert page.text.index('hreflang="x-default"') < page.text.index("/ru/evergreen/mythic-guide", page.text.index("x-default"))

    missing = client.get("/seo/page/ru/evergreen/no-such-article")
    assert missing.status_code == 404

    key = client.get("/7f3a9c2e1b84d056a4e8c17b90d2f6a3.txt")
    assert key.status_code == 200
    assert key.text == "7f3a9c2e1b84d056a4e8c17b90d2f6a3"

def test_hub_html_and_clean_article(client, published_article, db_session):
    ru = next(tr for tr in published_article.translations if tr.lang == "ru")
    ru.content = "<p>ok</p><script>alert(1)</script>"
    db_session.commit()

    home = client.get("/seo/page/ru")
    assert home.status_code == 200
    assert "Фан-сайт по MOBA-играм" in home.text
    assert "/ru/evergreen" in home.text

    guides = client.get("/seo/page/ru/evergreen")
    assert guides.status_code == 200
    assert "mythic-guide" in guides.text
    assert "Как апнуть миф" in guides.text

    page = client.get("/seo/page/ru/evergreen/mythic-guide")
    assert page.status_code == 200
    assert "<p>ok</p>" in page.text
    assert "alert(1)" not in page.text

    public = client.get("/api/evergreen/articles/mythic-guide")
    assert public.json()["translations"]["ru"]["text"] == "<p>ok</p>"

def test_unknown_seo_language_is_404(client):
    assert client.get("/seo/page/de").status_code == 404
    assert client.get("/seo/page/fr/evergreen").status_code == 404

def test_lastmod_accepts_datetime_and_date():
    assert _lastmod(datetime(2026, 8, 14, 12, 0, tzinfo=timezone.utc)) == "2026-08-14"
    assert _lastmod(date(2026, 8, 10)) == "2026-08-10"
    assert _lastmod(None) is None

def test_hubs_omit_lastmod_and_x_default_is_russian():
    xml = _render(_hub_entries("https://mobauniverse.com"))
    assert "<lastmod>" not in xml
    assert 'hreflang="x-default" href="https://mobauniverse.com/ru"' in xml
    assert "/ru/evergreen" in xml
    assert "/en/privacy" in xml

def test_xml_escapes_quotes_in_urls():
    assert _xml('https://example.com/a"b') == "https://example.com/a&quot;b"
