from abc import ABC, abstractmethod
from datetime import date
from urllib.parse import quote
from email.utils import parsedate_to_datetime


class BaseMediaScraper(ABC):
    name: str = ""
    base_url: str = ""
    language: str = "en"
    has_chinese: bool = False

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    @abstractmethod
    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        """
        Returns a list of article dicts:
        {
            "标题": str,
            "媒体来源": str,
            "发布时间": str,   # YYYY/M/D
            "报道摘要": str,
            "原文链接": str,
        }
        """
        raise NotImplementedError

    @staticmethod
    def make_article(title: str, source: str, pub_date: str, summary: str, url: str) -> dict:
        return {
            "标题": title.strip() if title else "",
            "媒体来源": source,
            "发布时间": pub_date,
            "报道摘要": summary.strip() if summary else "",
            "原文链接": url,
        }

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


class RssBaseScraper(BaseMediaScraper):
    """
    通用 Google News RSS 爬虫基类。
    子类只需声明 name、base_url、domain 三个属性。
    """
    domain: str = ""
    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        import feedparser
        from bs4 import BeautifulSoup

        query = quote(f"{keyword} site:{self.domain}")
        url = f"{self.GOOGLE_NEWS_RSS}?q={query}&hl=en&gl=US&ceid=US:en"

        try:
            feed = feedparser.parse(url)
        except Exception as e:
            print(f"[{self.name}] RSS解析失败: {e}")
            return []

        if feed.bozo and not feed.entries:
            print(f"[{self.name}] RSS解析失败: {feed.bozo_exception}")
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
