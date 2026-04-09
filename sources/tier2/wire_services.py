from sources.base import RssBaseScraper


class BloombergScraper(RssBaseScraper):
    name = "Bloomberg"
    base_url = "https://www.bloomberg.com"
    domain = "bloomberg.com"


class TASSScraper(RssBaseScraper):
    name = "TASS"
    base_url = "https://tass.com"
    domain = "tass.com"


class KyodoScraper(RssBaseScraper):
    name = "Kyodo News"
    base_url = "https://english.kyodonews.net"
    domain = "english.kyodonews.net"


class EFEScraper(RssBaseScraper):
    name = "EFE"
    base_url = "https://www.efe.com"
    domain = "efe.com"


class UPIScraper(RssBaseScraper):
    name = "UPI"
    base_url = "https://www.upi.com"
    domain = "upi.com"
