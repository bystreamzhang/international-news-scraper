import feedparser
import requests
from datetime import date
from urllib.parse import quote
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from sources.base import BaseMediaScraper


class BBCScraper(BaseMediaScraper):
    name = "BBC"
    base_url = "https://www.bbc.com"
    language = "en"
    has_chinese = True

    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"
    # BBC中文 RSS
    BBC_ZH_RSS = "https://feeds.bbci.co.uk/zhongwen/simp/rss.xml"

    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        if self._is_chinese(keyword):
            return self._search_zh(keyword, start_date, end_date)
        else:
            return self._search_en(keyword, start_date, end_date)

    def _search_en(self, keyword, start_date, end_date):
        query = quote(f"{keyword} site:bbc.com OR site:bbc.co.uk")
        url = f"{self.GOOGLE_NEWS_RSS}?q={query}&hl=en&gl=US&ceid=US:en"

        try:
            feed = feedparser.parse(url)
        except Exception as e:
            print(f"[BBC] RSS解析失败: {e}")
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

            pub_date = self._parse_rss_date(entry.get("published", ""))
            if pub_date and not self._in_range(pub_date, start_date, end_date):
                continue

            articles.append(
                self.make_article(title, self.name, pub_date, summary, link)
            )

        return articles

    def _search_zh(self, keyword, start_date, end_date):
        # BBC中文RSS全量拉取后按关键词过滤
        try:
            feed = feedparser.parse(self.BBC_ZH_RSS)
        except Exception as e:
            print(f"[BBC-ZH] RSS解析失败: {e}")
            return []

        articles = []
        for entry in feed.entries:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            if summary:
                try:
                    summary = BeautifulSoup(summary, "lxml").get_text(strip=True)
                except Exception:
                    pass

            # 关键词过滤
            text = title + " " + summary
            if keyword not in text:
                continue

            link = entry.get("link", "")
            pub_date = self._parse_rss_date(entry.get("published", ""))
            if pub_date and not self._in_range(pub_date, start_date, end_date):
                continue

            articles.append(
                self.make_article(title, f"{self.name}中文", pub_date, summary, link)
            )

        return articles

    @staticmethod
    def _parse_rss_date(published: str) -> str:
        if not published:
            return ""
        try:
            dt = parsedate_to_datetime(published)
            return f"{dt.year}/{dt.month}/{dt.day}"
        except Exception:
            return published[:10].replace("-", "/")

    @staticmethod
    def _is_chinese(text: str) -> bool:
        return any("\u4e00" <= ch <= "\u9fff" for ch in text)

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
