from sources.base import RssBaseScraper


class LeMondeScraper(RssBaseScraper):
    name = "Le Monde"
    base_url = "https://www.lemonde.fr"
    domain = "lemonde.fr"


class LeFigaroScraper(RssBaseScraper):
    name = "Le Figaro"
    base_url = "https://www.lefigaro.fr"
    domain = "lefigaro.fr"


class France24Scraper(RssBaseScraper):
    name = "France 24"
    base_url = "https://www.france24.com"
    domain = "france24.com"


class DerSpiegelScraper(RssBaseScraper):
    name = "Der Spiegel"
    base_url = "https://www.spiegel.de"
    domain = "spiegel.de"


class SueddeutscheScraper(RssBaseScraper):
    name = "Süddeutsche Zeitung"
    base_url = "https://www.sueddeutsche.de"
    domain = "sueddeutsche.de"


class FAZScraper(RssBaseScraper):
    name = "Frankfurter Allgemeine"
    base_url = "https://www.faz.net"
    domain = "faz.net"


class ElPaisScraper(RssBaseScraper):
    name = "El País"
    base_url = "https://elpais.com"
    domain = "elpais.com"


class CorriereScraper(RssBaseScraper):
    name = "Corriere della Sera"
    base_url = "https://www.corriere.it"
    domain = "corriere.it"


class RTScraper(RssBaseScraper):
    name = "RT"
    base_url = "https://www.rt.com"
    domain = "rt.com"
