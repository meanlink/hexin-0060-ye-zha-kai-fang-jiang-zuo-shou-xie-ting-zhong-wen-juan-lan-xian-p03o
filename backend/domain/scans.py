from core.errors import DomainError
from core.jobs import enqueue
from domain.templates import edition


def find(conn,code,*,lock=False):
    query="SELECT * FROM questionnaire_scans WHERE code=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(query,(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Questionnaire scan was not found")
    return row


def create(conn,body,actor):
    edition(conn,body.edition)
    return conn.execute(
        "INSERT INTO questionnaire_scans(code,edition,operator_id) VALUES (%s,%s,%s) RETURNING *",
        (body.code,body.edition,actor),
    ).fetchone()


def submit(conn,code,actor):
    row=find(conn,code,lock=True)
    if row["state"]!="recording" or row["operator_id"]!=actor:
        raise DomainError(409,"Only the scan owner may submit a recording scan")
    total=conn.execute("SELECT count(*) AS n FROM line_projections WHERE scan_code=%s",(code,)).fetchone()["n"]
    if total!=edition(conn,row["edition"])["required_columns"]:
        raise DomainError(409,"Every column in the paper edition needs its own scan slice")
    job=enqueue(conn,"inspect-columns",{"code":code})
    conn.execute("UPDATE questionnaire_scans SET state='queued',job_id=%s WHERE code=%s",(job["id"],code))
    return job
