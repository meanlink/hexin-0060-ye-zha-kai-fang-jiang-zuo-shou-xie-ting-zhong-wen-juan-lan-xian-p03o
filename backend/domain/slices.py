from core.errors import DomainError
from domain.scans import find


def ingest(conn,code,body,actor):
    row=find(conn,code,lock=True)
    if row["state"]!="recording" or row["operator_id"]!=actor:
        raise DomainError(409,"Projection estimates cannot be added after submission")
    if not conn.execute(
        "SELECT 1 FROM column_marks WHERE edition=%s AND column_no=%s",(row["edition"],body.column_no),
    ).fetchone():
        raise DomainError(409,"Scanned line is outside this form edition")
    return conn.execute(
        "INSERT INTO line_projections(scan_code,edition,column_no,edge_count,interruption_pct,top_shift,bottom_shift) "
        "VALUES (%(code)s,%(edition)s,%(column_no)s,%(edge_count)s,%(interruption_pct)s,%(top_shift)s,%(bottom_shift)s) RETURNING *",
        {"code":code,"edition":row["edition"],**body.model_dump()},
    ).fetchone()


def ordered(conn,code):
    return conn.execute(
        "SELECT p.*,m.expected_pixel FROM line_projections p JOIN column_marks m USING(edition,column_no) "
        "WHERE scan_code=%s ORDER BY column_no",(code,),
    ).fetchall()
