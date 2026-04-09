from sources.base import RssBaseScraper


class AlJazeeraScraper(RssBaseScraper):
    name = "Al Jazeera"
    base_url = "https://www.aljazeera.com"
    domain = "aljazeera.com"


class HaaretzScraper(RssBaseScraper):
    name = "Haaretz"
    base_url = "https://www.haaretz.com"
    domain = "haaretz.com"
