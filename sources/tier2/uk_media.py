from sources.base import RssBaseScraper


class SkyNewsScraper(RssBaseScraper):
    name = "Sky News"
    base_url = "https://news.sky.com"
    domain = "news.sky.com"


class GuardianScraper(RssBaseScraper):
    name = "The Guardian"
    base_url = "https://www.theguardian.com"
    domain = "theguardian.com"


class TheTimesScraper(RssBaseScraper):
    name = "The Times"
    base_url = "https://www.thetimes.co.uk"
    domain = "thetimes.co.uk"


class FTScraper(RssBaseScraper):
    name = "Financial Times"
    base_url = "https://www.ft.com"
    domain = "ft.com"


class TelegraphScraper(RssBaseScraper):
    name = "The Telegraph"
    base_url = "https://www.telegraph.co.uk"
    domain = "telegraph.co.uk"


class EconomistScraper(RssBaseScraper):
    name = "The Economist"
    base_url = "https://www.economist.com"
    domain = "economist.com"
