from domain.scans import find


def report(conn, code):
    header = find(conn, code)
    marks = conn.execute(
        "SELECT f.*,w.restamped_pixel,w.ink_preserved,w.witnessed_by,w.witnessed_version,"
        "w.witnessed_diagnosis,w.witnessed_pixel_suggestion,w.invalidated AS witness_invalidated,"
        "w.invalidated_reason "
        "FROM repair_flags f LEFT JOIN column_witnesses w USING(scan_code,column_no) "
        "WHERE f.scan_code=%s ORDER BY column_no", (code,),
    ).fetchall()
    history = conn.execute(
        "SELECT column_no,restamped_pixel,ink_preserved,witnessed_by,witnessed_version,"
        "witnessed_diagnosis,witnessed_pixel_suggestion,invalidated,invalidated_reason,"
        "superseded_reason,superseded_at "
        "FROM column_witness_history WHERE scan_code=%s ORDER BY column_no,superseded_at", (code,),
    ).fetchall()
    awaiting = [
        row["column_no"] for row in marks
        if row["reverify_required"] or (row["witnessed_by"] is not None and row["witness_invalidated"])
    ]
    return {
        "header": header,
        "column_marks": marks,
        "reverify_columns": awaiting,
        "earlier_witnesses": history,
    }
