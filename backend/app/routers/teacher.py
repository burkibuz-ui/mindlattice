from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import ClassOverviewOut, EdgeStatOut
from ..services import tutor
from .deps import require_teacher

router = APIRouter(prefix="/api/teacher", tags=["teacher"], dependencies=[Depends(require_teacher)])


@router.get("/overview", response_model=ClassOverviewOut)
def overview(db: Session = Depends(get_db)):
    return tutor.class_overview(db)


@router.get("/edges", response_model=list[EdgeStatOut])
def edges(min_support: int = Query(2, ge=1), db: Session = Depends(get_db)):
    return tutor.edge_report(db, min_support)
