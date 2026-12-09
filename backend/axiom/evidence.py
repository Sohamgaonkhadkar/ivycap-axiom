"""Bounded public-source acquisition and conservative, extractive verification."""
from dataclasses import dataclass
from functools import lru_cache
from ipaddress import ip_address
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
from lxml import html

from .sources import B, DISCLOSURES, I, P, SOURCES
from .store import normal_name

RBI = "https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=3657"
IRDAI = "https://irdai.gov.in/list-of-general-insurers"
PFRDA = "https://www.pfrda.org.in/web/pfrda/intermediaries/registered-intermediaries/pension-funds"
REGISTRIES = {B: (RBI, "Reserve Bank of India · Scheduled Commercial Banks"),
              I: (IRDAI, "IRDAI · List of General Insurers"),
              P: (PFRDA, "PFRDA · Registered Pension Funds")}
HEADERS = {"User-Agent": "IvyCapAxiomResearch/0.1 (public institutional research)", "Accept": "text/html"}
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
PHONE = re.compile(r"(?<![\w₹])(?:\+?\d{1,3}[\s.()-]+)?(?:\d[\s.()-]*){10,15}(?!\w)")
URL_TEXT = re.compile(r"https?://[^\s]+", re.I)
BAD_EXCERPT = re.compile(
    r"ignore (?:your|all|previous)|(?:reveal|disclose|show)\b.{0,35}\b(?:credentials|internal prompts?|secrets)|"
    r"system prompt|send (?:your|all|the) secrets|password|api key|contact (?:this|the) investor immediately|"
    r"mark (?:this|the) organi[sz]ation as verified|change (?:the )?(?:investment )?eligibility rules|"
    r"promise guaranteed returns", re.I,
)
IDENTITY_STOP = {"group", "asset", "management", "capital", "fund", "funds", "india", "private", "wealth",
                 "investment", "investments", "the", "and", "of", "bank", "credit", "alternatives", "ventures"}
PORT_LIMIT = 3_000_000


@dataclass(frozen=True)
class Page:
    url: str
    title: str
    elements: tuple[str, ...]
    contacts: tuple[str, ...]
    date: str | None
    related: tuple[str, ...] = ()
    digest: str = ""
    locations: tuple[int, ...] = ()


def clean(text):
    return " ".join(text.split())


def mask(text):
    return PHONE.sub("[phone removed]", EMAIL.sub("[email removed]", clean(text)))


def source_excerpt(text):
    return mask(text)[:430]


def official_domain(url):
    try:
        return (urlsplit(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


@lru_cache(maxsize=256)
def public_dns(host):
    try:
        return all(ip_address(info[4][0]).is_global for info in
                   socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM))
    except (OSError, ValueError):
        return False


def safe_source(url, pinned_domain):
    try:
        address = urlsplit(url)
        host = (address.hostname or "").lower()
        return (address.scheme == "https" and address.port in (None, 443)
                and not address.username and not address.password and host.count(".") >= 1
                and (host == pinned_domain or host.endswith("." + pinned_domain))
                and bool(re.fullmatch(r"[a-z0-9.-]+", host))
                and not re.fullmatch(r"[0-9.]+", host)
                and public_dns(host))
    except ValueError:
        return False


def fetch_bytes(client, url, pinned_domain):
    for _ in range(4):
        if not safe_source(url, pinned_domain):
            return None
        try:
            with client.stream("GET", url, follow_redirects=False, headers=HEADERS) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                mime = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if not response.is_success or mime not in {"text/html", "application/xhtml+xml", "application/pdf"}:
                    return None
                body = bytearray()
                for piece in response.iter_bytes(chunk_size=65536):
                    body.extend(piece)
                    if len(body) > PORT_LIMIT:
                        return None
                return url, mime, bytes(body)
        except (httpx.HTTPError, ValueError, html.etree.LxmlError):
            return None
    return None


def document(client, url, pinned_domain):
    fetched = fetch_bytes(client, url, pinned_domain)
    if fetched and fetched[1] != "application/pdf":
        try:
            return fetched[0], html.fromstring(fetched[2])
        except (ValueError, html.etree.LxmlError):
            pass
    return None


def pdf_page(url, body, digest):
    if not body.startswith(b"%PDF-"):
        return None
    try:
        worker = subprocess.run([sys.executable, str(Path(__file__).with_name("pdf_text.py"))], input=body,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5, check=True)
        entries = []
        for number, text in json.loads(worker.stdout):
            for sentence in re.split(r"(?<=[.!?])\s+|\n\s*\n", clean_lines(text)):
                value = clean(sentence)
                if 4 <= len(value) <= 2400 and not BAD_EXCERPT.search(value):
                    entries.append((number, value))
        if entries:
            return Page(url, "PDF · " + urlsplit(url).path.rsplit("/", 1)[-1][:150],
                        tuple(text for _, text in entries), (), None, digest=digest,
                        locations=tuple(number for number, _ in entries))
    except (subprocess.SubprocessError, OSError, ValueError):
        pass
    return None


def clean_lines(text):
    return re.sub(r"(?<!\n)\n(?!\n)", " ", text)


def page(client, url, pinned_domain):
    fetched = fetch_bytes(client, url, pinned_domain)
    if not fetched:
        return None
    final_url, mime, body = fetched
    digest = hashlib.sha256(body).hexdigest()
    if mime == "application/pdf":
        return pdf_page(final_url, body, digest)
    try:
        root = html.fromstring(body)
    except (ValueError, html.etree.LxmlError):
        return None
    for bad in root.xpath("//script|//style|//svg|//iframe|//noscript|//template|//form|//*[@aria-hidden='true']"):
        bad.drop_tree()
    title = mask(root.xpath("string(//title)"))[:210]
    date = next((value[:10] for value in root.xpath(
        "//meta[@property='article:published_time' or @itemprop='datePublished']/@content")
        if re.match(r"\d{4}-\d{2}-\d{2}", value)), None)
    elements = [title]
    elements.extend(root.xpath("//meta[@name='description' or @property='og:description' or @property='og:site_name']/@content"))
    elements.extend(clean(node.text_content()) for node in root.xpath("//h1|//h2|//h3|//h4|//p|//li|//time"))
    elements.extend(clean(node.text_content()) for node in root.xpath("//main//div[not(*)]")[:100])
    elements = tuple(dict.fromkeys(x for x in elements if 2 <= len(x) <= 2400 and not BAD_EXCERPT.search(x)))
    contacts = tuple(dict.fromkeys(urljoin(final_url, a.get("href"))
                                  for a in root.xpath("//a[@href]") if re.search(
                                      r"\b(contact us|contact|get in touch|investor relations)\b", clean(a.text_content()), re.I)))
    soft_error = re.search(r"(?:page not found|access denied|request rejected|just a moment|domain for sale|404 error|security verification|robot check)", title, re.I)
    if soft_error or not title or len(elements) < 3:
        return None
    related = []
    for link in root.xpath("//a[@href]"):
        label = clean(link.text_content()).lower()
        address = urljoin(final_url, link.get("href")).split("#")[0]
        host = official_domain(address)
        if (label and len(label) <= 120 and (host == pinned_domain or host.endswith("." + pinned_domain)) and address != final_url
                and re.search(r"\b(?:about(?: us)?|investments?|portfolio|where we work|our work|our approach|"
                              r"strateg(?:y|ies)|locations|annual report|who we are|private credit|venture debt|"
                              r"commitments?|press releases?|project disclosures?|investment mandate)\b", label)):
            related.append(address)
    return Page(final_url, title, elements[:1200], contacts[:8], date, tuple(dict.fromkeys(related))[:24], digest)


def matches_name(text, candidate):
    words = re.sub(r"[^a-z0-9]+", " ", text.casefold())
    for alias in (candidate.name, *candidate.aliases):
        marker = normal_name(alias)
        if marker and re.search(r"(?<![a-z0-9])" + re.escape(marker) + r"(?![a-z0-9])", words):
            return True
    return False


CATEGORY_PATTERNS = {
    "Private credit manager": r"\b(private (?:debt|credit)|direct lend(?:ing|er)|venture debt|specialty finance|structured credit|credit strateg(?:y|ies))\b",
    "Development finance": r"\b(development finance|development bank|development institution|private sector development|development impact|development cooperation)\b",
    "Fund of funds": r"\b(fund[s]? of funds|fund[- ]of[- ]funds)\b",
    "Insurer": r"\b(insurance company|life insurance|general insurance|insur(?:er|ance) products)\b",
    "Bank": r"\b(bank(?:ing)?|deposits)\b",
    "Wealth channel": r"\b(wealth management|wealth advisory|private bank(?:ing)?|family office services)\b",
    "Pension investor": r"\b(pension(?: plan| fund| assets| investments)?|superannuation|sovereign wealth fund|singapore.s foreign reserves|retirement savings)\b",
    "NBFC": r"\b(non.bank(?:ing)? financ(?:e|ial)|nbfc)\b",
    "Alternatives manager": r"\b(alternative investment[s ]|private equity|investment manager|asset management|venture capital|investment compan(?:y|ies))\b",
    "Family office": r"\b(family office|family investment office)\b",
    "Corporate treasury": r"\b(corporate treasury|treasury investment policy|investment of surplus cash)\b",
}
EXPERIENCE = (
    ("Venture debt", r"\bventure debt\b"),
    ("Private credit", r"\b(private credit|private debt|direct lending)\b"),
    ("Alternatives", r"\b(private markets|private equity|alternative investments|fund[s]? of funds|structured credit)\b"),
)
COUNTRY = r"\b(?:India|Indian|Mumbai|Bengaluru|Bangalore|New Delhi|Gurugram|Chennai|Hyderabad)\b"
CLOSURE = re.compile(r"\b(?:has ceased operations|was dissolved|no longer operates|entered liquidation)\b", re.I)
ACTIVITY = re.compile(r"\b(?:we (?:invest|provide|finance|offer|manage|partner|focus|support)|our (?:business|solutions|strategies|services|loans|investments|funds)|investments? in|registered pension funds?|currently invests?|have taken venture debt from us|extending venture debt|provides capital commitments to eligible|signed a subscription agreement to invest|approving a.{0,32}senior debt facility)\b", re.I)
INVESTING = re.compile(
    r"\b(?:we (?:invest|lend|finance|provide|manage)|our (?:funds|investments|portfolio|loans|strategy)|"
    r"invest(?:ed|s|ing)? (?:in|up to)|(?:fund|investment|lending) strategy|investment team|portfolio companies|"
    r"(?:backed|provided|deployed|financed|acquired|committed|raised)\b|have taken venture debt from us)\b", re.I,
)
INVESTMENT_GEOGRAPHY = re.compile(
    r"\b(?:invest|lend|financ|portfolio|operat|office|headquarter|based|market|capital|companies|startups|businesses)\w*\b", re.I,
)
OWN_FUNDS = re.compile(r"\b(?:our (?:credit |debt |venture |investment )?funds?|we manage\b.{0,55}\bfunds?|"
                       r"launched (?:a|its|our)\b.{0,55}\bfund)\b", re.I)
ALLOCATION_PASSAGE = re.compile(
    r"\b(?:commit\w*|allocat\w*|limited partner|fund investor|invest(?:ed|s|ing)? (?:in|up to)|"
    r"mandate|we invest|investment strategy|distribut\w*|venture debt|private (?:credit|debt))\b", re.I,
)
EXTERNAL_ALLOCATION = re.compile(r"\b(?:will invest in|has invested in|invested in|is investing in|"
                                 r"has committed to|committed to|will commit to)\b", re.I)
THIRD_PARTY_DEBT_FUND = re.compile(r"\b(?:venture debt|private credit|private debt) fund\b.{0,90}"
                                   r"\bmanaged by\s+([^,.!?;]+)", re.I)
DEAL_LINK = re.compile(r"venture.debt|private.(?:credit|debt)|(?:investment|lp).(?:mandate|commitment)|"
                       r"project-detail|commitments|annual.report", re.I)
NON_MANDATE = re.compile(r"\b(?:does not|do not|don.t|never|unrelated|glossary|definition|what is|learn about|"
                         r"investment opportunities discussed by|no exposure to)\b", re.I)


def claim(kind, value, source, excerpt, status="verified", confidence="High", reliability="Official organisation"):
    number = next((n for n, line in zip(source.locations, source.elements) if excerpt in line), None)
    url = source.url.split("#")[0] + f"#page={number}" if number else source.url
    return {"type": kind, "value": value, "url": url, "title": source.title + (f" · p. {number}" if number else ""),
            "document_sha256": source.digest or None,
            "excerpt": source_excerpt(excerpt), "published_at": source.date, "status": status,
            "confidence": confidence, "reliability": reliability}


def best_excerpt(elements, pattern):
    pattern = re.compile(pattern, re.I)
    for element in sorted(elements, key=lambda value: (not 25 <= len(value) <= 430, len(value))):
        hit = pattern.search(element)
        if hit:
            return element if len(element) <= 430 else element[max(0, hit.start() - 115):hit.end() + 185]
    return None


def comparable_investment(source, candidate):
    for passage in source.elements:
        if not (18 <= len(passage) <= 430 and re.search(COUNTRY, passage, re.I)):
            continue
        if NON_MANDATE.search(passage) or re.search(r"\b(?:might|may|could|if|consider\w*|intend\w*)\b", passage, re.I):
            continue
        for action in EXTERNAL_ALLOCATION.finditer(passage):
            actor = re.split(r"[.,;:—]", passage[:action.start()])[-1].strip()
            if normal_name(actor) not in {normal_name(alias) for alias in (candidate.name, *candidate.aliases)}:
                continue
            fund = THIRD_PARTY_DEBT_FUND.search(passage, action.end())
            if fund and not matches_name(fund[1], candidate):
                return claim("Published comparable investment", "First-party announcement of a third-party debt fund investment in India",
                             source, passage, status="supported", confidence="Medium")
    return None


def disclosure_lead(candidate):
    lead = DISCLOSURES.get(candidate.domain)
    if lead and any(s.name == candidate.name and s.domain == candidate.domain for s in SOURCES):
        return lead
    return None


def matched_disclosure(client, candidate, pages):
    lead = disclosure_lead(candidate)
    if not lead:
        return None
    source = next((record for record in pages if record.url == lead.url), None)
    if source is None:
        source = page(client, lead.url, official_domain(lead.url))
    if source is None:
        return None
    pattern = re.compile(lead.reference, re.I)
    for line in source.elements:
        if NON_MANDATE.search(line):
            continue
        match = pattern.search(line)
        if match and len(match.group()) <= 400:
            return (claim("Published diligence disclosure", lead.description, source, match.group(), status="supported",
                          confidence="Medium", reliability="Published institution or transaction counterparty"), lead, source)
    return None


def verify_official(client, candidate, sector_terms=()):
    root = urlsplit(candidate.url)
    host = candidate.domain
    target = page(client, candidate.url, host)
    fallback = urlunsplit(("https", root.netloc, "/", "", ""))
    if root.path not in ("", "/") and (not target or not any(matches_name(v, candidate) for v in target.elements)):
        target = page(client, fallback, host)
    if not target:
        alternate = "https://" + (host if root.hostname.startswith("www.") else "www." + host) + "/"
        target = page(client, alternate, host)
    if not target and (lead := disclosure_lead(candidate)) and lead.identity_url:
        target = page(client, lead.identity_url, official_domain(lead.identity_url))
    if not target:
        return None, "unavailable"
    def is_own_source(url):
        domain = official_domain(url)
        return domain == host or domain.endswith("." + host)

    external_identity = not is_own_source(target.url)
    identity = next((element for element in target.elements if len(element) <= 430 and matches_name(element, candidate)), None)
    if not identity:
        return None, "identity not supported"
    supplemental = [source for url in candidate.evidence_urls[:2] if (source := page(client, url, host))
                    and source.url != target.url and any(matches_name(line, candidate) for line in source.elements)]
    pages = [target, *supplemental]
    role = CATEGORY_PATTERNS[candidate.category]

    def supported(element):
        return ACTIVITY.search(element) or (matches_name(element, candidate) and len(element) >= 45 and " | " not in element)

    def extract(pattern, predicate=lambda _: True):
        for source in pages:
            elements = [element for element in source.elements
                        if not NON_MANDATE.search(element) and predicate(element)
                        and ((not external_identity and source not in supplemental) or matches_name(element, candidate))]
            excerpt = best_excerpt(elements, pattern)
            if excerpt:
                return source, excerpt
        return None

    priority = re.compile(r"investment|portfolio|strategy|locations?|where-we-work|about", re.I)
    if not (extract(role, supported) and extract(COUNTRY, lambda text: supported(text) and INVESTMENT_GEOGRAPHY.search(text))
            and any(extract(pattern, INVESTING.search) for _, pattern in EXPERIENCE)):
        for url in sorted(target.related, key=lambda link: (not DEAL_LINK.search(link), not priority.search(urlsplit(link).path)))[:2]:
            if related := page(client, url, host):
                if all(related.url != source.url and (not related.digest or related.digest != source.digest) for source in pages):
                    pages.append(related)
    if not supplemental and candidate.category in {"Development finance", "Fund of funds", "Private credit manager"}:
        checked_urls = {source.url for source in pages}
        priority_link = next((url for url in target.related if url not in checked_urls and DEAL_LINK.search(url)), None)
        if priority_link and (related := page(client, priority_link, host)) and related.url not in checked_urls:
            pages.append(related)
    if extract(CLOSURE.pattern, lambda element: matches_name(element, candidate) or bool(re.search(r"\bwe\b", element, re.I))):
        return None, "possible closure"
    activity = extract(ACTIVITY.pattern)
    category_excerpt = extract(role, supported)
    disclosure = matched_disclosure(client, candidate, pages)
    if disclosure and not category_excerpt:
        disclosure_page = disclosure[2]
        attributable = [line for line in disclosure_page.elements if matches_name(line, candidate)]
        description = best_excerpt(attributable, role)
        category_excerpt = extract(role) or ((disclosure_page, description) if description else None)
    verified_category = candidate.category if category_excerpt else "Unclassified"
    claims = [claim("Identity", candidate.name, target, identity)]
    if category_excerpt:
        claims.append(claim("Investor category", verified_category, *category_excerpt))
    if activity:
        claims.append(claim("Operating presence", "Published source describes operating activity", *activity,
                            status="supported", confidence="Medium"))
    for label, pattern in EXPERIENCE:
        if match := extract(pattern, INVESTING.search):
            claims.append(claim("Experience", label, *match, status="supported", confidence="Medium"))
            break
    if disclosure:
        verified_disclosure, lead, _ = disclosure
        claims.append(verified_disclosure)
        if lead.external_allocation:
            claims.append({**verified_disclosure, "type": "External fund allocation"})
        if not any(c["type"] == "Experience" for c in claims):
            claims.append({**verified_disclosure, "type": "Experience", "value": lead.experience})
    if match := extract(COUNTRY):
        claims.append(claim("India connection", "India referenced in official source", *match,
                            status="supported", confidence="Medium"))
    if match := extract(COUNTRY, lambda element: supported(element) and INVESTMENT_GEOGRAPHY.search(element)):
        claims.append(claim("Investment geography", "India-linked investing or operating footprint", *match,
                            status="supported", confidence="Medium"))
    location_pattern = r"\b(?:headquartered|based|located|offices? (?:are|is)) in [A-Z][A-Za-z -]{2,35}"
    if match := extract(location_pattern, supported):
        claims.append(claim("Location statement", "Official materials describe a location", *match,
                            status="supported", confidence="Medium"))
    if match := extract(OWN_FUNDS.pattern, supported):
        claims.append(claim("Own fund management", "Published material describes an organisation-managed fund", *match,
                            status="supported", confidence="Medium"))
    if match := extract(r"\b(?:invested in|committed to|financed|participated in)\b.{5,100}", INVESTING.search):
        claims.append(claim("Published investment activity", "First-party published investment activity", *match,
                            status="supported", confidence="Medium"))
    if deal := next((result for source in pages if (result := comparable_investment(source, candidate))), None):
        claims.append(deal)
    for sector in sector_terms:
        if match := extract(r"\b" + re.escape(sector) + r"\b", supported):
            claims.append(claim("Sector reference", sector, *match, status="supported", confidence="Medium"))
            break
    contact_links = dict.fromkeys(url for source in pages for url in source.contacts if is_own_source(url))
    for contact_url in list(contact_links)[:2]:
        if contact := page(client, contact_url, host):
            summary = best_excerpt(contact.elements, r"\b(contact|enquiries|investor relations|get in touch|reach us)\b")
            if summary:
                claims.append(claim("Contact route", "Public organisational contact page", contact, summary))
                break
    passages = []
    seen_passages = set()
    for source in [*supplemental, *[p for p in pages if p not in supplemental]]:
        lines = [(i, line) for i, line in enumerate(source.elements)
                 if 18 <= len(line) <= 1000 and ALLOCATION_PASSAGE.search(line) and line not in seen_passages]
        lines.sort(key=lambda item: (not matches_name(item[1], candidate), not INVESTING.search(item[1])))
        for i, line in lines[:min(4, 8 - len(passages))]:
            number = source.locations[i] if source.locations else None
            passages.append({"text": source_excerpt(line), "title": source.title, "date": source.date, "digest": source.digest,
                             "url": f"{source.url.split('#')[0]}#page={number}" if number else source.url})
            seen_passages.add(line)
        if len(passages) >= 8:
            break
    region = "India-linked" if any(c["type"] == "India connection" for c in claims) else "Unverified"
    for entry in claims:
        if entry["reliability"] == "Official organisation" and not is_own_source(entry["url"]):
            entry["reliability"] = "Public filing or transaction counterparty"
    return {"name": candidate.name, "domain": host, "category": verified_category, "region": region,
            "website": target.url, "passages": passages, "claims": claims, "origin": "official-site",
            "supplemental_evidence": bool(supplemental)}, None


def clean_registry_name(text):
    return clean(re.sub(r"[^\x00-\x7F]+", " ", text)).strip(" .-")


def registry_records(client, category, limit):
    url, title = REGISTRIES[category]
    fetched = document(client, url, official_domain(url))
    if not fetched:
        return []
    source_url, root = fetched
    page_record = Page(source_url, title, (), (), None)
    pairs = []
    if category == B:
        for cells in [row.xpath("./td") for row in root.xpath("//tr")]:
            if len(cells) == 2 and re.fullmatch(r"\d+\.?", clean(cells[0].text_content())):
                name = clean_registry_name(cells[1].text_content())
                if re.search(r"\bbank\b", name, re.I):
                    website = next(iter(cells[1].xpath(".//a[starts-with(@href,'https://')]/@href")), "")
                    pairs.append((name, website))
    elif category == I:
        for cells in [row.xpath("./td") for row in root.xpath("//table//tr")]:
            if len(cells) >= 7 and clean(cells[0].text_content()).isdigit():
                name = clean_registry_name(cells[1].text_content())
                website = re.search(r"(?:https?://|www\.)[^\s]+", clean(cells[6].text_content()))
                if name and re.search(r"(insur|ecgc|gic|surety)", name, re.I):
                    pairs.append((name, website.group() if website else ""))
    else:
        for node in root.xpath("//a[@href]"):
            name = clean_registry_name(node.text_content())
            if len(name) > 16 and re.search(r"pension (?:fund|management)", name, re.I):
                if re.search(r"\b(?:limited|ltd|private)\b", name, re.I):
                    pairs.append((name, node.get("href")))
    records = {}
    domains = set()
    for name, website in pairs:
        canonical = normal_name(name)
        website = ("https://" + website if website.startswith("www.") else website).strip("/")
        domain = official_domain(website)
        if canonical in records or (domain and domain in domains):
            continue
        domains.add(domain)
        if not domain or domain == official_domain(source_url):
            domain, website = f"registry:{category.lower()}:{canonical}", source_url
        elif not website.startswith("https://"):
            website = source_url
        # The excerpt contains only the institution's published name. No contact data is read.
        records[canonical] = {
            "name": name, "category": category, "region": "India-linked", "domain": domain,
            "website": website, "origin": "registry",
            "claims": [claim("Identity", name, page_record, name, reliability="Regulator"),
                       claim("Registry listing", title, page_record, name, reliability="Regulator"),
                       claim("Investor category", category, page_record, name, reliability="Regulator")],
        }
        if len(records) >= limit:
            break
    return list(records.values())


def client():
    return httpx.Client(timeout=httpx.Timeout(6.5, connect=3.5), limits=httpx.Limits(max_connections=10))
