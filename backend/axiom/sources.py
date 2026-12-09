"""Candidate entry points. Names and categories are hypotheses until a source supports them."""
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Candidate:
    name: str
    category: str
    scope: str
    url: str
    aliases: tuple[str, ...] = ()
    evidence_urls: tuple[str, ...] = ()

    @property
    def domain(self):
        return (urlsplit(self.url).hostname or "").removeprefix("www.")


def item(name, category, scope, url, *aliases, evidence_urls=()):
    return Candidate(name, category, scope, "https://" + url, aliases, evidence_urls)


C = "Private credit manager"
D = "Development finance"
F = "Fund of funds"
I = "Insurer"
B = "Bank"
W = "Wealth channel"
P = "Pension investor"
N = "NBFC"
T = "Corporate treasury"
A = "Alternatives manager"
O = "Family office"
SOURCES = (
    item("Avendus", C, "India", "www.avendus.com/india/asset-management/private-credit"),
    item("Alteria Capital", C, "India", "alteriacapital.com", "Alteria"),
    item("Trifecta Capital", C, "India", "www.trifectacapital.in", "Trifecta"),
    item("InnoVen Capital", C, "India", "www.innovencapital.com", "InnoVen"),
    item("Stride Ventures", C, "India", "strideventures.com"),
    item("BlackSoil", C, "India", "blacksoil.co.in", "BlackSoil Capital"),
    item("Northern Arc Capital", N, "India", "www.northernarc.com", "Northern Arc"),
    item("Vivriti Asset Management", C, "India", "vivritiamc.com", "Vivriti"),
    item("o3 Capital", A, "India", "www.o3capital.com", "o3capital"),
    item("Edelweiss Alternatives", C, "India", "www.edelweissalternatives.com", "Edelweiss Alternative Asset Advisors"),
    item("Kotak Alternate Asset Managers", C, "India", "www.kotakalt.com", "Kotak Alternate", "Kotak Alt"),
    item("Axis Alternatives", A, "India", "www.axisamc.com", "Axis Mutual Fund", "Axis Asset Management"),
    item("360 ONE Asset", A, "India", "www.360.one/asset", "360 ONE", "360 ONE Asset Management"),
    item("Alpha Alternatives", C, "India", "alphaalternatives.in"),
    item("Neo Asset Management", C, "India", "neoassetmanagement.com", "Neo Asset"),
    item("Jiraaf", A, "India", "www.jiraaf.com"),
    item("Anicut Capital", C, "India", "www.anicutcapital.com", "Anicut"),
    item("InCred Alternative Investments", C, "India", "incredalternatives.com", "InCred", "InCred Alternative"),
    item("Niveshaay", A, "India", "niveshaay.com"),
    item("A91 Partners", A, "India", "www.a91partners.com", "A91"),
    item("Chiratae Ventures", A, "India", "www.chiratae.com", "Chiratae"),
    item("Premji Invest", O, "India", "www.premjiinvest.com", "PremjiInvest"),
    item("Catamaran", O, "India", "www.catamaran.in"),
    item("Waterfield Advisors", W, "India", "waterfieldadvisors.com", "Waterfield"),
    item("InCred Wealth", W, "India", "www.incredwealth.com/alternative-investment-funds/"),
    item("Nuvama Wealth", W, "India", "www.nuvamawealth.com", "Nuvama"),
    item("ASK Private Wealth", W, "India", "www.askprivatewealth.com", "ASK Wealth"),
    item("Anand Rathi Wealth", W, "India", "www.anandrathiwealth.in", "Anand Rathi"),
    item("Bajaj Finserv", N, "India", "www.bajajfinserv.in"),
    item("Tata Capital", N, "India", "www.tatacapital.com"),
    item("State Bank of India", B, "India", "sbi.co.in/web/about-us", "State Bank of India"),
    item("HDFC Bank", B, "India", "www.hdfcbank.com"),
    item("ICICI Bank", B, "India", "www.icicibank.com"),
    item("Axis Bank", B, "India", "www.axisbank.com"),
    item("Kotak Mahindra Bank", B, "India", "www.kotak.com", "Kotak Mahindra"),
    item("Federal Bank", B, "India", "www.federalbank.co.in"),
    item("Life Insurance Corporation of India", I, "India", "licindia.in", "Life Insurance Corporation", "LIC of India"),
    item("SBI Life Insurance", I, "India", "www.sbilife.co.in", "SBI Life"),
    item("HDFC Life", I, "India", "www.hdfclife.com"),
    item("ICICI Prudential Life Insurance", I, "India", "www.iciciprulife.com", "ICICI Prudential Life"),
    item("Tata AIA Life Insurance", I, "India", "www.tataaia.com", "Tata AIA"),
    item("Bajaj Life Insurance", I, "India", "www.bajajlifeinsurance.com", "Bajaj Allianz Life", "Bajaj Life"),
    item("SIDBI", F, "India", "www.sidbi.in/en/fund-of-funds-for-startups", "Small Industries Development Bank of India",
         evidence_urls=("https://www.sidbi.in/blog/startup-institutional-investment-sidbi-fund-of-funds",)),
    item("NIIF", F, "India", "www.niifindia.in/private-markets/", "National Investment and Infrastructure Fund"),
    item("NABARD", D, "India", "www.nabard.org", "National Bank for Agriculture and Rural Development"),
    item("IIFCL", D, "India", "www.iifcl.in", "India Infrastructure Finance Company"),
    item("Employees' Provident Fund Organisation", P, "India", "www.epfindia.gov.in", "Employees Provident Fund Organisation", "EPFO"),
    item("IFC", D, "Global", "www.ifc.org/en/what-we-do/sector-expertise/financial-institutions", "International Finance Corporation",
         evidence_urls=("https://disclosures.ifc.org/project-detail/SII/50841/trifecta-iv",
                        "https://www.ifc.org/en/pressroom/2025/trifecta-capital-s-support-for-startups-innovation-youth-employment-and-economic-g")),
    item("Asian Development Bank", D, "Global", "www.adb.org/what-we-do/private-sector-financing", "Asian Development Bank"),
    item("British International Investment", D, "Global", "www.bii.co.uk/en", "British International Investment"),
    item("BIO", D, "Global", "www.bio-invest.be/en", "Belgian Investment Company for Developing Countries"),
    item("Blue Earth Capital", C, "Global", "blueearth.capital/portfolio/northern-arc-investments/", "Blue Earth"),
    item("Anthos Fund & Asset Management", F, "Global", "www.anthosam.com", "Anthos"),
    item("Calvert Impact Capital", C, "Global", "calvertimpact.org", "Calvert Impact"),
    item("Japan International Cooperation Agency", D, "Global", "www.jica.go.jp/english/", "JICA",
         evidence_urls=("https://www.jica.go.jp/english/information/press/2025/20260224_11.html",)),
    item("Asian Infrastructure Investment Bank", D, "Global", "www.aiib.org/en/about-aiib/index.html", "AIIB"),
    item("New Development Bank", D, "Global", "www.ndb.int", "NDB"),
    item("FMO", D, "Global", "www.fmo.nl", "Dutch entrepreneurial development bank"),
    item("Proparco", D, "Global", "www.proparco.fr/en", "Proparco"),
    item("DEG", D, "Global", "www.deginvest.de/en/", "DEG"),
    item("U.S. International Development Finance Corporation", D, "Global", "www.dfc.gov", "Development Finance Corporation"),
    item("Blackstone", C, "Global", "www.blackstone.com/our-businesses/credit-and-insurance/"),
    item("KKR", C, "Global", "www.kkr.com/invest/credit"),
    item("Apollo Global Management", C, "Global", "www.apollo.com/strategies/asset-management/credit", "Apollo"),
    item("Ares Management", C, "Global", "www.aresmgmt.com/our-business/credit", "Ares"),
    item("Oaktree Capital Management", C, "Global", "www.oaktreecapital.com/strategies/credit", "Oaktree"),
    item("Brookfield Asset Management", C, "Global", "www.brookfield.com/our-businesses/credit", "Brookfield"),
    item("Carlyle", C, "Global", "www.carlyle.com/our-business/global-credit"),
    item("Blue Owl Capital", C, "Global", "www.blueowl.com", "Blue Owl"),
    item("ICG", C, "Global", "www.icgam.com", "Intermediate Capital Group"),
    item("PIMCO", C, "Global", "www.pimco.com/us/en/investments/alternatives/private-credit"),
    item("Partners Group", C, "Global", "www.partnersgroup.com/en/our-business/private-credit/"),
    item("StepStone Group", C, "Global", "www.stepstonegroup.com/strategies/private-debt/", "StepStone"),
    item("Hamilton Lane", C, "Global", "www.hamiltonlane.com"),
    item("Pantheon", A, "Global", "www.pantheon.com"),
    item("Macquarie Asset Management", C, "Global", "www.macquarie.com/us/en/about/company/macquarie-asset-management/private-credit.html", "Macquarie"),
    item("Ninety One", C, "Global", "ninetyone.com", "Ninety One"),
    item("M&G Investments", C, "Global", "www.mandg.com/investments/professional-investor/en-gb/solutions/private-assets/private-credit", "M&G"),
    item("CPP Investments", P, "Global", "www.cppinvestments.com/the-fund/our-investments/credit-investments/", "CPP Investments", "CPP Investment Board"),
    item("Ontario Teachers’ Pension Plan", P, "Global", "www.otpp.com/en-ca/investments/", "Ontario Teachers"),
    item("CDPQ", P, "Global", "www.lacaisse.com/en", "La Caisse", "Caisse de dépôt et placement du Québec"),
    item("AustralianSuper", P, "Global", "www.australiansuper.com"),
    item("GIC", P, "Global", "www.gic.com.sg/our-investments/", "GIC"),
    item("Temasek", A, "Global", "www.temasek.com.sg/en/our-investments"),
    item("ADIA", P, "Global", "www.adia.ae/en/investments", "Abu Dhabi Investment Authority"),
    item("Mubadala", A, "Global", "www.mubadala.com/en/what-we-do", "Mubadala"),
    item("J.P. Morgan Private Bank", W, "Global", "privatebank.jpmorgan.com", "J.P. Morgan Private Bank", "J.P. Morgan"),
    item("UBS", W, "Global", "www.ubs.com/global/en/wealthmanagement.html", "UBS"),
    item("HSBC", B, "Global", "www.hsbc.com/who-we-are", "HSBC"),
    item("Standard Chartered", B, "Global", "www.sc.com/en/about/"),
)


@dataclass(frozen=True)
class Disclosure:
    url: str
    reference: str
    description: str
    experience: str
    external_allocation: bool = False
    identity_url: str | None = None


BIO_FIRST_CLOSE = "https://www.bio-invest.be/en/news/northern-arc-india-impact-fund-raises-inr-650-m-from-bio"
FIRST_CLOSE_TEXT = r"NAIIF has raised and deployed.{0,100}Blue Earth Capital.{0,80}Anthos Fund & Asset Management.{0,80}Calvert Impact Capital.{0,40}participated in the first close"
NIIF_PRIVATE_MARKETS = "https://www.niifindia.in/news/niif-secures-commitments-of-usd-750-million-for-private-markets-fund-ii/"
NIIF_ALLOCATORS = r"PMF-II is anchored by the Government of India.{0,150}commitments from several institutional investors including existing investors of the Private Markets Fund-I such as the Asian Infrastructure Investment Bank.{0,30}New Development Bank"
DEG_VIVRITI = "https://www.vivritiamc.com/thinktank/deg-commits-usd-25-million-to-vivritis-gift-city-fund-to-expand-financing-for-small-businesses-and-women-entrepreneurs-in-indiaa"

# Each source lead requires a fresh page retrieval and a match for the attributed activity.
# The link's publishing domain is pinned independently of the organisation.
DISCLOSURES = {
    "bio-invest.be": Disclosure(
        "https://www.bio-invest.be/en/investments/northern-arc-india-impact-fund",
        r"BIO has (?:invested|made a contribution).{0,125}Northern Arc India Impact fund, a private debt fund focused on India",
        "Published contribution to an Indian private-debt fund", "Private credit", external_allocation=True),
    "trifectacapital.in": Disclosure(
        "https://www.ifc.org/en/pressroom/2025/trifecta-capital-s-support-for-startups-innovation-youth-employment-and-economic-g",
        r"Trifecta Capital is India.s leading alternative financing platform for startups, offering venture debt",
        "Published Indian venture-debt activity by a potential competing manager", "Venture debt"),
    "blueearth.capital": Disclosure(BIO_FIRST_CLOSE, FIRST_CLOSE_TEXT,
        "Named participant in the first close of an Indian private-debt fund", "Private credit", external_allocation=True),
    "anthosam.com": Disclosure(BIO_FIRST_CLOSE, FIRST_CLOSE_TEXT,
        "Named participant in the first close of an Indian private-debt fund", "Private credit", external_allocation=True),
    "calvertimpact.org": Disclosure(BIO_FIRST_CLOSE, FIRST_CLOSE_TEXT,
        "Named participant in the first close of an Indian private-debt fund", "Private credit", external_allocation=True),
    "mandg.com": Disclosure(
        "https://www.ifc.org/en/pressroom/2023/vivriti-asset-management-launches-indias-first-securitization-fu",
        r"Vivriti India Retail Asset Fund.{0,250}backed by a capital commitment of.{0,55}from M&G Catalyst",
        "Published capital commitment to an Indian securitisation fund", "Alternatives", external_allocation=True),
    "deginvest.de": Disclosure(
        DEG_VIVRITI,
        r"Germany.s development finance institution, DEG.{0,125}approving a USD 25 million senior debt facility for.{0,90}Vivriti India Retail Assets Fund",
        "Published senior financing to an Indian securitisation fund", "Alternatives", identity_url=DEG_VIVRITI),
    "bii.co.uk": Disclosure(
        "https://www.bii.co.uk/en/our-impact/fund/aavishkaar-india-fund-vi-investment-01/",
        r"Aavishkaar India Fund VI seeks to invest in early-growth companies.{0,175}services in India",
        "Published India fund portfolio entry for early-growth investments", "Alternatives"),
    "sidbi.in": Disclosure(
        "https://www.sidbi.in/blog/startup-institutional-investment-sidbi-fund-of-funds",
        r"SIDBI, as the implementing agency of FFS, provides capital commitments to eligible AIFs",
        "Published Indian startup fund-of-funds commitment programme", "Alternatives"),
    "fmo.nl": Disclosure(
        "https://www.fmo.nl/world-map",
        r"South Asia Growth Fund IV, L\.P\..{0,55}Country: India.{0,100}Approved investment",
        "Published approval for an adjacent India private-equity fund", "Alternatives"),
    "aiib.org": Disclosure(NIIF_PRIVATE_MARKETS, NIIF_ALLOCATORS,
        "Named allocator to a third-party India private-markets fund", "Alternatives"),
    "ndb.int": Disclosure(NIIF_PRIVATE_MARKETS, NIIF_ALLOCATORS,
        "Named allocator to a third-party India private-markets fund", "Alternatives"),
    "jica.go.jp": Disclosure(
        "https://www.jica.go.jp/english/information/press/2025/20260224_11.html",
        r"Japan International Cooperation Agency \(JICA\) signed a subscription agreement to invest in.{0,120}managed by Aavishkaar Capital.{0,100}based in India",
        "Signed subscription to an India-managed supply-chain finance fund", "Alternatives"),
    "niifindia.in": Disclosure(
        "https://www.niifindia.in/private-markets/",
        r"Our Private Markets business provides global institutional investors.{0,90}India.s vibrant private assets market through a mix of third-party fund managers",
        "Published adjacent India private-equity and venture fund allocation strategy", "Alternatives"),
    "waterfieldadvisors.com": Disclosure(
        "https://waterfieldadvisors.com/asset-management/waterfield-fund-of-funds",
        r"Invest in Waterfield.s Fund of Funds.{0,70}access to best alternative investment funds",
        "Indian wealth channel offering access to external alternatives", "Alternatives"),
    "incredwealth.com": Disclosure(
        "https://www.incredwealth.com/alternative-investment-funds/",
        r"Access AIFs across private credit.{0,170}InCred Wealth",
        "Indian wealth channel offering access to private-credit funds", "Private credit"),
}
