from app.html_clean import clean_article_html


def test_clean_article_html_drops_active_markup():
    raw = (
        '<p onclick="steal()">ok</p>'
        '<a href="javascript:alert(1)">x</a>'
        "<script>alert(1)</script>"
        "<iframe src=\"https://evil.test\"></iframe>"
    )
    assert clean_article_html(raw) == "<p>ok</p><a>x</a>"


def test_image_token_becomes_picture():
    raw = "[[img src=/images/roles-03.png w=1280 h=720 alt=Карта роума]]"
    assert clean_article_html(raw) == (
        '<figure class="article-picture"><picture>'
        '<source media="(max-width: 767px)" srcset="/images/promo/mobile/roles-03.jpg" width="640" height="360">'
        '<source media="(max-width: 1023px)" srcset="/images/promo/tablet/roles-03.jpg" width="1024" height="576">'
        '<img src="/images/promo/desktop/roles-03.jpg" alt="Карта роума" width="1280" height="720" '
        'loading="lazy" decoding="async">'
        "</picture></figure>"
    )


def test_image_token_drops_unsafe_sources():
    cleaned = clean_article_html(
        "[[img src=https://evil.test/a.png alt=x]] [[img src=/images/../secret.png alt=x]]"
    )
    assert cleaned == ""
