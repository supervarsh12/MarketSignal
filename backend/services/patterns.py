"""Competitor DNA and behavioral pattern recognition.

Builds behavioral profiles from historical evidence retained in Hindsight.
Examples: aggressive pricing, enterprise-focused expansion, AI-first product
strategy, frequent feature releases, marketing-driven growth.

These are hypotheses derived from recalled evidence, not verdicts.
"""
from __future__ import annotations

import re
from collections import Counter


# Keyword hints used to classify events into DNA traits. These are simple signals
# that the analyst reviews; Hindsight recall supplies the actual evidence.
TRAIT_KEYWORDS = {
    "Aggressive pricing": ["cut", "price", "discount", "bundle", "cheaper", "reduced", "add-on", "tier"],
    "AI-first product strategy": ["AI", "AI assistant", "machine learning", "inference", "generative", "AI-powered"],
    "Frequent feature releases": ["released", "added", "beta", "feature", "launch", "introduced"],
    "Enterprise-focused expansion": ["enterprise", "regulated", "compliance", "data residency", "security", "SOC", "federal", "government"],
    "Marketing-driven growth": ["campaign", "promoted", "case study", "webinar", "expo", "benchmark", "advertised"],
    "Hiring surge": ["hired", "roles", "recruited", "engineers", "team", "opened"],
    "Partnership-led growth": ["partnership", "integration", "pilot", "reseller", "marketplace", "alliance", "integrated"],
}

DNA_LABELS = list(TRAIT_KEYWORDS.keys())


def _count_trait(detail: str) -> dict[str, int]:
    text = (detail or "").lower()
    return {trait: sum(1 for kw in kws if re.search(r"\b" + re.escape(kw.lower()) + r"\b", text)) for trait, kws in TRAIT_KEYWORDS.items()}


def build_dna(events: list[dict]) -> dict:
    """Summarize a competitor's historical events into a behavioral DNA profile.

    `events` is a list of dicts with keys company, date, category, detail, id.
    Returns per-competent trait scores and a dominant-trait label.
    """
    by_company: dict[str, list[dict]] = {}
    for e in events:
        by_company.setdefault(e.get("company", "Unknown"), []).append(e)

    profiles = {}
    for company, evs in by_company.items():
        totals = Counter()
        cat_counts = Counter()
        for e in evs:
            for trait, n in _count_trait(e.get("detail", "")).items():
                if n:
                    totals[trait] += n
            cat_counts[e.get("category", "other")] += 1
        dominant = totals.most_common(1)
        profiles[company] = {
            "event_count": len(evs),
            "trait_scores": dict(totals),
            "category_counts": dict(cat_counts),
            "dominant_trait": dominant[0][0] if dominant else "No clear signal",
        }
    return {
        "profiles": profiles,
        "note": "DNA scores are keyword signals over synthetic demonstration data; "
                "treat as directional hypotheses, not verified behavior.",
    }


def detect_connected_patterns(events: list[dict]) -> list[dict]:
    """Identify deliberately connected sequences in the dataset.

    Returns human-readable pattern descriptions with the event IDs that support
    them. These are the patterns the agent can surface through memory.
    """
    by_id = {e.get("id"): e for e in events}
    patterns = []

    # Helper to find events by company + keyword substring in detail.
    def find(company, *keywords):
        out = []
        for e in events:
            if e.get("company") != company:
                continue
            d = (e.get("detail") or "").lower()
            if all(k.lower() in d for k in keywords):
                out.append(e)
        return out

    # Nimbus: AI hiring -> inference/infra -> AI beta -> AI launch -> price cut -> AI add-on.
    nimbus_ai_hiring = find("Nimbus", "AI engineers") or find("Nimbus", "inference optimization")
    nimbus_infra = find("Nimbus", "GPU-backed", "inference infrastructure")
    nimbus_launch = find("Nimbus", "AI action suggestions") or find("Nimbus", "AI assistant to all")
    nimbus_price_cut = find("Nimbus", "Cut Pro monthly price")

    if nimbus_ai_hiring and nimbus_infra and nimbus_launch:
        patterns.append({
            "name": "Nimbus AI launch precursor",
            "description": (
                "Nimbus advertised AI engineering roles, provisioned GPU-backed "
                "inference infrastructure, then shipped AI features — a classic "
                "pre-launch sequence."
            ),
            "confidence": "Directional (synthetic data)",
            "supporting_event_ids": [e["id"] for e in nimbus_ai_hiring + nimbus_infra + nimbus_launch],
        })

    # Compare pricing action without attributing one company's motives to another.
    orbit_offers = find("OrbitDesk", "seat bundle") + find("OrbitDesk", "AI reply package")
    if nimbus_price_cut and orbit_offers:
        ordered = sorted(nimbus_price_cut + orbit_offers, key=lambda e: e["date"])
        patterns.append({
            "name": "SMB pricing and packaging",
            "description": " ".join(f"{e['date']} · {e['company']} — {e['detail']}" for e in ordered)
                           + " These events do not establish that one company responded to another.",
            "confidence": "Directional (synthetic data)",
            "supporting_event_ids": [e["id"] for e in ordered],
        })

    # ApexFlow: security hiring -> data residency -> regulated architects -> regulated verticals.
    apex_sec = find("ApexFlow", "security engineering")
    apex_residency = find("ApexFlow", "data residency")
    apex_arch = find("ApexFlow", "regulated-industry")
    apex_vertical = find("ApexFlow", "framework agreement") or find("ApexFlow", "hospital network")
    if apex_sec and apex_residency and apex_arch:
        patterns.append({
            "name": "ApexFlow regulated-market expansion",
            "description": (
                "ApexFlow built a security team, opened data-residency regions and "
                "advertised roles for regulated-industry architects — pointing at finance/healthcare "
                "enterprise expansion."
            ),
            "confidence": "Directional (synthetic data)",
            "supporting_event_ids": [e["id"] for e in apex_sec + apex_residency + apex_arch + apex_vertical],
        })

    # NovaStack: AI hiring -> GPU clusters -> model partnership -> AI suite launch.
    ns_hiring = find("NovaStack", "AI research") or find("NovaStack", "machine-learning")
    ns_infra = find("NovaStack", "GPU clusters")
    ns_partner = find("NovaStack", "AI model provider")
    ns_launch = find("NovaStack", "NovaStack AI")
    if ns_hiring and ns_infra and ns_launch:
        patterns.append({
            "name": "NovaStack AI-native pivot",
            "description": (
                "NovaStack staffed AI researchers, provisioned GPU inference clusters "
                "and launched an 'AI-first' suite — an AI-native product strategy."
            ),
            "confidence": "Directional (synthetic data)",
            "supporting_event_ids": [e["id"] for e in ns_hiring + ns_infra + ns_partner + ns_launch],
        })

    for pattern in patterns:
        pattern["supporting_event_ids"].sort(key=lambda eid: by_id[eid]["date"])
    return patterns
