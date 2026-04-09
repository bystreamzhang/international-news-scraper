from sources.base import RssBaseScraper


class NHKWorldScraper(RssBaseScraper):
    name = "NHK World"
    base_url = "https://www3.nhk.or.jp/nhkworld"
    domain = "nhk.or.jp"


class AsahiScraper(RssBaseScraper):
    name = "Asahi Shimbun"
    base_url = "https://www.asahi.com"
    domain = "asahi.com"


class YomiuriScraper(RssBaseScraper):
    name = "Yomiuri Shimbun"
    base_url = "https://www.yomiuri.co.jp"
    domain = "yomiuri.co.jp"


class NikkeiScraper(RssBaseScraper):
    name = "Nikkei"
    base_url = "https://www.nikkei.com"
    domain = "nikkei.com"


class YonhapScraper(RssBaseScraper):
    name = "Yonhap"
    base_url = "https://en.yna.co.kr"
    domain = "yna.co.kr"


class KBSScraper(RssBaseScraper):
    name = "KBS"
    base_url = "https://www.kbs.co.kr"
    domain = "kbs.co.kr"


class ChosunScraper(RssBaseScraper):
    name = "Chosun Ilbo"
    base_url = "https://www.chosun.com"
    domain = "chosun.com"


class ABCAustraliaScraper(RssBaseScraper):
    name = "ABC Australia"
    base_url = "https://www.abc.net.au"
    domain = "abc.net.au"


class SMHScraper(RssBaseScraper):
    name = "Sydney Morning Herald"
    base_url = "https://www.smh.com.au"
    domain = "smh.com.au"


class StraitTimesScraper(RssBaseScraper):
    name = "Straits Times"
    base_url = "https://www.straitstimes.com"
    domain = "straitstimes.com"


class ZaobaoScraper(RssBaseScraper):
    name = "联合早报"
    base_url = "https://www.zaobao.com.sg"
    domain = "zaobao.com.sg"
    has_chinese = True


class TimesOfIndiaScraper(RssBaseScraper):
    name = "Times of India"
    base_url = "https://timesofindia.indiatimes.com"
    domain = "timesofindia.indiatimes.com"


class NDTVScraper(RssBaseScraper):
    name = "NDTV"
    base_url = "https://www.ndtv.com"
    domain = "ndtv.com"
