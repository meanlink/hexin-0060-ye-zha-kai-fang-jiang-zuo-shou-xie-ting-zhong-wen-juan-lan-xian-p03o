from core.errors import DomainError


def edition(conn,code):
    row=conn.execute("SELECT * FROM form_editions WHERE code=%s",(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Questionnaire template was not found")
    return row


def layout(conn,code):
    form=edition(conn,code)
    rows=conn.execute("SELECT * FROM column_marks WHERE edition=%s ORDER BY column_no",(code,)).fetchall()
    return {"form":form,"marks":rows}
