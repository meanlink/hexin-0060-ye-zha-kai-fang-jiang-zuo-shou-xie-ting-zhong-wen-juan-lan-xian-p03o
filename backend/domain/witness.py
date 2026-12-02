from core.errors import DomainError
from domain import scans


def record(conn,code,body,actor):
    parent=scans.find(conn,code,lock=True)
    if parent["state"]!="review" or parent["operator_id"]==actor:
        raise DomainError(409,"Column marks require an independent reviewer")
    target=conn.execute("SELECT * FROM repair_flags WHERE scan_code=%s AND column_no=%s",(code,body.column_no)).fetchone()
    if target is None:
        raise DomainError(404,"Scan has no flag for this column")
    pixel=body.restamped_pixel
    if target["diagnosis"]=="ink_crossing":
        if pixel is not None or not body.ink_preserved:
            raise DomainError(409,"Crossing pen strokes must be preserved and this column cannot be redrawn")
    elif pixel is None or abs(pixel-target["pixel_suggestion"])>2 or not body.ink_preserved:
        raise DomainError(409,"Redrawn or checked marks must match template coordinates")
    return conn.execute(
        "INSERT INTO column_witnesses(scan_code,column_no,restamped_pixel,ink_preserved,witnessed_by) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING *",(code,body.column_no,pixel,body.ink_preserved,actor),
    ).fetchone()


def release(conn,code,actor):
    row=scans.find(conn,code,lock=True)
    if row["state"]!="review" or actor==row["operator_id"]:
        raise DomainError(409,"Only independent witnesses can release reconstructed columns")
    incomplete=conn.execute(
        "SELECT 1 FROM repair_flags f LEFT JOIN column_witnesses w USING(scan_code,column_no) "
        "WHERE f.scan_code=%s AND w.witnessed_by IS NULL",(code,),
    ).fetchone()
    if incomplete:
        raise DomainError(409,"Every assessed column needs a preservation witness")
    return conn.execute(
        "UPDATE questionnaire_scans SET state='accepted',accepted_by=%s WHERE code=%s RETURNING *",(actor,code),
    ).fetchone()
