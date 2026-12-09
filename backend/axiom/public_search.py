"""Public entity leads from MediaWiki search and Wikidata official-website statements."""
import re
import httpx

from . import evidence
from .sources import Candidate

HEADERS = {"User-Agent": "IvyCapAxiom/1.0 (https://github.com/Sohamgaonkhadkar/ivycap-axiom; public investor research)"}


def wikimedia(parsed):
    results = {}
    attempts = successes = 0
    with httpx.Client(timeout=8, headers=HEADERS) as client:
        for query, category in zip(parsed["queries"][:2], parsed["categories"], strict=False):
            try:
                attempts += 1
                response = client.get("https://en.wikipedia.org/w/api.php", params={
                    "action": "query", "generator": "search", "gsrsearch": query[:240], "gsrlimit": 8,
                    "prop": "pageprops", "ppprop": "wikibase_item", "format": "json"})
                response.raise_for_status()
                successes += 1
                entities = {page.get("pageprops", {}).get("wikibase_item", ""): page["title"]
                            for page in response.json().get("query", {}).get("pages", {}).values()}
                ids = [qid for qid in entities if re.fullmatch(r"Q\d+", qid)]
                if not ids:
                    continue
                # Only validated IDs enter this fixed, read-only query.
                values = " ".join("wd:" + qid for qid in ids)
                sparql = (
                    "SELECT ?entity ?site WHERE { VALUES ?entity { " + values + " } "
                    "?entity wdt:P856 ?site . "
                    "FILTER NOT EXISTS { ?entity wdt:P31 wd:Q5 } "
                    "FILTER NOT EXISTS { ?entity wdt:P31 wd:Q6256 } } LIMIT 24"
                )
                attempts += 1
                response = client.get("https://query.wikidata.org/sparql", params={"query": sparql, "format": "json"},
                                      timeout=15)
                response.raise_for_status()
                successes += 1
                for entry in response.json()["results"]["bindings"]:
                    qid = entry["entity"]["value"].rsplit("/", 1)[-1]
                    if qid not in entities:
                        continue
                    url = re.sub(r"^http://", "https://", entry["site"]["value"])
                    domain = evidence.official_domain(url)
                    if domain and evidence.safe_source(url, domain):
                        results.setdefault(domain, Candidate(entities[qid], category, parsed["scope"], url))
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                continue
    return results, attempts, successes
