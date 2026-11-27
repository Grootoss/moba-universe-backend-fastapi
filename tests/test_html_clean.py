from app.html_clean import clean_article_html


def test_clean_article_html_drops_active_markup():
    raw = (
        '<p onclick="steal()">ok</p>'
        '<a href="javascript:alert(1)">x</a>'
        "<script>alert(1)</script>"
        "<iframe src=\"https://evil.test\"></iframe>"
    )
    cleaned = clean_article_html(raw)
    assert "<script" not in cleaned.lower()
    assert "<iframe" not in cleaned.lower()
    assert "onclick" not in cleaned.lower()
    assert "javascript:" not in cleaned.lower()
    assert "ok" in cleaned
    assert "https://evil.test" not in cleaned


def test_image_token_becomes_picture():
    raw = "[[img src=/images/roles-03.png w=1280 h=720 alt=Карта роума]]"
    cleaned = clean_article_html(raw)
    assert "<picture>" in cleaned
    assert 'srcset="/images/promo/mobile/roles-03.jpg"' in cleaned
    assert 'srcset="/images/promo/tablet/roles-03.jpg"' in cleaned
    assert 'src="/images/promo/desktop/roles-03.jpg"' in cleaned
    assert 'alt="Карта роума"' in cleaned
    assert 'width="1280"' in cleaned
    assert 'height="720"' in cleaned
    assert "[[img" not in cleaned


def test_image_token_drops_unsafe_sources():
    cleaned = clean_article_html(
        "[[img src=https://evil.test/a.png alt=x]] [[img src=/images/../secret.png alt=x]]"
    )
    assert "evil" not in cleaned
    assert "secret" not in cleaned
    assert "<img" not in cleaned
