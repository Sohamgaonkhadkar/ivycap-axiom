from io import BytesIO
import httpx
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

from backend.axiom import claim_review, evidence


def test_pdf_claim_cites_physical_page(monkeypatch):
    writer = PdfWriter()
    writer.add_blank_page(300, 300)
    page = writer.add_blank_page(300, 300)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 100 Td (Example Pension committed to the Blue Fund.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    raw = BytesIO()
    writer.write(raw)
    monkeypatch.setattr(evidence, "public_dns", lambda _: True)
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(
            200, headers={"Content-Type": "application/pdf"}, content=raw.getvalue()))) as http:
        source = evidence.page(http, "https://fund.example/report.pdf", "fund.example")
    claim = evidence.claim("Historical LP commitment", "Example", source, source.elements[0])
    assert claim["url"].endswith("#page=2")
    assert len(claim["document_sha256"]) == 64
    assert evidence.pdf_page("bad", b"%PDF-corrupt", "x") is None


def test_independent_review_drops_fabricated_quote_and_retains_conflict():
    line = "Example Pension committed to Blue Fund in 2020."
    record = {"name": "Example Pension", "passages": [{"text": line, "title": "Report", "digest": "x",
              "url": "https://fund.example/report.pdf#page=2", "date": None}]}
    class Fixture:
        def generate(self, instruction, data, schema):
            if schema is claim_review.Extraction:
                return schema(observations=[{"passage": 0, "quote": quote, "category": "Historical LP commitment"}
                                            for quote in (line, "Made up evidence of a billion dollar cheque.")])
            assert len(data["items"]) == 1
            return schema(verdicts=[{"item": 0, "decision": "conflicting"}])
    claims = claim_review.enrich(record, Fixture())
    assert [(c["status"], c["excerpt"]) for c in claims] == [("conflicting", line)]


def test_mandate_conflict_requires_explicit_restriction():
    deal = "Example Institution will invest in a venture debt fund managed by another organisation."
    restriction = "Example Institution invests only in listed European equities."
    passages = [{"text": line, "title": "Official policy", "digest": "x",
                 "url": "https://example.org/policy", "date": None} for line in (deal, restriction)]

    class Fixture:
        def generate(self, instruction, data, schema):
            if schema is claim_review.Extraction:
                return schema(observations=[{"passage": i, "quote": line, "category": "Mandate conflict"}
                                            for i, line in enumerate((deal, restriction))])
            assert [(item["item"], item["quote"]) for item in data["items"]] == [(0, restriction)]
            return schema(verdicts=[{"item": 0, "decision": "supported"}])

    claims = claim_review.enrich({"name": "Example Institution", "passages": passages}, Fixture())
    assert [(claim["type"], claim["excerpt"]) for claim in claims] == [("Mandate conflict", restriction)]


def test_first_party_comparable_investment_supports_diligence_only():
    from backend.axiom import research
    from backend.axiom.sources import Candidate, D

    candidate = Candidate("Example Institution", D, "Global", "https://example.org", ("EI",))
    lines = (
        "Example Institution may invest in an Indian venture debt fund managed by Example Manager.",
        "Example Manager invested in an Indian venture debt fund managed by Example Institution.",
        "Example Institution will invest in an Indian venture debt fund managed by Example Manager.",
    )
    source = evidence.Page(url=candidate.url, title="Release", elements=lines, contacts=(),
                           date="2025-02-12", digest="fixture")
    claim = evidence.comparable_investment(source, candidate)
    assert claim["excerpt"] == lines[-1]
    investor = {"name": candidate.name, "category": D, "claims": [claim] + [
        evidence.claim(kind, value, source, lines[-1]) for kind, value in [
            ("Investor category", D), ("Operating presence", "Official operating evidence"), ("Experience", "Venture debt")]]}
    parsed = {**research.interpret(research.DEFAULT_BRIEF, 25), "interpretation_mode": "Live model · fixture"}
    result = research.score(investor, parsed)
    assert result["strategy"]["public_evidence_fit"]
    assert result["strategy"]["eligibility_review_required"]
    assert result["strategy"]["commitment_capacity"] == "Unknown"
    assert not research.score(investor, {**parsed, "sectors": ["Healthcare"]})["strategy"]["public_evidence_fit"]


def test_ticket_policy_distinguishes_current_lp_range_and_historical_activity():
    from backend.axiom import research
    quote = "Our typical LP commitment to an external fund is INR 20–40 crore."
    claim = {"type": "Historical LP commitment", "excerpt": quote,"status":"supported"}
    record = {"claims":[claim]}
    assert research.ticket_policy(record,25) == "Unknown"
    claim["type"] = "Published LP ticket policy"
    assert research.ticket_policy(record,25) == "Published range reaches threshold"
    assert research.ticket_policy(record,50) == "Published range below threshold"
    record["claims"].append(dict(claim, excerpt=quote.replace("40","60")))
    assert research.ticket_policy(record,50) == "Conflicting published ranges"


def test_counterparty_disclosure_needs_attributed_evidence_and_does_not_confirm_eligibility(monkeypatch):
    from backend.axiom import research, sources

    candidate = next(item for item in sources.SOURCES if item.name == "Blue Earth Capital")
    release = sources.DISCLOSURES[candidate.domain]
    quote = ("NAIIF has raised and deployed INR 7 billion, including greenshoe option. Key global impact "
             "investors like Blue Earth Capital, Anthos Fund & Asset Management and Calvert Impact Capital "
             "had participated in the first close")
    source = evidence.Page(release.url, "First close announcement", (quote,), (), None, digest="fixture")
    monkeypatch.setattr(evidence, "page", lambda client, url, domain: None)
    assert evidence.matched_disclosure(None, candidate, []) is None
    monkeypatch.setattr(evidence, "page", lambda client, url, domain: source)
    claim, lead, _ = evidence.matched_disclosure(None, candidate, [])
    assert claim["excerpt"] == quote and claim["url"] == release.url
    assert lead.external_allocation
    assert evidence.matched_disclosure(None, sources.Candidate("Other firm", sources.C, "Global", candidate.url), []) is None
    record = {"category": sources.C, "claims": [claim, {**claim, "type": "External fund allocation"}] + [
        evidence.claim(kind, value, source, quote) for kind, value in (
            ("Investor category", sources.C), ("Operating presence", "Official profile"), ("Experience", "Private credit"),
        )]}
    parsed = {**research.interpret(research.DEFAULT_BRIEF, 25), "interpretation_mode": "Live model · fixture"}
    strategy = research.score(record, parsed)["strategy"]
    assert strategy["prospect_type"] == "Direct prospect"
    assert strategy["public_evidence_fit"] and strategy["eligibility_review_required"]
    assert strategy["commitment_capacity"] == "Unknown"
    assert not research.score(record, {**parsed, "sectors": ["Healthcare"]})["strategy"]["public_evidence_fit"]


def test_first_party_credit_activity_only_qualifies_competing_manager_diligence():
    from backend.axiom import research
    from backend.axiom.sources import C, D

    source = evidence.Page("https://example.org", "Investment strategy", (), (), None, digest="fixture")
    quote = "Example Capital offers venture debt to VC-backed startups in India."
    claims = [evidence.claim(kind, value, source, quote, status="supported") for kind, value in (
        ("Investor category", C), ("Operating presence", "Official operating evidence"), ("Experience", "Venture debt"),
    )]
    parsed = {**research.interpret(research.DEFAULT_BRIEF, 25), "interpretation_mode": "Live model · fixture"}
    record = {"category": C, "claims": claims}
    result = research.score(record, parsed)["strategy"]
    assert result["public_evidence_fit"] and result["eligibility_review_required"]
    assert result["prospect_type"] == "Potential competing manager" and result["commitment_capacity"] == "Unknown"
    assert not research.score({**record, "category": D}, parsed)["strategy"]["public_evidence_fit"]
    assert not research.score(record, {**parsed, "sectors": ["Healthcare"]})["strategy"]["public_evidence_fit"]
