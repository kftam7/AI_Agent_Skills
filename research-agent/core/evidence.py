"""Evidence helpers: source tiers, claim extraction, tool-result harvesting."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://[^\s\)\]\>\"']+")
_NUMBER_RE = re.compile(
    r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*(?:%|million|billion|tU|lbs?|MW|GW)?",
    re.I,
)

# Host fragments → evidence tier (why this beats a naked chat answer)
_PRIMARY_HOSTS = (
    "cameco.com",
    "kazatomprom.kz",
    "oklo.com",
    "nuscalepower.com",
    "sec.gov",
    "nrc.gov",
    "energy.gov",
    "eia.gov",
    "world-nuclear.org",
    "world-nuclear-news.org",
    "iaea.org",
    "oecd-nea.org",
    "congress.gov",
    "nexgenenergy.ca",
    "sedar",
    "edgar",
)
_ENCYCLOPEDIA_HOSTS = ("wikipedia.org", "wikidata.org", "britannica.com")
_SECONDARY_HOSTS = (
    "reuters.com",
    "bloomberg.com",
    "ft.com",
    "wsj.com",
    "yahoo.com",
    "powermag.com",
    "neimagazine.com",
    "oilprice.com",
    "fool.com",
    "ans.org",
    "energycentral.com",
    "investing.com",
    "investingnews.com",
    "wise-uranium.org",
    "nucnet.org",
    "utilitydive.com",
    "datacenterdynamics.com",
    "mining.com",
    "canadianminingreport.com",
    "sprott.com",
    "cnbc.com",
)


@dataclass
class SourceRecord:
    url: str
    title: str
    snippet: str
    tier: str  # primary | secondary | encyclopedia | unknown
    via_tool: bool


@dataclass
class ClaimRecord:
    text: str
    status: str  # supported | unverified | contested
    reason: str
    related_urls: list[str]


def classify_url(url: str) -> str:
    """Assign an evidence tier from the URL host."""
    host = (urlparse(url).netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    for frag in _PRIMARY_HOSTS:
        if frag in host:
            return "primary"
    for frag in _ENCYCLOPEDIA_HOSTS:
        if frag in host:
            return "encyclopedia"
    for frag in _SECONDARY_HOSTS:
        if frag in host:
            return "secondary"
    return "unknown"


def harvest_sources_from_tool_payload(raw: str) -> list[SourceRecord]:
    """Pull title/url/snippet rows out of a web_search JSON string."""
    out: list[SourceRecord] = []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        for url in URL_RE.findall(raw or ""):
            out.append(
                SourceRecord(
                    url=url.rstrip(".,;"),
                    title="",
                    snippet="",
                    tier=classify_url(url),
                    via_tool=True,
                )
            )
        return out

    if not isinstance(data, dict):
        return out
    for item in data.get("results") or []:
        if not isinstance(item, dict):
            continue
        url = (item.get("url") or "").strip()
        if not url:
            continue
        out.append(
            SourceRecord(
                url=url,
                title=(item.get("title") or "").strip(),
                snippet=(item.get("snippet") or "").strip()[:500],
                tier=classify_url(url),
                via_tool=True,
            )
        )
    return out


def merge_sources(*groups: list[SourceRecord]) -> list[SourceRecord]:
    """Deduplicate sources by URL, preferring richer records."""
    by_url: dict[str, SourceRecord] = {}
    for group in groups:
        for src in group:
            key = src.url.rstrip("/")
            prev = by_url.get(key)
            if prev is None:
                by_url[key] = src
                continue
            # Prefer tool-backed + longer snippet
            if (src.via_tool and not prev.via_tool) or (
                len(src.snippet) > len(prev.snippet)
            ):
                by_url[key] = src
    return list(by_url.values())


_STOPWORDS = {
    "that",
    "this",
    "with",
    "from",
    "have",
    "been",
    "were",
    "will",
    "about",
    "their",
    "which",
    "while",
    "million",
    "billion",
    "roughly",
    "reported",
    "according",
    "https",
    "http",
    "www",
    "note",
    "these",
    "figures",
    "come",
    "secondary",
    "press",
    "treat",
    "indicative",
    "company",
    "companies",
}


def _clean_bullet(text: str) -> str:
    """Strip list markers and wrapping bold without eating claim words."""
    s = text.strip()
    if s.startswith(("-", "*", "•")):
        s = re.sub(r"^[-*•]\s+", "", s)
    s = re.sub(r"^\d+\.\s+", "", s)
    # Unwrap **bold section labels** but keep inner text
    if s.startswith("**") and s.endswith("**") and s.count("**") == 2:
        s = s[2:-2].strip()
    return s.strip()


def _is_section_label(text: str) -> bool:
    """Skip short bold headings that are not evidence-bearing claims."""
    s = text.strip().rstrip("*").strip()
    if len(s) < 24:
        return True
    if len(s) < 80 and not _NUMBER_RE.search(s) and s.endswith("."):
        # e.g. "Mine supply is being deliberately constrained."
        words = s.split()
        if len(words) <= 10:
            return True
    return False


def extract_claim_candidates(findings_md: str) -> list[str]:
    """Pull bullet-like lines from the Key Findings section."""
    claims: list[str] = []
    for line in (findings_md or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(("-", "*", "•")) or re.match(r"^\d+\.\s+", s):
            cleaned = _clean_bullet(s)
            if cleaned and not _is_section_label(cleaned):
                claims.append(cleaned)
    if not claims:
        for para in re.split(r"\n\n+", findings_md or ""):
            para = para.strip()
            if para and _NUMBER_RE.search(para) and len(para) < 400:
                claims.append(para)
    return claims[:20]


def score_claim(text: str, sources: list[SourceRecord]) -> ClaimRecord:
    """
    Heuristic support score — conservative on purpose.

    Prefer URLs the model already cited in the claim; otherwise require
    number overlap or strong title/snippet overlap with distinctive tokens.
    """
    cited_urls = [u.rstrip(".,;") for u in URL_RE.findall(text or "")]
    related: list[str] = list(dict.fromkeys(cited_urls))

    if "unverified" in text.lower() or "could not verify" in text.lower():
        return ClaimRecord(
            text=text,
            status="unverified",
            reason="Model flagged uncertainty in the claim text",
            related_urls=related[:5],
        )

    # If the claim already cites URLs, treat those as the evidence links
    if cited_urls:
        tiers = {classify_url(u) for u in cited_urls}
        if "primary" in tiers:
            status, reason = "supported", "Claim cites primary URL(s)"
        elif "secondary" in tiers:
            status, reason = "supported", "Claim cites secondary URL(s)"
        elif tiers == {"encyclopedia"}:
            status, reason = (
                "unverified",
                "Claim cites encyclopedia only — not enough for quantitative support",
            )
        else:
            status, reason = (
                "supported",
                "Claim cites source URL(s); tier mostly unknown — spot-check",
            )
        return ClaimRecord(
            text=text, status=status, reason=reason, related_urls=related[:5]
        )

    tokens = {
        t.lower()
        for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{3,}", text)
        if t.lower() not in _STOPWORDS
    }
    # Prefer distinctive tokens (entities / uncommon words)
    distinctive = {t for t in tokens if len(t) >= 5}
    numbers = {
        m.group(0).replace(",", "").lower() for m in _NUMBER_RE.finditer(text)
    }

    scored: list[tuple[int, SourceRecord]] = []
    for src in sources:
        blob = f"{src.title} {src.snippet}".lower().replace(",", "")
        if not blob.strip():
            continue
        number_hits = sum(1 for n in numbers if n in blob)
        dist_hits = sum(1 for t in distinctive if t in blob)
        # Require either a shared number or several distinctive tokens
        if number_hits == 0 and dist_hits < 3:
            continue
        score = dist_hits + number_hits * 3
        scored.append((score, src))

    scored.sort(key=lambda x: x[0], reverse=True)
    related = list(dict.fromkeys([s.url for _, s in scored[:5]]))
    best_tier = scored[0][1].tier if scored else "unknown"
    best_hits = scored[0][0] if scored else 0

    if best_hits >= 5 and related and best_tier in {"primary", "secondary"}:
        status, reason = "supported", f"Overlaps {best_tier} tool source snippet/title"
    elif best_hits >= 4 and related and numbers:
        status, reason = (
            "supported",
            f"Number + token overlap with tool source ({best_tier})",
        )
    elif numbers and not related:
        status, reason = (
            "unverified",
            "Contains quantitative detail without matching tool snippet",
        )
    else:
        status, reason = (
            "unverified",
            "No strong overlap with harvested tool evidence",
        )

    return ClaimRecord(
        text=text,
        status=status,
        reason=reason,
        related_urls=related[:5],
    )


def sources_to_dicts(sources: list[SourceRecord]) -> list[dict[str, Any]]:
    return [asdict(s) for s in sources]


def claims_to_dicts(claims: list[ClaimRecord]) -> list[dict[str, Any]]:
    return [asdict(c) for c in claims]


def format_evidence_appendix(
    sources: list[SourceRecord],
    claims: list[ClaimRecord],
) -> str:
    """Markdown sections that chatbots don't emit by default."""
    tier_counts = {"primary": 0, "secondary": 0, "encyclopedia": 0, "unknown": 0}
    for s in sources:
        tier_counts[s.tier] = tier_counts.get(s.tier, 0) + 1

    lines = [
        "## Evidence Board",
        "",
        f"- Sources harvested from tools: **{len(sources)}** "
        f"(primary={tier_counts['primary']}, secondary={tier_counts['secondary']}, "
        f"encyclopedia={tier_counts['encyclopedia']}, unknown={tier_counts['unknown']})",
        f"- Claims scored: **{len(claims)}** "
        f"(supported={sum(1 for c in claims if c.status == 'supported')}, "
        f"unverified={sum(1 for c in claims if c.status == 'unverified')})",
        "",
        "### Claim ledger",
        "",
    ]
    if not claims:
        lines.append("- No extractable claims.")
    for i, claim in enumerate(claims, 1):
        badge = claim.status.upper()
        lines.append(f"{i}. **[{badge}]** {claim.text}")
        lines.append(f"   - {claim.reason}")
        if claim.related_urls:
            lines.append(f"   - Evidence: {', '.join(claim.related_urls)}")
    lines.extend(["", "### Source tiers", ""])
    if not sources:
        lines.append("- No tool sources harvested.")
    for src in sources:
        title = src.title or src.url
        lines.append(f"- **{src.tier}** — [{title}]({src.url})")
    lines.append("")
    return "\n".join(lines)
