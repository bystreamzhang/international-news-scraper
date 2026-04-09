from sources.base import RssBaseScraper


class CBCScraper(RssBaseScraper):
    name = "CBC"
    base_url = "https://www.cbc.ca"
    domain = "cbc.ca"


class GlobeAndMailScraper(RssBaseScraper):
    name = "The Globe and Mail"
    base_url = "https://www.theglobeandmail.com"
    domain = "theglobeandmail.com"


class FolhaScraper(RssBaseScraper):
    name = "Folha de S.Paulo"
    base_url = "https://www.folha.uol.com.br"
    domain = "folha.uol.com.br"


class ClarinScraper(RssBaseScraper):
    name = "Clarín"
    base_url = "https://www.clarin.com"
    domain = "clarin.com"
