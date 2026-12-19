"""Generate the MarketSignal AI 2.0 demo dataset.

Produces data/competitors.json (5 fictional competitors) and
data/events.json (150 fictional historical events over ~10 months of 2026).

The events contain deliberate, connected patterns the agent can discover
through memory, e.g. AI-hiring -> infrastructure -> AI-marketing -> AI launch,
and price-cut -> bundle-response -> add-on pricing war.

All data is synthetic demonstration data and is labeled fictional.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RNG = random.Random(20260616)  # deterministic, reproducible

COMPETITORS = [
    {
        "name": "Nimbus",
        "description": "Affordable workflow and task-management SaaS for small teams.",
        "segment": "SMB",
        "product": "Nimbus Pro",
        "fictional": True,
    },
    {
        "name": "ApexFlow",
        "description": "Enterprise-grade workflow automation and governance platform.",
        "segment": "Enterprise",
        "product": "ApexFlow Enterprise",
        "fictional": True,
    },
    {
        "name": "OrbitDesk",
        "description": "Customer support and help-desk software for service teams.",
        "segment": "Mid-market",
        "product": "OrbitDesk Support",
        "fictional": True,
    },
    {
        "name": "NovaStack",
        "description": "AI-first collaboration and knowledge-sharing platform.",
        "segment": "SMB / Mid-market",
        "product": "NovaStack Workspace",
        "fictional": True,
    },
    {
        "name": "Vaultora",
        "description": "Security-first workflow platform for regulated industries.",
        "segment": "Enterprise",
        "product": "Vaultora SecureFlow",
        "fictional": True,
    },
]

USER_PROFILE = {
    "company": "PulseWork (fictional)",
    "user": "Priya",
    "role": "Product manager",
    "priorities": [
        "Small-business pricing",
        "AI product features",
        "Actionable recommendations",
        "Enterprise threat detection",
    ],
    "lower_priority": [
        "Enterprise-only compliance changes",
        "General brand marketing with no product change",
    ],
    "goal": "Identify emerging threats and opportunities for an affordable workflow product.",
}

SEED_FEEDBACK = [
    {
        "id": "seed-important",
        "topic": "SMB price reductions and low-cost AI bundles",
        "rating": "Important",
        "comment": "Prioritize affordability threats.",
    },
    {
        "id": "seed-ignore",
        "topic": "Enterprise-only compliance updates",
        "rating": "Ignore",
        "comment": "Deprioritize unless directly relevant.",
    },
]

CATEGORIES = [
    "pricing", "product", "feature", "hiring", "marketing",
    "partnership", "expansion", "strategy",
]

SOURCES = [
    "Fictional hackathon scenario",
    "Fictional press release",
    "Fictional company blog post",
    "Fictional job board posting",
    "Fictional partnership announcement",
]

MONTHS = [
    "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
    "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11",
]


def pick_date(month: str) -> str:
    year, m = month.split("-")
    day = RNG.randint(1, 28)
    return f"{year}-{m}-{day:02d}"


def event(eid: str, company: str, month: str, category: str, detail: str, source: str | None = None) -> dict:
    return {
        "id": eid,
        "company": company,
        "date": pick_date(month),
        "category": category,
        "detail": detail,
        "source": source or RNG.choice(SOURCES),
    }


def build_events() -> list[dict]:
    events: list[dict] = []

    # NIMBUS — affordable workflow SaaS (SMB). Aggressive pricing + AI push.
    # Pattern: AI hiring -> inference/infra roles -> AI beta -> AI launch
    #          -> price cut -> SMB marketing -> AI add-on.
    nimbus = [
        # Jan
        ("nimbus-01", "2026-01", "pricing", "Introduced $24/month Pro plan for small teams."),
        ("nimbus-02", "2026-01", "hiring", "Opened three roles for applied AI engineers."),
        # Feb
        ("nimbus-03", "2026-02", "product", "Released basic workflow templates."),
        ("nimbus-04", "2026-02", "partnership", "Announced a reseller pilot for small agencies."),
        # Mar
        ("nimbus-05", "2026-03", "pricing", "Introduced a 14-day Pro trial."),
        ("nimbus-06", "2026-03", "product", "Added email summarization beta."),
        # Apr
        ("nimbus-07", "2026-04", "product", "Expanded AI assistant beta to 100 accounts."),
        ("nimbus-08", "2026-04", "hiring", "Hired a product lead focused on AI workflows."),
        ("nimbus-09", "2026-04", "marketing", "Promoted savings for teams under 20 employees."),
        # May
        ("nimbus-10", "2026-05", "pricing", "Added annual billing discounts of 15%."),
        ("nimbus-11", "2026-05", "feature", "Released mobile workflow checkout."),
        # Jun
        ("nimbus-12", "2026-06", "product", "Expanded AI assistant beta to 200 accounts."),
        ("nimbus-13", "2026-06", "partnership", "Launched marketplace listing for CRM integration."),
        # Jul — AI launch precursor starts
        ("nimbus-14", "2026-07", "hiring", "Listed two inference optimization engineering roles."),
        ("nimbus-15", "2026-07", "expansion", "Provisioned GPU-backed inference infrastructure for AI features."),
        # Aug
        ("nimbus-16", "2026-08", "product", "Introduced AI action suggestions in workflow editor."),
        ("nimbus-17", "2026-08", "marketing", "Published a case study on SMB onboarding with AI."),
        # Sep — pricing strike
        ("nimbus-18", "2026-09", "pricing", "Cut Pro monthly price from $24 to $19."),
        ("nimbus-19", "2026-09", "product", "Opened AI assistant to all Pro subscribers."),
        # Oct
        ("nimbus-20", "2026-10", "hiring", "Advertised AI personalization and growth roles."),
        ("nimbus-21", "2026-10", "pricing", "Tested a $9 add-on for advanced AI automations."),
        # Nov
        ("nimbus-22", "2026-11", "product", "Released usage dashboard for AI features."),
        ("nimbus-23", "2026-11", "marketing", "Started a small-business campaign highlighting low-cost AI."),
        ("nimbus-24", "2026-11", "strategy", "Shifted roadmap to prioritize AI over general workflow features."),
    ]
    # Pad Nimbus to 30 events with varied supporting activity.
    nimbus_extra = [
        ("nimbus-25", "2026-02", "hiring", "Hired two customer support specialists for SMB onboarding."),
        ("nimbus-26", "2026-03", "expansion", "Opened a remote support hub in Lisbon."),
        ("nimbus-27", "2026-04", "partnership", "Integrated with a popular calendar app."),
        ("nimbus-28", "2026-06", "marketing", "Ran a productivity webinar for freelancers."),
        ("nimbus-29", "2026-08", "pricing", "Introduced a non-profit discount tier."),
        ("nimbus-30", "2026-10", "feature", "Added dark mode and keyboard shortcuts."),
    ]
    for eid, month, cat, detail in nimbus + nimbus_extra:
        events.append(event(eid, "Nimbus", month, cat, detail))

    # APEXFLOW — enterprise automation (Enterprise). Security/compliance push.
    # Pattern: security hiring -> data residency -> regulated architects ->
    #          regulated-industry vertical launch.
    apexflow = [
        ("apexflow-01", "2026-01", "product", "Launched enterprise workflow audit logs."),
        ("apexflow-02", "2026-01", "hiring", "Recruited two enterprise account managers."),
        ("apexflow-03", "2026-02", "pricing", "Introduced custom annual contracts."),
        ("apexflow-04", "2026-02", "partnership", "Opened a pilot with an enterprise IT consultancy."),
        ("apexflow-05", "2026-03", "product", "Added single sign-on support."),
        ("apexflow-06", "2026-03", "marketing", "Published a governance webinar for large IT teams."),
        ("apexflow-07", "2026-04", "hiring", "Created a security engineering team."),
        ("apexflow-08", "2026-04", "product", "Added granular administrator permissions."),
        ("apexflow-09", "2026-05", "expansion", "Opened a European data residency region (Frankfurt)."),
        ("apexflow-10", "2026-05", "product", "Moved advanced support to a premium tier."),
        ("apexflow-11", "2026-06", "partnership", "Announced integration with a major identity vendor."),
        ("apexflow-12", "2026-06", "product", "Released audit export to CSV."),
        ("apexflow-13", "2026-07", "hiring", "Posted roles for regulated-industry solution architects."),
        ("apexflow-14", "2026-07", "marketing", "Started a campaign aimed at large IT teams."),
        ("apexflow-15", "2026-08", "product", "Launched policy approval workflow beta."),
        ("apexflow-16", "2026-08", "partnership", "Expanded the consultancy pilot to three regions."),
        ("apexflow-17", "2026-09", "pricing", "Introduced a volume-based enterprise plan."),
        ("apexflow-18", "2026-09", "hiring", "Hired a healthcare compliance lead."),
        ("apexflow-19", "2026-10", "product", "Released data residency controls."),
        ("apexflow-20", "2026-10", "hiring", "Opened a compliance product manager role."),
        ("apexflow-21", "2026-10", "strategy", "Prioritized regulated verticals (finance, healthcare) in roadmap."),
        ("apexflow-22", "2026-11", "product", "Added AI-assisted audit summaries to private beta."),
        ("apexflow-23", "2026-11", "marketing", "Promoted governance features at a fictional enterprise expo."),
        ("apexflow-24", "2026-11", "partnership", "Signed a framework agreement with a hospital network."),
    ]
    apexflow_extra = [
        ("apexflow-25", "2026-01", "feature", "Added SOC 2 Type II attestation page to trust center."),
        ("apexflow-26", "2026-04", "feature", "Introduced advanced admin audit trails."),
        ("apexflow-27", "2026-06", "hiring", "Hired three enterprise solutions engineers."),
        ("apexflow-28", "2026-09", "expansion", "Launched an APAC sales headquarters in Singapore."),
        ("apexflow-29", "2026-10", "feature", "Added HIPAA-aligned handling for health data."),
        ("apexflow-30", "2026-11", "strategy", "Restructured sales team around named enterprise accounts."),
    ]
    for eid, month, cat, detail in apexflow + apexflow_extra:
        events.append(event(eid, "ApexFlow", month, cat, detail))

    # ORBITDESK — customer support software (Mid-market). Marketing-driven.
    # Pattern: partner integration -> marketplace -> AI reply add-on -> AI quality launch.
    orbitdesk = [
        ("orbitdesk-01", "2026-01", "product", "Released a shared customer support inbox."),
        ("orbitdesk-02", "2026-01", "pricing", "Introduced $39/month per-agent standard pricing."),
        ("orbitdesk-03", "2026-02", "hiring", "Opened customer success specialist roles."),
        ("orbitdesk-04", "2026-02", "marketing", "Started a campaign targeting mid-market service teams."),
        ("orbitdesk-05", "2026-03", "product", "Added sentiment labels to tickets."),
        ("orbitdesk-06", "2026-03", "partnership", "Piloted a help-desk migration integration."),
        ("orbitdesk-07", "2026-04", "product", "Released multilingual ticket routing."),
        ("orbitdesk-08", "2026-04", "pricing", "Added a seat bundle discount."),
        ("orbitdesk-09", "2026-05", "hiring", "Recruited a machine learning engineer for language tools."),
        ("orbitdesk-10", "2026-05", "product", "Introduced automatic draft replies beta."),
        ("orbitdesk-11", "2026-06", "marketing", "Promoted average response-time improvements."),
        ("orbitdesk-12", "2026-06", "partnership", "Added integration with a major commerce provider."),
        ("orbitdesk-13", "2026-07", "product", "Released knowledge-base suggestions."),
        ("orbitdesk-14", "2026-07", "pricing", "Added a separate AI reply package."),
        ("orbitdesk-15", "2026-08", "hiring", "Opened a conversational AI quality role."),
        ("orbitdesk-16", "2026-08", "product", "Added automated quality review for support conversations."),
        ("orbitdesk-17", "2026-09", "marketing", "Launched a campaign for support team managers."),
        ("orbitdesk-18", "2026-09", "pricing", "Bundled AI reply credits with the growth tier."),
        ("orbitdesk-19", "2026-10", "product", "Released escalation prediction beta."),
        ("orbitdesk-20", "2026-10", "partnership", "Started a pilot with an outsourcing provider."),
        ("orbitdesk-21", "2026-11", "product", "Launched AI-powered ticket summarization."),
        ("orbitdesk-22", "2026-11", "strategy", "Shifted go-to-market toward AI-augmented support desks."),
    ]
    orbitdesk_extra = [
        ("orbitdesk-23", "2026-02", "expansion", "Opened a support operations center in Dublin."),
        ("orbitdesk-24", "2026-05", "feature", "Added SLA tracking and breach alerts."),
        ("orbitdesk-25", "2026-07", "feature", "Released customer satisfaction (CSAT) dashboards."),
        ("orbitdesk-26", "2026-09", "hiring", "Hired two AI language specialists."),
        ("orbitdesk-27", "2026-10", "expansion", "Expanded the outsourcing pilot to two more languages."),
        ("orbitdesk-28", "2026-11", "feature", "Added voice-call transcription and logging."),
        ("orbitdesk-29", "2026-11", "marketing", "Published a support-leadership benchmark report."),
        ("orbitdesk-30", "2026-11", "partnership", "Joined a customer-experience software alliance."),
    ]
    for eid, month, cat, detail in orbitdesk + orbitdesk_extra:
        events.append(event(eid, "OrbitDesk", month, cat, detail))

    # NOVASTACK — AI-first collaboration (SMB / Mid-market).
    # Pattern: AI hiring spree -> GPU infra -> AI marketing -> "NovaStack AI" launch.
    novastack = [
        ("novastack-01", "2026-01", "product", "Launched real-time document collaboration."),
        ("novastack-02", "2026-01", "hiring", "Hired four AI research engineers."),
        ("novastack-03", "2026-02", "pricing", "Introduced $18/month team plan with AI credits."),
        ("novastack-04", "2026-02", "feature", "Released semantic search across workspaces."),
        ("novastack-05", "2026-03", "marketing", "Ran an 'AI-first workplace' campaign."),
        ("novastack-06", "2026-03", "partnership", "Integrated with a popular video-meeting app."),
        ("novastack-07", "2026-04", "hiring", "Posted five machine-learning engineer roles."),
        ("novastack-08", "2026-04", "expansion", "Provisioned GPU clusters for model inference."),
        ("novastack-09", "2026-05", "product", "Released AI meeting-summary beta."),
        ("novastack-10", "2026-05", "pricing", "Added an AI Pro tier at $29/month."),
        ("novastack-11", "2026-06", "feature", "Launched AI task auto-assignment."),
        ("novastack-12", "2026-06", "marketing", "Published benchmark claims vs generic chat tools."),
        ("novastack-13", "2026-07", "hiring", "Hired an AI safety and alignment lead."),
        ("novastack-14", "2026-07", "product", "Opened AI workspace to all paid teams."),
        ("novastack-15", "2026-08", "partnership", "Partnered with an AI model provider."),
        ("novastack-16", "2026-08", "pricing", "Cut team plan from $18 to $15/month."),
        ("novastack-17", "2026-09", "product", "Launched 'NovaStack AI' suite (draft, summarize, act)."),  # THE AI LAUNCH
        ("novastack-18", "2026-09", "marketing", "Ran a back-to-school AI productivity campaign."),
        ("novastack-19", "2026-10", "hiring", "Hired two AI product managers."),
        ("novastack-20", "2026-10", "feature", "Added AI-powered workspace recommendations."),
        ("novastack-21", "2026-11", "pricing", "Introduced annual AI bundle with 20% off."),
        ("novastack-22", "2026-11", "strategy", "Rebranded as an AI-native collaboration company."),
    ]
    novastack_extra = [
        ("novastack-23", "2026-02", "expansion", "Opened a design hub in Berlin."),
        ("novastack-24", "2026-04", "feature", "Added granular workspace permissions."),
        ("novastack-25", "2026-06", "hiring", "Hired three developer advocates for AI APIs."),
        ("novastack-26", "2026-08", "expansion", "Launched a public API for AI workspace automation."),
        ("novastack-27", "2026-09", "feature", "Released AI citation and source tracking."),
        ("novastack-28", "2026-10", "partnership", "Integrated with a leading cloud storage provider."),
        ("novastack-29", "2026-11", "feature", "Added multilingual AI workspace support."),
        ("novastack-30", "2026-11", "marketing", "Published an AI adoption report for SMBs."),
    ]
    for eid, month, cat, detail in novastack + novastack_extra:
        events.append(event(eid, "NovaStack", month, cat, detail))

    # VAULTORA — secure compliance workflow (Enterprise).
    # Pattern: compliance hiring -> certifications -> regulated verticals -> finance/health launch.
    vaultora = [
        ("vaultora-01", "2026-01", "product", "Released encrypted workflow vault for teams."),
        ("vaultora-02", "2026-01", "pricing", "Introduced $49/user/month secure tier."),
        ("vaultora-03", "2026-02", "hiring", "Hired a chief information security officer."),
        ("vaultora-04", "2026-02", "strategy", "Committed to zero-trust architecture by Q3."),
        ("vaultora-05", "2026-03", "product", "Added end-to-end encryption for files."),
        ("vaultora-06", "2026-03", "product", "Achieved SOC 2 Type II certification."),
        ("vaultora-07", "2026-04", "hiring", "Posted compliance auditor roles for finance."),
        ("vaultora-08", "2026-04", "product", "Released granular access controls."),
        ("vaultora-09", "2026-05", "expansion", "Opened a dedicated government cloud region."),
        ("vaultora-10", "2026-05", "pricing", "Introduced volume discounts for federal contracts."),
        ("vaultora-11", "2026-06", "partnership", "Signed a reseller deal with a systems integrator."),
        ("vaultora-12", "2026-06", "product", "Added immutable audit logs."),
        ("vaultora-13", "2026-07", "hiring", "Hired healthcare privacy and HIPAA specialists."),
        ("vaultora-14", "2026-07", "marketing", "Ran a trust-and-compliance campaign for banks."),
        ("vaultora-15", "2026-08", "product", "Launched data residency controls for EU/UK."),
        ("vaultora-16", "2026-08", "partnership", "Piloted with a regional bank."),
        ("vaultora-17", "2026-09", "pricing", "Launched a government flat-fee licensing program."),
        ("vaultora-18", "2026-09", "product", "Released secure e-signature workflow."),
        ("vaultora-19", "2026-10", "hiring", "Hired a public-sector solutions director."),
        ("vaultora-20", "2026-10", "strategy", "Prioritized finance and healthcare verticals in 2027 roadmap."),
        ("vaultora-21", "2026-11", "product", "Added AI-assisted redaction for confidential documents."),
        ("vaultora-22", "2026-11", "partnership", "Signed a framework agreement with a hospital network."),
    ]
    vaultora_extra = [
        ("vaultora-23", "2026-02", "feature", "Added multi-factor authentication enforcement."),
        ("vaultora-24", "2026-04", "expansion", "Opened a security operations center in Dublin."),
        ("vaultora-25", "2026-06", "feature", "Released data-loss-prevention policies."),
        ("vaultora-26", "2026-07", "feature", "Achieved ISO 27001 certification."),
        ("vaultora-27", "2026-08", "hiring", "Hired two cryptography engineers."),
        ("vaultora-28", "2026-09", "feature", "Added client-side encryption option."),
        ("vaultora-29", "2026-10", "expansion", "Expanded federal sales team."),
        ("vaultora-30", "2026-11", "marketing", "Published a compliance-readiness benchmark."),
    ]
    for eid, month, cat, detail in vaultora + vaultora_extra:
        events.append(event(eid, "Vaultora", month, cat, detail))

    # Shuffle within competitor groups is not needed; sort all by date for readability.
    events.sort(key=lambda e: (e["date"], e["id"]))
    return events


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    competitors_path = DATA_DIR / "competitors.json"
    competitors_path.write_text(
        json.dumps(COMPETITORS, indent=2) + "\n", encoding="utf-8"
    )

    events = build_events()
    events_path = DATA_DIR / "events.json"
    events_path.write_text(json.dumps(events, indent=2) + "\n", encoding="utf-8")

    profile_path = DATA_DIR / "company_profile.json"
    profile_path.write_text(json.dumps(USER_PROFILE, indent=2) + "\n", encoding="utf-8")

    feedback_path = DATA_DIR / "feedback.json"
    feedback_path.write_text(json.dumps(SEED_FEEDBACK, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {len(COMPETITORS)} competitors to {competitors_path}")
    print(f"Wrote {len(events)} events to {events_path}")
    print(f"Wrote user profile to {profile_path}")
    print(f"Wrote {len(SEED_FEEDBACK)} seed feedback records to {feedback_path}")
    counts = {}
    for e in events:
        counts[e["company"]] = counts.get(e["company"], 0) + 1
    for company, n in sorted(counts.items()):
        print(f"  {company}: {n} events")
    cats = {}
    for e in events:
        cats[e["category"]] = cats.get(e["category"], 0) + 1
    print("Categories:", dict(sorted(cats.items())))


if __name__ == "__main__":
    main()
