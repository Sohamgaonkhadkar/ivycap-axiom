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
    item("NIIF", F, "India", "niifindia.in", "National Investment and Infrastructure Fund"),
    item("NABARD", D, "India", "www.nabard.org", "National Bank for Agriculture and Rural Development"),
    item("IIFCL", D, "India", "www.iifcl.in", "India Infrastructure Finance Company"),
    item("Employees' Provident Fund Organisation", P, "India", "www.epfindia.gov.in", "Employees Provident Fund Organisation", "EPFO"),
    item("IFC", D, "Global", "www.ifc.org/en/what-we-do/sector-expertise/financial-institutions", "International Finance Corporation",
         evidence_urls=("https://disclosures.ifc.org/project-detail/SII/50841/trifecta-iv",
                        "https://www.ifc.org/en/pressroom/2025/trifecta-capital-s-support-for-startups-innovation-youth-employment-and-economic-g")),
    item("Asian Development Bank", D, "Global", "www.adb.org/what-we-do/private-sector-financing", "Asian Development Bank"),
    item("British International Investment", D, "Global", "www.bii.co.uk/en", "British International Investment"),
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
