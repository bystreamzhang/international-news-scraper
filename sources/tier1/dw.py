import requests
from datetime import date
from bs4 import BeautifulSoup
from sources.base import BaseMediaScraper


class DWScraper(BaseMediaScraper):
    name = "DW"
    base_url = "https://www.dw.com"
    language = "en"
    has_chinese = True

    SEARCH_URL = "https://www.dw.com/search/"

    def search(
        self,
        keyword: str,
        start_date: date,
        end_date: date,
        page: int = 1,
    ) -> list[dict]:
        if self._is_chinese(keyword):
            return self._search_zh(keyword, start_date, end_date, page)
        else:
            return self._search_en(keyword, start_date, end_date, page)

    def _search_en(self, keyword, start_date, end_date, page):
        params = {
            "languageCode": "en",
            "item": keyword,
            "searchNavigationId": "9097",
            "pageIndex": page - 1,
        }
        return self._fetch_and_parse(params, start_date, end_date, source_label=self.name)

    def _search_zh(self, keyword, start_date, end_date, page):
        params = {
            "languageCode": "zh",
            "item": keyword,
            "pageIndex": page - 1,
        }
        return self._fetch_and_parse(
            params, start_date, end_date, source_label=f"{self.name}中文"
        )

    def _fetch_and_parse(self, params, start_date, end_date, source_label):
        try:
            resp = requests.get(
                self.SEARCH_URL,
                params=params,
                headers=self.HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
        except Exception as e:
            print(f"[DW] 请求失败: {e}")
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        articles = []

        items = soup.select(
            ".searchResult, .search-result, "
            "[data-tracking-name='article-teaser'], "
            "article"
        )

        for item in items:
            title_el = item.select_one("h2, h3, .title, .headline")
            link_el = item.select_one("a[href]")
            summary_el = item.select_one("p, .teaser-text, .description")
            time_el = item.select_one("time, .date")

            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            href = link_el["href"] if link_el else ""
            if href.startswith("/"):
                url = self.base_url + href
            elif not href.startswith("http"):
                url = self.base_url + "/" + href
            else:
                url = href

            summary = summary_el.get_text(strip=True) if summary_el else ""
            pub_date = ""
            if time_el:
                dt_attr = time_el.get("datetime", "") or time_el.get_text(strip=True)
                pub_date = self._parse_date(dt_attr)

            if pub_date and not self._in_range(pub_date, start_date, end_date):
                continue

            articles.append(
                self.make_article(title, source_label, pub_date, summary, url)
            )

        return articles

    @staticmethod
    def _is_chinese(text: str) -> bool:
        return any("\u4e00" <= ch <= "\u9fff" for ch in text)

    @staticmethod
    def _parse_date(raw: str) -> str:
        if not raw:
            return ""
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return f"{dt.year}/{dt.month}/{dt.day}"
        except Exception:
            # Try "DD.MM.YYYY" DW German date format
            try:
                from datetime import datetime
                dt = datetime.strptime(raw.strip(), "%d.%m.%Y")
                return f"{dt.year}/{dt.month}/{dt.day}"
            except Exception:
                return raw[:10].replace("-", "/")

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
