import feedparser
from datetime import date
from urllib.parse import quote
from email.utils import parsedate_to_datetime
from sources.base import BaseMediaScraper


class ReutersScraper(BaseMediaScraper):
    name = "Reuters"
    base_url = "https://www.reuters.com"
    language = "en"
    has_chinese = False

    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        # Reuters官方API需认证，改用Google News RSS
        query = quote(f"{keyword} site:reuters.com")
        url = f"{self.GOOGLE_NEWS_RSS}?q={query}&hl=en&gl=US&ceid=US:en"

        try:
            feed = feedparser.parse(url)
        except Exception as e:
            print(f"[Reuters] RSS解析失败: {e}")
            return []

        if feed.bozo and not feed.entries:
            print(f"[Reuters] RSS解析失败: {feed.bozo_exception}")
            return []

        articles = []
        for entry in feed.entries:
            title = entry.get("title", "")
            if not title:
                continue

            link = entry.get("link", "")
            summary = entry.get("summary", "")
            if summary:
                try:
                    from bs4 import BeautifulSoup
                    summary = BeautifulSoup(summary, "lxml").get_text(strip=True)
                except Exception:
                    pass

            pub_date = ""
            published = entry.get("published", "")
            if published:
                try:
                    dt = parsedate_to_datetime(published)
                    pub_date = f"{dt.year}/{dt.month}/{dt.day}"
                except Exception:
                    pub_date = published[:10].replace("-", "/")

            if pub_date and not self._in_range(pub_date, start_date, end_date):
                continue

            articles.append(
                self.make_article(title, self.name, pub_date, summary, link)
            )

        return articles

    @staticmethod
    def _in_range(pub_date: str, start_date: date, end_date: date) -> bool:
        if not pub_date:
            return True
        try:
            parts = pub_date.split("/")
            d = date(int(parts[0]), int(parts[1]), int(parts[2]))
            return start_date <= d <= end_date
        except Exception:
            return True
