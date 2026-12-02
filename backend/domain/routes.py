from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import detail,scans,slices,templates,witness
from domain.contracts import Code,ColumnWitness,Projection,ScanEntry

router=APIRouter()


@router.get("/form-editions/{code}")
def layout(code:Code,_=Depends(allow())):
    with transaction() as conn:
        return templates.layout(conn,code)


@router.post("/scan-sheets",status_code=201)
def create(body:ScanEntry,user=Depends(allow("admin","operator"))):
    with transaction() as conn:
        return scans.create(conn,body,user["id"])


@router.get("/scan-sheets/{code}")
def read(code:Code,_=Depends(allow())):
    with transaction() as conn:
        return detail.report(conn,code)


@router.post("/scan-sheets/{code}/slices",status_code=201)
def ingest(code:Code,body:Projection,user=Depends(allow("admin","operator"))):
    with transaction() as conn:
        return slices.ingest(conn,code,body,user["id"])


@router.post("/scan-sheets/{code}/diagnose",status_code=202)
def inspect(code:Code,user=Depends(allow("admin","operator"))):
    with transaction() as conn:
        return scans.submit(conn,code,user["id"])


@router.post("/scan-sheets/{code}/witness",status_code=201)
def mark(code:Code,body:ColumnWitness,user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.record(conn,code,body,user["id"])


@router.post("/scan-sheets/{code}/release")
def close(code:Code,user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.release(conn,code,user["id"])
