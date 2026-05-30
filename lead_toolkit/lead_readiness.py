"""
lead_toolkit/lead_readiness.py
================================
LEAD Model Readiness Assessment Toolkit

Analyzes an ACO's current REACH data infrastructure and scores
readiness for the CMS Long-term Enhanced ACO Design (LEAD) Model
launching January 2027.

Outputs:
  - Readiness score (0-100) across 6 domains
  - Gap-by-gap remediation checklist
  - Estimated effort to remediate each gap
  - JSON report suitable for export or dashboard display

Usage:
    from lead_toolkit import LEADReadinessAssessor

    assessor = LEADReadinessAssessor(
        bcda_state_file="./bcda_state.json",
        cclf_dir="./data/cclf",
        roster_dir="./data/rosters",
        gap_log_file="./data/research/bcda_gap_log.jsonl",
    )
    report = assessor.assess()
    print(report.summary())
    report.save("lead_readiness_report.json")
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ── Domain weights (must sum to 100) ─────────────────────────────────────────
DOMAIN_WEIGHTS = {
    "data_infrastructure":   25,   # Can you consume BCDA + CCLF reliably?
    "equity_reporting":      20,   # Race/ethnicity, SDOH, dual status tracking
    "care_management_data":  20,   # ADT feeds, care gaps, TCM workflows
    "attribution_accuracy":  15,   # Roster reconciliation match rate
    "fhir_compliance":       10,   # Are you on FHIR R4 / Bulk FHIR?
    "analytics_maturity":    10,   # Do you have gold-layer analytics?
}


@dataclass
class Gap:
    domain: str
    gap_id: str
    title: str
    description: str
    severity: str           # critical | high | medium | low
    effort_weeks: int
    remediation: str
    lead_requirement: str   # which LEAD requirement this addresses
    is_present: bool = False
    evidence: str = ""


@dataclass
class DomainScore:
    domain: str
    weight: int
    raw_score: float        # 0-100
    weighted_score: float
    gaps: list[Gap] = field(default_factory=list)
    notes: str = ""


@dataclass
class ReadinessReport:
    assessed_at: str
    overall_score: float
    readiness_tier: str     # ready | needs_work | critical_gaps
    domain_scores: list[DomainScore]
    all_gaps: list[Gap]
    critical_gaps: list[Gap]
    remediation_weeks_total: int
    lead_launch_date: str = "2027-01-01"
    weeks_until_lead: int = 0

    def summary(self) -> str:
        lines = [
            f"\n{'='*60}",
            f"  LEAD MODEL READINESS ASSESSMENT",
            f"  Integris Health Data Systems",
            f"  Assessed: {self.assessed_at}",
            f"{'='*60}",
            f"",
            f"  Overall Score:   {self.overall_score:.0f}/100  [{self.readiness_tier.upper()}]",
            f"  Weeks to LEAD:   {self.weeks_until_lead}",
            f"  Critical Gaps:   {len(self.critical_gaps)}",
            f"  Remediation:     ~{self.remediation_weeks_total} weeks of work",
            f"",
            f"{'─'*60}",
            f"  DOMAIN SCORES",
            f"{'─'*60}",
        ]
        for ds in sorted(self.domain_scores, key=lambda x: x.weighted_score):
            bar = "█" * int(ds.raw_score / 10) + "░" * (10 - int(ds.raw_score / 10))
            lines.append(
                f"  {ds.domain:30s} {bar}  {ds.raw_score:5.0f}/100"
                f"  ({len(ds.gaps)} gaps)"
            )

        if self.critical_gaps:
            lines += ["", f"{'─'*60}", "  CRITICAL GAPS — FIX FIRST", f"{'─'*60}"]
            for g in self.critical_gaps:
                lines.append(f"  ✗ [{g.gap_id}] {g.title}")
                lines.append(f"    → {g.remediation}")
                lines.append(f"    → LEAD requirement: {g.lead_requirement}")
                lines.append("")

        lines.append(f"{'='*60}\n")
        return "\n".join(lines)

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w") as f:
            json.dump(asdict(self), f, indent=2)
        return p

    def to_html(self) -> str:
        """Generate a standalone HTML readiness report."""
        tier_color = {"ready": "#1e6b3a", "needs_work": "#8a6010", "critical_gaps": "#9e2a1a"}
        color = tier_color.get(self.readiness_tier, "#888")

        domain_rows = ""
        for ds in sorted(self.domain_scores, key=lambda x: x.weighted_score, reverse=True):
            pct = ds.raw_score
            gap_list = "".join(f"<li>{g.title} <em>({g.severity})</em></li>" for g in ds.gaps)
            domain_rows += f"""
            <tr>
                <td>{ds.domain.replace('_',' ').title()}</td>
                <td>
                    <div style="background:#2a2a2a;height:8px;border-radius:4px;overflow:hidden">
                        <div style="background:{color};height:100%;width:{pct}%"></div>
                    </div>
                </td>
                <td style="font-family:monospace">{pct:.0f}/100</td>
                <td><ul style="margin:0;padding-left:16px;font-size:12px">{gap_list}</ul></td>
            </tr>"""

        critical_items = "".join(
            f"<li><strong>[{g.gap_id}]</strong> {g.title} — <em>{g.remediation}</em></li>"
            for g in self.critical_gaps
        )

        return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<title>LEAD Readiness Report — Integris</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0f0f0f;color:#e0e0e0;padding:40px;max-width:900px;margin:0 auto}}
h1{{font-size:2rem;margin-bottom:4px}}
.score{{font-size:4rem;font-weight:900;color:{color}}}
.tier{{font-size:1rem;color:{color};text-transform:uppercase;letter-spacing:3px}}
table{{width:100%;border-collapse:collapse;margin:24px 0}}
th{{background:#222;padding:10px 14px;text-align:left;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#888}}
td{{padding:12px 14px;border-bottom:1px solid #2a2a2a;vertical-align:top}}
.critical{{background:#1a0a0a;border-left:3px solid #ff5252;padding:16px 20px;margin:20px 0}}
.critical h3{{color:#ff5252;margin-bottom:8px;font-size:0.9rem;letter-spacing:2px;text-transform:uppercase}}
</style></head><body>
<h1>LEAD Model Readiness Report</h1>
<p style="color:#888">{self.assessed_at} &nbsp;·&nbsp; Integris Health Data Systems &nbsp;·&nbsp; {self.weeks_until_lead} weeks to LEAD launch</p>
<div class="score">{self.overall_score:.0f}</div>
<div class="tier">{self.readiness_tier.replace('_',' ')}</div>
<table>
<thead><tr><th>Domain</th><th style="width:200px">Score</th><th>Points</th><th>Open Gaps</th></tr></thead>
<tbody>{domain_rows}</tbody>
</table>
{'<div class="critical"><h3>Critical Gaps — Remediate Before Jan 2027</h3><ul>' + critical_items + '</ul></div>' if self.critical_gaps else ''}
</body></html>"""


# ── Assessment Logic ──────────────────────────────────────────────────────────

class LEADReadinessAssessor:
    """
    Assesses LEAD model readiness from available pipeline artifacts.

    All parameters are optional — the assessor scores based on
    whatever evidence is available, marking missing evidence as gaps.
    """

    def __init__(
        self,
        bcda_state_file: Optional[str | Path] = None,
        cclf_dir: Optional[str | Path] = None,
        roster_dir: Optional[str | Path] = None,
        gap_log_file: Optional[str | Path] = None,
        dbt_target_dir: Optional[str | Path] = None,
        fhir_server_url: Optional[str] = None,
    ):
        self.bcda_state    = self._load_json(bcda_state_file)
        self.cclf_dir      = Path(cclf_dir) if cclf_dir else None
        self.roster_dir    = Path(roster_dir) if roster_dir else None
        self.gap_log       = self._load_jsonl(gap_log_file)
        self.dbt_target    = Path(dbt_target_dir) if dbt_target_dir else None
        self.fhir_url      = fhir_server_url

        now = datetime.now(timezone.utc)
        lead_launch = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.weeks_until_lead = max(0, (lead_launch - now).days // 7)

    def _load_json(self, path) -> dict:
        if not path: return {}
        p = Path(path)
        if p.exists():
            try:
                return json.loads(p.read_text())
            except Exception:
                pass
        return {}

    def _load_jsonl(self, path) -> list[dict]:
        if not path: return []
        p = Path(path)
        if not p.exists(): return []
        rows = []
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try: rows.append(json.loads(line))
                    except Exception: pass
        return rows

    def assess(self) -> ReadinessReport:
        """Run full assessment and return ReadinessReport."""
        domain_scores = [
            self._assess_data_infrastructure(),
            self._assess_equity_reporting(),
            self._assess_care_management(),
            self._assess_attribution_accuracy(),
            self._assess_fhir_compliance(),
            self._assess_analytics_maturity(),
        ]

        all_gaps = [g for ds in domain_scores for g in ds.gaps]
        critical = [g for g in all_gaps if g.severity == "critical" and g.is_present]
        overall  = sum(ds.weighted_score for ds in domain_scores)
        effort   = sum(g.effort_weeks for g in all_gaps if g.is_present)

        tier = "ready" if overall >= 75 else "needs_work" if overall >= 50 else "critical_gaps"

        return ReadinessReport(
            assessed_at=datetime.utcnow().isoformat(),
            overall_score=round(overall, 1),
            readiness_tier=tier,
            domain_scores=domain_scores,
            all_gaps=all_gaps,
            critical_gaps=critical,
            remediation_weeks_total=effort,
            weeks_until_lead=self.weeks_until_lead,
        )

    def _score_domain(self, domain: str, gaps: list[Gap]) -> DomainScore:
        present = [g for g in gaps if g.is_present]
        sev_penalty = {"critical": 40, "high": 20, "medium": 10, "low": 5}
        penalty = sum(sev_penalty.get(g.severity, 0) for g in present)
        raw = max(0.0, min(100.0, 100.0 - penalty))
        weight = DOMAIN_WEIGHTS[domain]
        return DomainScore(
            domain=domain,
            weight=weight,
            raw_score=raw,
            weighted_score=round(raw * weight / 100, 1),
            gaps=present,
        )

    # ── Domain assessors ──────────────────────────────────────────────────────

    def _assess_data_infrastructure(self) -> DomainScore:
        gaps = []

        # BCDA connectivity
        bcda_ok = bool(self.bcda_state.get("last_successful_run"))
        gaps.append(Gap(
            domain="data_infrastructure", gap_id="DI-01",
            title="No BCDA API connection established",
            description="No evidence of BCDA API pull in state file",
            severity="critical", effort_weeks=2,
            remediation="Deploy bcda-client and run first successful pull",
            lead_requirement="LEAD requires weekly claims data refresh",
            is_present=not bcda_ok,
            evidence=f"last_successful_run: {self.bcda_state.get('last_successful_run', 'MISSING')}",
        ))

        # CCLF files present
        cclf_ok = bool(self.cclf_dir and self.cclf_dir.exists() and
                       any(self.cclf_dir.rglob("*ZC08Y*")))
        gaps.append(Gap(
            domain="data_infrastructure", gap_id="DI-02",
            title="CCLF files not found or not organized",
            description="CCLF8 beneficiary files not in expected directory",
            severity="high", effort_weeks=1,
            remediation="Download CCLF files from portal and organize in data/cclf/YYYY-MM/",
            lead_requirement="LEAD attribution validation requires CCLF8 cross-reference",
            is_present=not cclf_ok,
        ))

        # Partial adjudication (REACH → LEAD)
        partial_ok = bool(self.bcda_state.get("last_partial_run"))
        gaps.append(Gap(
            domain="data_infrastructure", gap_id="DI-03",
            title="Not consuming partially adjudicated claims",
            description="No daily partial adjudication pull found",
            severity="medium", effort_weeks=1,
            remediation="Enable REACH daily partial adjudication DAG",
            lead_requirement="LEAD enhanced care management requires 2-4 day claims lag",
            is_present=not partial_ok,
        ))

        return self._score_domain("data_infrastructure", gaps)

    def _assess_equity_reporting(self) -> DomainScore:
        gaps = []

        # Equity data in dbt
        equity_model = (
            self.dbt_target and
            (self.dbt_target / "run" / "integris_cms" / "models" / "gold" /
             "gold_equity_dashboard.sql").exists()
        )
        gaps.append(Gap(
            domain="equity_reporting", gap_id="EQ-01",
            title="No equity dashboard model deployed",
            description="gold_equity_dashboard dbt model not found in target",
            severity="critical", effort_weeks=2,
            remediation="Run dbt models including gold_equity_dashboard",
            lead_requirement="LEAD explicit equity reporting mandate — race/ethnicity, dual status, SDOH",
            is_present=not equity_model,
        ))

        gaps.append(Gap(
            domain="equity_reporting", gap_id="EQ-02",
            title="SDOH screening data not integrated",
            description="No SDOH observation data in pipeline",
            severity="high", effort_weeks=3,
            remediation="Integrate SDOH screening tool output as FHIR Observation resources",
            lead_requirement="LEAD requires SDOH screening rate reporting",
            is_present=True,  # Almost no one has this yet
        ))

        gaps.append(Gap(
            domain="equity_reporting", gap_id="EQ-03",
            title="Race/ethnicity data completeness unknown",
            description="No audit of race/ethnicity field completion rates in CCLF8",
            severity="medium", effort_weeks=1,
            remediation="Run completeness check on bene_race_cd in CCLF8 data",
            lead_requirement="LEAD equity stratification requires race data",
            is_present=not bool(self.gap_log),
        ))

        return self._score_domain("equity_reporting", gaps)

    def _assess_care_management(self) -> DomainScore:
        gaps = []

        gaps.append(Gap(
            domain="care_management_data", gap_id="CM-01",
            title="No ADT event feed integrated",
            description="No admit/discharge/transfer real-time feed",
            severity="high", effort_weeks=4,
            remediation="Integrate hospital ADT HL7 v2 feed via interface engine",
            lead_requirement="LEAD TCM requirements need real-time admission alerts",
            is_present=True,
        ))

        gaps.append(Gap(
            domain="care_management_data", gap_id="CM-02",
            title="Care gap registry not operational",
            description="gold_care_gap_registry not confirmed running",
            severity="high", effort_weeks=2,
            remediation="Deploy dbt gold_care_gap_registry model and verify output",
            lead_requirement="LEAD quality metrics require documented care gap closure rates",
            is_present=not bool(self.dbt_target),
        ))

        gaps.append(Gap(
            domain="care_management_data", gap_id="CM-03",
            title="No TCM workflow integration",
            description="Transitional Care Management workflow not connected to claims data",
            severity="medium", effort_weeks=6,
            remediation="Build TCM alert trigger from partially adjudicated claims → care manager notification",
            lead_requirement="LEAD enhanced care management requirements",
            is_present=True,
        ))

        return self._score_domain("care_management_data", gaps)

    def _assess_attribution_accuracy(self) -> DomainScore:
        gaps = []

        if self.gap_log:
            latest = self.gap_log[-1]
            match_rate = latest.get("match_rate_pct", 0)
            roster_only = latest.get("roster_only", 0)
            total = latest.get("total_roster", 1)
            gap_pct = roster_only / total * 100 if total > 0 else 100

            gaps.append(Gap(
                domain="attribution_accuracy", gap_id="AT-01",
                title=f"Roster match rate below 95% (current: {match_rate:.1f}%)",
                description=f"{roster_only} MBIs in roster missing from BCDA",
                severity="high" if match_rate < 90 else "medium",
                effort_weeks=2,
                remediation="Investigate BCDA field-mapping gap; validate MBI formats in roster CSV",
                lead_requirement="LEAD attribution accuracy required for benchmark calculation",
                is_present=match_rate < 95,
                evidence=f"match_rate={match_rate:.1f}%, gap={gap_pct:.1f}%",
            ))
        else:
            gaps.append(Gap(
                domain="attribution_accuracy", gap_id="AT-01",
                title="No reconciliation data available",
                description="bcda_gap_log.jsonl not found — reconciliation not running",
                severity="critical", effort_weeks=1,
                remediation="Run roster reconciliation pipeline and check gap log output",
                lead_requirement="LEAD requires validated attribution data",
                is_present=True,
            ))

        roster_ok = bool(self.roster_dir and self.roster_dir.exists() and
                         any(self.roster_dir.glob("*.csv")))
        gaps.append(Gap(
            domain="attribution_accuracy", gap_id="AT-02",
            title="No automated roster ingestion",
            description="Roster CSVs not found in roster directory",
            severity="medium", effort_weeks=1,
            remediation="Automate roster CSV download from portal and place in data/rosters/",
            lead_requirement="LEAD monthly attribution reset requires automated roster processing",
            is_present=not roster_ok,
        ))

        return self._score_domain("attribution_accuracy", gaps)

    def _assess_fhir_compliance(self) -> DomainScore:
        gaps = []

        bcda_v2 = self.bcda_state.get("api_version", "v2") == "v2"
        gaps.append(Gap(
            domain="fhir_compliance", gap_id="FC-01",
            title="Not using BCDA v2 (FHIR R4)",
            description="BCDA v1 uses STU3; v2 uses R4 which LEAD requires",
            severity="critical", effort_weeks=1,
            remediation="Update BCDAClient to use API v2 endpoints (already default in bcda-client)",
            lead_requirement="LEAD requires FHIR R4 compliance",
            is_present=not bcda_v2,
        ))

        gaps.append(Gap(
            domain="fhir_compliance", gap_id="FC-02",
            title="No FHIR server exposing normalized data",
            description="HAPI FHIR server not deployed for downstream EHR integration",
            severity="medium", effort_weeks=6,
            remediation="Deploy HAPI FHIR R4 server over silver layer data",
            lead_requirement="LEAD interoperability requirements for care coordination",
            is_present=not bool(self.fhir_url),
        ))

        return self._score_domain("fhir_compliance", gaps)

    def _assess_analytics_maturity(self) -> DomainScore:
        gaps = []

        dbt_ok = bool(self.dbt_target and self.dbt_target.exists())
        gaps.append(Gap(
            domain="analytics_maturity", gap_id="AM-01",
            title="dbt transformation layer not deployed",
            description="No dbt target directory found — raw data not transformed to analytics layer",
            severity="high", effort_weeks=3,
            remediation="Run dbt project to build bronze/silver/gold layers",
            lead_requirement="LEAD performance reporting requires structured analytics",
            is_present=not dbt_ok,
        ))

        gaps.append(Gap(
            domain="analytics_maturity", gap_id="AM-02",
            title="No population health dashboard",
            description="No evidence of analytics dashboard deployment",
            severity="medium", effort_weeks=4,
            remediation="Deploy population health dashboard (Project D)",
            lead_requirement="LEAD quality reporting requires documented performance tracking",
            is_present=True,
        ))

        return self._score_domain("analytics_maturity", gaps)


# ── CLI entry point ───────────────────────────────────────────────────────────

def main():
    import argparse, sys

    parser = argparse.ArgumentParser(
        description="Assess ACO readiness for CMS LEAD Model (launches Jan 2027)"
    )
    parser.add_argument("--bcda-state",  default="./bcda_state.json")
    parser.add_argument("--cclf-dir",    default="./data/cclf")
    parser.add_argument("--roster-dir",  default="./data/rosters")
    parser.add_argument("--gap-log",     default="./data/research/bcda_gap_log.jsonl")
    parser.add_argument("--dbt-target",  default="./dbt/target")
    parser.add_argument("--output",      default="./lead_readiness_report.json")
    parser.add_argument("--html",        action="store_true", help="Also output HTML report")
    args = parser.parse_args()

    assessor = LEADReadinessAssessor(
        bcda_state_file=args.bcda_state,
        cclf_dir=args.cclf_dir,
        roster_dir=args.roster_dir,
        gap_log_file=args.gap_log,
        dbt_target_dir=args.dbt_target,
    )

    report = assessor.assess()
    print(report.summary())

    json_path = report.save(args.output)
    print(f"JSON report saved: {json_path}")

    if args.html:
        html_path = Path(args.output).with_suffix(".html")
        html_path.write_text(report.to_html())
        print(f"HTML report saved: {html_path}")

    sys.exit(0 if report.readiness_tier == "ready" else 1)


if __name__ == "__main__":
    main()
