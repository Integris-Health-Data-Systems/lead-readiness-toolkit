# lead-readiness-toolkit

**Free LEAD model readiness assessment tool for ACOs**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://python.org)
[![Maintainer](https://img.shields.io/badge/maintainer-Integris%20Health%20Data%20Systems-navy)](https://integrishealthdata.com)

The ACO LEAD model launches January 2027 and runs through 2036 — the longest CMS innovation model ever. Monthly attribution reconciliation is required. Equity reporting is mandatory. Most ACOs are not ready.

This toolkit scores your organization's LEAD readiness across six domains and generates a prioritized remediation roadmap. It's free, open-source, and takes under an hour to run.

Built and maintained by [Integris Health Data Systems](https://integrishealthdata.com).

---

## What it scores

| Domain | Weight | What it measures |
|--------|--------|-----------------|
| Data Infrastructure | 25% | BCDA API integration, pipeline automation, data warehouse maturity |
| Equity Reporting | 20% | Race/ethnicity stratification, SDOH data, LEAD equity mandate readiness |
| Care Management | 20% | Care gap registry, ADT feeds, TCM workflow integration |
| Attribution Accuracy | 15% | BCDA ↔ roster ↔ CCLF concordance, gap monitoring |
| FHIR Compliance | 10% | FHIR R4 adoption, BCDA v2 endpoint usage |
| Analytics Maturity | 10% | Gold-layer analytics, reproducible transformations, dashboard ownership |

**Scoring:**
- 0–40: Critical Gaps — significant infrastructure work required before LEAD launch
- 41–65: Foundational — core infrastructure in place, key gaps remain
- 66–80: LEAD Ready — minor gaps, optimization focus
- 81–100: Advanced — well-positioned for LEAD performance

---

## Installation

```bash
pip install -r requirements.txt
```

Or just copy `lead_toolkit/lead_readiness.py` — it has minimal dependencies.

---

## Usage

### Interactive CLI

```bash
python lead_toolkit/lead_readiness.py
```

The CLI walks you through each domain with yes/no and scored questions. Takes 20–40 minutes for a thorough assessment.

### Programmatic

```python
from lead_toolkit.lead_readiness import LEADReadinessScorer

scorer = LEADReadinessScorer()

# Score each domain (0-100 per domain)
scores = {
    "data_infrastructure": 45,
    "equity_reporting": 20,
    "care_management": 55,
    "attribution_accuracy": 60,
    "fhir_compliance": 75,
    "analytics_maturity": 30,
}

report = scorer.generate_report(scores)
print(f"Overall LEAD Readiness Score: {report.overall_score}/100")
print(f"Classification: {report.classification}")

# Export HTML report
report.save_html("lead_readiness_report.html")
```

### Sample Output

```
══════════════════════════════════════════════
  INTEGRIS LEAD READINESS ASSESSMENT
  Assessment Date: 2026-05-30
══════════════════════════════════════════════

  Overall Score: 38 / 100
  Classification: CRITICAL GAPS

  Domain Scores:
  ┌─────────────────────────────┬───────┬────────────┐
  │ Domain                      │ Score │ Priority   │
  ├─────────────────────────────┼───────┼────────────┤
  │ Data Infrastructure (25%)   │ 20    │ CRITICAL   │
  │ Equity Reporting (20%)      │ 10    │ CRITICAL   │
  │ Care Management (20%)       │ 30    │ HIGH       │
  │ Attribution Accuracy (15%)  │ 35    │ CRITICAL   │
  │ FHIR Compliance (10%)       │ 60    │ MODERATE   │
  │ Analytics Maturity (10%)    │ 25    │ HIGH       │
  └─────────────────────────────┴───────┴────────────┘

  Top Remediation Priorities:
  1. Deploy BCDA API integration (Infrastructure)
  2. Establish equity reporting baseline (Equity)
  3. Build attribution reconciliation pipeline (Attribution)

══════════════════════════════════════════════
```

---

## About the LEAD Model

The ACO Achieving Excellence through Equity, Integrity, and Value (LEAD) model is a 10-year CMS Innovation Center model running January 2027 – December 2036. It succeeds the REACH model and introduces:

- Mandatory monthly attribution reconciliation
- Required equity reporting with demographic stratification
- Enhanced beneficiary engagement requirements
- Performance-based shared savings with quality gates

Every REACH ACO currently evaluating infrastructure for LEAD transition should run this assessment.

---

## Case Study

A mid-sized REACH ACO (4,832 attributed beneficiaries) scored 38/100 on initial assessment. After an 8-week Integris engagement, they scored 74/100. The attribution gap — 301 beneficiaries missing from care management programs — was identified and resolved in week 2.

[Read the full case study →](https://integrishealthdata.com/work)

---

## Getting Help

This toolkit is a self-service starting point. If your organization scores below 65 or has questions about the remediation roadmap, [contact Integris](mailto:info@integrishealthdata.com) for a structured assessment engagement.

---

## License

MIT License — see [LICENSE](LICENSE)

---

## About

Built and maintained by **Integris Health Data Systems**
Chantilly, Virginia · [integrishealthdata.com](https://integrishealthdata.com)

*Physician-led · Open-source first · Equity by design*
