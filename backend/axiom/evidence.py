"""Bounded public-source acquisition and conservative, extractive verification."""
from dataclasses import dataclass
from functools import lru_cache
from ipaddress import ip_address
import re
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
from lxml import html

from .sources import B, I, P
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
BAD_EXCERPT = re.compile(r"ignore (?:your|all|previous)|system prompt|send (?:your|all|the) secrets|password|api key", re.I)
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


def document(client, url, pinned_domain):
    for _ in range(4):
        if not safe_source(url, pinned_domain):
            return None
        try:
            with client.stream("GET", url, follow_redirects=False, headers=HEADERS) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                if not response.is_success or "html" not in response.headers.get("content-type", "").lower():
                    return None
                body = bytearray()
                for piece in response.iter_bytes(chunk_size=65536):
                    body.extend(piece)
                    if len(body) > PORT_LIMIT:
                        return None
                return url, html.fromstring(bytes(body))
        except (httpx.HTTPError, ValueError, html.etree.LxmlError):
            return None
    return None


def page(client, url, pinned_domain):
    fetched = document(client, url, pinned_domain)
    if not fetched:
        return None
    final_url, root = fetched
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
    return Page(final_url, title, elements[:1200], contacts[:8], date)


def matches_name(text, candidate):
    words = re.sub(r"[^a-z0-9]+", " ", text.casefold())
    for alias in (candidate.name, *candidate.aliases):
        marker = normal_name(alias)
        if marker and re.search(r"(?<![a-z0-9])" + re.escape(marker) + r"(?![a-z0-9])", words):
            return True
    return False


CATEGORY_PATTERNS = {
    "Private credit manager": r"\b(private (?:debt|credit)|direct lend(?:ing|er)|venture debt|specialty finance|structured credit|credit strateg(?:y|ies))\b",
    "Development finance": r"\b(development finance|development bank|development institution|private sector development|development impact)\b",
    "Fund of funds": r"\b(fund[s]? of funds|fund[- ]of[- ]funds)\b",
    "Insurer": r"\b(insurance company|life insurance|general insurance|insur(?:er|ance) products)\b",
    "Bank": r"\b(bank(?:ing)?|deposits)\b",
    "Wealth channel": r"\b(wealth management|wealth advisory|private bank(?:ing)?|family office services)\b",
    "Pension investor": r"\b(pension(?: plan| fund| assets| investments)?|superannuation|sovereign wealth fund|singapore.s foreign reserves|retirement savings)\b",
    "NBFC": r"\b(non.bank(?:ing)? financ(?:e|ial)|nbfc)\b",
    "Alternatives manager": r"\b(alternative investment[s ]|private equity|investment manager|asset management|venture capital|investment compan(?:y|ies))\b",
    "Family office": r"\b(family office|family investment office)\b",
}
EXPERIENCE = (
    ("Venture debt", r"\bventure debt\b"),
    ("Private credit", r"\b(private credit|private debt|direct lending)\b"),
    ("Alternatives", r"\b(private markets|private equity|alternative investments|fund[s]? of funds|structured credit)\b"),
)
COUNTRY = r"\b(?:India|Indian|Mumbai|Bengaluru|Bangalore|New Delhi|Gurugram|Chennai|Hyderabad)\b"
CLOSURE = re.compile(r"\b(?:has ceased operations|was dissolved|no longer operates|entered liquidation)\b", re.I)
ACTIVITY = re.compile(r"\b(?:we (?:invest|provide|finance|offer|manage|partner|focus|support)|our (?:business|solutions|strategies|services|loans|investments|funds)|investments? in|registered pension funds?|currently invests?|have taken venture debt from us|extending venture debt)\b", re.I)


def claim(kind, value, source, excerpt, status="verified", confidence="High", reliability="Official organisation"):
    return {"type": kind, "value": value, "url": source.url, "title": source.title,
            "excerpt": source_excerpt(excerpt), "published_at": source.date, "status": status,
            "confidence": confidence, "reliability": reliability}


def best_excerpt(elements, pattern):
    pattern = re.compile(pattern, re.I)
    for element in sorted(elements, key=lambda value: (not 25 <= len(value) <= 430, len(value))):
        hit = pattern.search(element)
        if hit:
            return element if len(element) <= 430 else element[max(0, hit.start() - 115):hit.end() + 185]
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
    if not target:
        return None, "unavailable"
    identity = next((element for element in target.elements if len(element) <= 430 and matches_name(element, candidate)), None)
    if not identity:
        return None, "identity not supported"
    if best_excerpt(target.elements, CLOSURE.pattern):
        return None, "possible closure"
    evidence_elements = [element for element in target.elements if not re.match(r"\s*(?:ask|learn) about\b", element, re.I)]
    activity = best_excerpt(evidence_elements, ACTIVITY.pattern)
    category_pattern = CATEGORY_PATTERNS[candidate.category]
    category_excerpt = activity if activity and re.search(category_pattern, activity, re.I) else best_excerpt(evidence_elements, category_pattern)
    verified_category = candidate.category if category_excerpt else "Unclassified"
    claims = [claim("Identity", candidate.name, target, identity)]
    if category_excerpt:
        claims.append(claim("Investor category", verified_category, target, category_excerpt))
    if activity:
        claims.append(claim("Operating presence", "Live official page describes operations", target, activity,
                            status="supported", confidence="Medium"))
    for label, pattern in EXPERIENCE:
        match = activity if activity and re.search(pattern, activity, re.I) else best_excerpt(evidence_elements, pattern)
        if match:
            claims.append(claim("Experience", label, target, match, status="supported", confidence="Medium"))
            break
    if match := best_excerpt(target.elements, COUNTRY):
        claims.append(claim("India connection", "India referenced in official source", target, match,
                            status="supported", confidence="Medium"))
    for sector in sector_terms:
        if match := best_excerpt(target.elements, r"\b" + re.escape(sector) + r"\b"):
            claims.append(claim("Sector reference", sector, target, match, status="supported", confidence="Medium"))
            break
    for contact_url in target.contacts[:2]:
        if contact := page(client, contact_url, host):
            summary = best_excerpt(contact.elements, r"\b(contact|enquiries|investor relations|get in touch|reach us)\b")
            if summary:
                claims.append(claim("Contact route", "Public organisational contact page", contact, summary))
                break
    region = "India-linked" if any(c["type"] == "India connection" for c in claims) else "Unverified"
    return {"name": candidate.name, "domain": host, "category": verified_category, "region": region,
            "website": target.url, "claims": claims, "origin": "official-site"}, None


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
                    pairs.append((name, ""))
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
