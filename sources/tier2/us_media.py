from sources.base import RssBaseScraper


class NYTScraper(RssBaseScraper):
    name = "New York Times"
    base_url = "https://www.nytimes.com"
    domain = "nytimes.com"


class WSJScraper(RssBaseScraper):
    name = "Wall Street Journal"
    base_url = "https://www.wsj.com"
    domain = "wsj.com"


class WashingtonPostScraper(RssBaseScraper):
    name = "Washington Post"
    base_url = "https://www.washingtonpost.com"
    domain = "washingtonpost.com"


class LATimesScraper(RssBaseScraper):
    name = "Los Angeles Times"
    base_url = "https://www.latimes.com"
    domain = "latimes.com"


class USATodayScraper(RssBaseScraper):
    name = "USA Today"
    base_url = "https://www.usatoday.com"
    domain = "usatoday.com"


class FoxNewsScraper(RssBaseScraper):
    name = "Fox News"
    base_url = "https://www.foxnews.com"
    domain = "foxnews.com"


class MSNBCScraper(RssBaseScraper):
    name = "MSNBC"
    base_url = "https://www.msnbc.com"
    domain = "msnbc.com"


class NPRScraper(RssBaseScraper):
    name = "NPR"
    base_url = "https://www.npr.org"
    domain = "npr.org"


class NBCNewsScraper(RssBaseScraper):
    name = "NBC News"
    base_url = "https://www.nbcnews.com"
    domain = "nbcnews.com"


class ABCNewsScraper(RssBaseScraper):
    name = "ABC News"
    base_url = "https://abcnews.go.com"
    domain = "abcnews.go.com"


class CBSNewsScraper(RssBaseScraper):
    name = "CBS News"
    base_url = "https://www.cbsnews.com"
    domain = "cbsnews.com"


class TimeScraper(RssBaseScraper):
    name = "Time"
    base_url = "https://time.com"
    domain = "time.com"


class NewYorkerScraper(RssBaseScraper):
    name = "The New Yorker"
    base_url = "https://www.newyorker.com"
    domain = "newyorker.com"


class TheAtlanticScraper(RssBaseScraper):
    name = "The Atlantic"
    base_url = "https://www.theatlantic.com"
    domain = "theatlantic.com"


class NewsweekScraper(RssBaseScraper):
    name = "Newsweek"
    base_url = "https://www.newsweek.com"
    domain = "newsweek.com"
