"""Companies CRUD — /api/v1/companies"""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.database.models import (
    get_db, CompanyORM, CompanyCreate, CompanyRead
)

router = APIRouter()


@router.post("/", response_model=CompanyRead, status_code=201)
def create_company(data: CompanyCreate, db: Session = Depends(get_db)):
    existing = db.query(CompanyORM).filter(CompanyORM.name == data.name).first()
    if existing:
        raise HTTPException(409, f"Company '{data.name}' already exists.")
    company = CompanyORM(id=str(uuid.uuid4()), **data.model_dump())
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@router.get("/", response_model=list[CompanyRead])
def list_companies(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(CompanyORM).offset(skip).limit(limit).all()


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(company_id: str, db: Session = Depends(get_db)):
    c = db.query(CompanyORM).filter(CompanyORM.id == company_id).first()
    if not c:
        raise HTTPException(404, "Company not found")
    return c


@router.delete("/{company_id}", status_code=204)
def delete_company(company_id: str, db: Session = Depends(get_db)):
    c = db.query(CompanyORM).filter(CompanyORM.id == company_id).first()
    if not c:
        raise HTTPException(404, "Company not found")
    db.delete(c)
    db.commit()
