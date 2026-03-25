"""Reports — /api/v1/reports"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.database.models import (
    get_db, FootprintReportORM, FootprintReportRead
)

router = APIRouter()


@router.get("/{report_id}", response_model=FootprintReportRead)
def get_report(report_id: str, db: Session = Depends(get_db)):
    r = db.query(FootprintReportORM).filter(FootprintReportORM.id == report_id).first()
    if not r:
        raise HTTPException(404, "Report not found")
    return r


@router.get("/company/{company_id}", response_model=list[FootprintReportRead])
def get_company_reports(company_id: str, db: Session = Depends(get_db)):
    return (
        db.query(FootprintReportORM)
        .filter(FootprintReportORM.company_id == company_id)
        .order_by(FootprintReportORM.reporting_year.desc())
        .all()
    )


@router.patch("/{report_id}/status")
def update_report_status(
    report_id: str,
    status: str,
    db: Session = Depends(get_db),
):
    if status not in ("draft", "submitted", "verified"):
        raise HTTPException(422, "status must be draft|submitted|verified")
    r = db.query(FootprintReportORM).filter(FootprintReportORM.id == report_id).first()
    if not r:
        raise HTTPException(404, "Report not found")
    r.status = status
    db.commit()
    return {"id": report_id, "status": status}
