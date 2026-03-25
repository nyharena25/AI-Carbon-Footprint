"""
src/api/routes/decarbonization.py
Decarbonization progress tracking — /api/v1/decarbonization
Wraps the existing decarbonization_protocol.py agent with a REST interface.
Supports the 3 modes from the original repo:
  1. auto        — full automatic tracking (15-20 key questions)
  2. custom      — user-defined question
  3. compare     — side-by-side company comparison
"""

from __future__ import annotations
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from src.database.models import get_db, DecarbonizationGoalORM, FootprintReportORM

router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────────

class DecarbonizationGoalCreate(BaseModel):
    company_id:     str
    target_year:    int = Field(..., ge=2024, le=2100)
    baseline_year:  int = Field(..., ge=2000, le=2030)
    baseline_tco2e: float = Field(..., gt=0)
    reduction_pct:  float = Field(..., gt=0, le=100,
                                  description="Target reduction % vs baseline")
    framework:      str   = Field("SBTi",
                                  description="SBTi|Paris 1.5°C|Net Zero 2050|Custom")


class ProgressTrackingRequest(BaseModel):
    mode:           str = Field("auto",
                                description="auto|custom|compare")
    company_id:     str
    question:       Optional[str] = Field(None,
                                          description="Required for mode=custom")
    compare_with:   Optional[str] = Field(None,
                                          description="Second company_id for mode=compare")


class ProgressReport(BaseModel):
    company_id:       str
    company_name:     str
    baseline_tco2e:   float
    current_tco2e:    float
    target_tco2e:     float
    reduction_achieved_pct: float
    reduction_target_pct:   float
    on_track:         bool
    years_remaining:  int
    required_annual_reduction_pct: float
    sbti_annual_required_pct:      float = 4.2
    trajectory:       str           # "ahead" | "on_track" | "behind" | "critical"
    yearly_data:      list[dict]


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _compute_progress(
    baseline_tco2e: float,
    target_tco2e: float,
    current_tco2e: float,
    target_year: int,
    baseline_year: int,
) -> dict:
    """Compute decarbonization progress metrics."""
    reduction_achieved_pct = (
        (baseline_tco2e - current_tco2e) / baseline_tco2e * 100
        if baseline_tco2e > 0 else 0.0
    )
    reduction_target_pct = (
        (baseline_tco2e - target_tco2e) / baseline_tco2e * 100
        if baseline_tco2e > 0 else 0.0
    )
    years_total     = max(target_year - baseline_year, 1)
    years_elapsed   = min(datetime.now().year - baseline_year, years_total)
    years_remaining = max(target_year - datetime.now().year, 0)

    # Linear expected progress
    expected_pct = reduction_target_pct * (years_elapsed / years_total)
    gap_pct      = reduction_achieved_pct - expected_pct

    if years_remaining > 0 and current_tco2e > target_tco2e:
        required_annual = (
            (current_tco2e - target_tco2e) / current_tco2e / years_remaining * 100
        )
    else:
        required_annual = 0.0

    if gap_pct >= 2:
        trajectory = "ahead"
    elif gap_pct >= -2:
        trajectory = "on_track"
    elif gap_pct >= -10:
        trajectory = "behind"
    else:
        trajectory = "critical"

    return {
        "reduction_achieved_pct":       round(reduction_achieved_pct, 2),
        "reduction_target_pct":         round(reduction_target_pct, 2),
        "on_track":                      trajectory in ("ahead", "on_track"),
        "years_remaining":              years_remaining,
        "required_annual_reduction_pct": round(required_annual, 2),
        "trajectory":                    trajectory,
    }


def _build_yearly_data(reports: list, baseline_tco2e: float) -> list[dict]:
    """Build year-by-year progress list from report history."""
    rows = []
    for r in sorted(reports, key=lambda x: x.reporting_year):
        pct_vs_baseline = (
            (baseline_tco2e - r.total_kgco2e / 1000) / baseline_tco2e * 100
            if baseline_tco2e > 0 else 0.0
        )
        rows.append({
            "year":             r.reporting_year,
            "total_tco2e":      round(r.total_kgco2e / 1000, 2),
            "scope1_tco2e":     round(r.scope1_kgco2e / 1000, 2),
            "scope2_tco2e":     round(r.scope2_kgco2e / 1000, 2),
            "scope3_tco2e":     round(r.scope3_kgco2e / 1000, 2),
            "reduction_vs_baseline_pct": round(pct_vs_baseline, 2),
        })
    return rows


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/goals", status_code=201, summary="Set decarbonization goal")
def create_goal(
    data: DecarbonizationGoalCreate,
    db: Session = Depends(get_db),
):
    """Define a decarbonization target for a company."""
    target_tco2e = data.baseline_tco2e * (1 - data.reduction_pct / 100)
    goal = DecarbonizationGoalORM(
        id             = str(uuid.uuid4()),
        company_id     = data.company_id,
        target_year    = data.target_year,
        baseline_year  = data.baseline_year,
        baseline_tco2e = data.baseline_tco2e,
        target_tco2e   = round(target_tco2e, 4),
        reduction_pct  = data.reduction_pct,
        framework      = data.framework,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {
        "id":            goal.id,
        "company_id":    goal.company_id,
        "framework":     goal.framework,
        "baseline_tco2e": goal.baseline_tco2e,
        "target_tco2e":  goal.target_tco2e,
        "reduction_pct": goal.reduction_pct,
        "target_year":   goal.target_year,
        "sbti_note":     "SBTi 1.5°C requires 4.2% absolute reduction per year",
    }


@router.get("/progress/{company_id}", response_model=ProgressReport,
            summary="Track decarbonization progress")
def get_progress(
    company_id: str,
    db: Session = Depends(get_db),
):
    """
    Auto mode: compute progress from all saved footprint reports.
    Returns trajectory assessment and required annual reduction rate.
    """
    goal = (
        db.query(DecarbonizationGoalORM)
        .filter(
            DecarbonizationGoalORM.company_id == company_id,
            DecarbonizationGoalORM.status == "active",
        )
        .order_by(DecarbonizationGoalORM.target_year.desc())
        .first()
    )
    if not goal:
        raise HTTPException(404, "No active decarbonization goal found for this company.")

    reports = (
        db.query(FootprintReportORM)
        .filter(FootprintReportORM.company_id == company_id)
        .order_by(FootprintReportORM.reporting_year.desc())
        .all()
    )
    if not reports:
        raise HTTPException(404, "No footprint reports found. Submit at least one report first.")

    latest        = reports[0]
    current_tco2e = latest.total_kgco2e / 1000

    metrics = _compute_progress(
        baseline_tco2e = goal.baseline_tco2e,
        target_tco2e   = goal.target_tco2e,
        current_tco2e  = current_tco2e,
        target_year    = goal.target_year,
        baseline_year  = goal.baseline_year,
    )
    yearly = _build_yearly_data(reports, goal.baseline_tco2e)

    return ProgressReport(
        company_id      = company_id,
        company_name    = latest.company_id,   # resolved by join in full impl
        baseline_tco2e  = goal.baseline_tco2e,
        current_tco2e   = round(current_tco2e, 4),
        target_tco2e    = goal.target_tco2e,
        yearly_data     = yearly,
        **metrics,
    )


@router.get("/compare/{company_a_id}/{company_b_id}",
            summary="Side-by-side comparison of two companies")
def compare_companies(
    company_a_id: str,
    company_b_id: str,
    db: Session = Depends(get_db),
):
    """
    Side-by-side decarbonization comparison (mode=compare from original repo).
    Returns latest report metrics for both companies.
    """
    def latest_metrics(cid: str) -> dict:
        report = (
            db.query(FootprintReportORM)
            .filter(FootprintReportORM.company_id == cid)
            .order_by(FootprintReportORM.reporting_year.desc())
            .first()
        )
        if not report:
            return {"company_id": cid, "error": "No reports found"}
        goal = (
            db.query(DecarbonizationGoalORM)
            .filter(DecarbonizationGoalORM.company_id == cid,
                    DecarbonizationGoalORM.status == "active")
            .first()
        )
        result = {
            "company_id":      cid,
            "latest_year":     report.reporting_year,
            "total_tco2e":     round(report.total_kgco2e / 1000, 2),
            "scope1_tco2e":    round(report.scope1_kgco2e / 1000, 2),
            "scope2_tco2e":    round(report.scope2_kgco2e / 1000, 2),
            "scope3_tco2e":    round(report.scope3_kgco2e / 1000, 2),
        }
        if goal:
            metrics = _compute_progress(
                goal.baseline_tco2e, goal.target_tco2e,
                report.total_kgco2e / 1000,
                goal.target_year, goal.baseline_year,
            )
            result.update({
                "goal_framework":   goal.framework,
                "target_year":      goal.target_year,
                "target_tco2e":     goal.target_tco2e,
                "trajectory":       metrics["trajectory"],
                "reduction_achieved_pct": metrics["reduction_achieved_pct"],
                "on_track":         metrics["on_track"],
            })
        return result

    a = latest_metrics(company_a_id)
    b = latest_metrics(company_b_id)

    winner = None
    if "total_tco2e" in a and "total_tco2e" in b:
        winner = company_a_id if a["total_tco2e"] <= b["total_tco2e"] else company_b_id

    return {
        "company_a":          a,
        "company_b":          b,
        "lower_footprint_id": winner,
        "delta_tco2e":        round(
            abs(a.get("total_tco2e", 0) - b.get("total_tco2e", 0)), 4
        ),
    }


@router.get("/frameworks", summary="List decarbonization frameworks")
def list_frameworks():
    """Reference data for decarbonization frameworks."""
    return {
        "frameworks": [
            {
                "id": "SBTi",
                "name": "Science Based Targets initiative (1.5°C)",
                "required_annual_reduction_pct": 4.2,
                "description": "Absolute reduction aligned with IPCC 1.5°C pathway",
                "url": "https://sciencebasedtargets.org",
            },
            {
                "id": "Paris 1.5°C",
                "name": "Paris Agreement 1.5°C",
                "required_annual_reduction_pct": 7.6,
                "description": "45% reduction by 2030 vs 2010 baseline",
                "url": "https://unfccc.int",
            },
            {
                "id": "Net Zero 2050",
                "name": "Net Zero by 2050",
                "required_annual_reduction_pct": 3.3,
                "description": "IPCC net zero by mid-century pathway",
                "url": "https://www.iea.org/reports/net-zero-by-2050",
            },
            {
                "id": "Custom",
                "name": "Custom target",
                "required_annual_reduction_pct": None,
                "description": "User-defined reduction target and timeline",
            },
        ]
    }
