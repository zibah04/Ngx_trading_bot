from unittest.mock import Mock

import pytest

from ngxintel import news


RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss><channel>
  <item>
    <title>GTCO reports strong profit growth</title>
    <source>BusinessDay</source>
    <pubDate>Fri, 18 Dec 2026 09:00:00 GMT</pubDate>
    <link>https://businessday.ng/example-gtco-story</link>
  </item>
</channel></rss>"""


def test_headline_tag_is_only_keyword_label():
    assert news.headline_tag("Company reports profit growth") == "Positive terms"
    assert news.headline_tag("Company faces fraud investigation") == "Negative terms"
    assert news.headline_tag("Company holds annual meeting") == "Mixed / neutral"


def test_fetch_headlines_queries_broad_and_selected_publishers(monkeypatch):
    calls = []

    def fake_get(url, params, headers, timeout):
        calls.append(params["q"])
        response = Mock()
        response.content = RSS
        response.raise_for_status.return_value = None
        return response

    monkeypatch.setattr(news.requests, "get", fake_get)
    frame = news.fetch_headlines("GTCO", company_name="Guaranty Trust Holding Company")

    assert len(calls) == 1 + len(news.PUBLISHERS)
    assert any("site:nairametrics.com" in query for query in calls)
    assert any("site:businessday.ng" in query for query in calls)
    assert any("site:thecable.ng" in query for query in calls)
    assert any("site:premiumtimesng.com" in query for query in calls)
    assert "Guaranty Trust Holding Company" in calls[0]
    # Same story returned by each query is de-duplicated by its canonical link.
    assert len(frame) == 1
    assert frame.iloc[0]["publisher"] == "BusinessDay"
    assert frame.iloc[0]["url"] == "https://businessday.ng/example-gtco-story"


def test_fetch_headlines_rejects_synthetic_symbols():
    with pytest.raises(ValueError, match="real NGX ticker"):
        news.fetch_headlines("DEMO_ALPHA")


def test_fetch_headlines_raises_when_all_feeds_fail(monkeypatch):
    def fail(*args, **kwargs):
        raise news.requests.Timeout("timeout")

    monkeypatch.setattr(news.requests, "get", fail)
    with pytest.raises(RuntimeError, match="News feeds unavailable"):
        news.fetch_headlines("GTCO")
