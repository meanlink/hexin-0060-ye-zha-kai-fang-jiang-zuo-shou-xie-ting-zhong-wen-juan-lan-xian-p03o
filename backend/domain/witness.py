from core.errors import DomainError
from domain import scans, training

WITNESSABLE_STATES = ("review", "rechecking", "recheck_failed")


def record(conn, code, body, actor):
    # Lock order: training state, then scan, matching corrections and
    # rejudgements, so a witness cannot slip in between a correction and its
    # rejudgement.
    training.current_version(conn, share=True)
    parent = scans.find(conn, code, lock=True)
    if parent["state"] not in WITNESSABLE_STATES or parent["operator_id"] == actor:
        raise DomainError(409, "Column marks require an independent reviewer")
    target = conn.execute(
        "SELECT * FROM repair_flags WHERE scan_code=%s AND column_no=%s", (code, body.column_no)
    ).fetchone()
    if target is None:
        raise DomainError(404, "Scan has no flag for this column")
    pixel = body.restamped_pixel
    if target["diagnosis"] == "ink_crossing":
        if pixel is not None or not body.ink_preserved:
            raise DomainError(409, "Crossing pen strokes must be preserved and this column cannot be redrawn")
    elif pixel is None or abs(pixel - target["pixel_suggestion"]) > 2 or not body.ink_preserved:
        raise DomainError(409, "Redrawn or checked marks must match template coordinates")
    _archive(conn, code, body.column_no, "Reviewer replaced the witness for this column")
    # Witnessing the current flag satisfies the re-verification request raised
    # by the sample correction that changed it.
    conn.execute(
        "UPDATE repair_flags SET reverify_required=false WHERE scan_code=%s AND column_no=%s",
        (code, body.column_no),
    )
    return conn.execute(
        "INSERT INTO column_witnesses(scan_code,column_no,restamped_pixel,ink_preserved,witnessed_by,"
        "witnessed_version,witnessed_diagnosis,witnessed_pixel_suggestion) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (code, body.column_no, pixel, body.ink_preserved, actor, target["training_version"],
         target["diagnosis"], target["pixel_suggestion"]),
    ).fetchone()


def _archive(conn, code, column, reason):
    """Move the live witness row to the history table before it is replaced."""
    row = conn.execute(
        "SELECT * FROM column_witnesses WHERE scan_code=%s AND column_no=%s", (code, column)
    ).fetchone()
    if row is None:
        return
    conn.execute(
        "INSERT INTO column_witness_history(scan_code,column_no,restamped_pixel,ink_preserved,"
        "witnessed_by,witnessed_version,witnessed_diagnosis,witnessed_pixel_suggestion,invalidated,"
        "invalidated_reason,superseded_reason) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (code, column, row["restamped_pixel"], row["ink_preserved"], row["witnessed_by"],
         row["witnessed_version"], row["witnessed_diagnosis"], row["witnessed_pixel_suggestion"],
         row["invalidated"], row["invalidated_reason"], reason),
    )
    conn.execute(
        "DELETE FROM column_witnesses WHERE scan_code=%s AND column_no=%s", (code, column)
    )


def release(conn, code, actor):
    # Serialise against corrections: whichever operation reaches the scan row
    # first decides the outcome, and a sign-off is refused while a rejudgement
    # is still pending.
    training.current_version(conn, share=True)
    row = scans.find(conn, code, lock=True)
    if row["state"] != "review" or actor == row["operator_id"]:
        raise DomainError(409, "Only independent witnesses can release reconstructed columns")
    incomplete = conn.execute(
        "SELECT 1 FROM repair_flags f LEFT JOIN column_witnesses w USING(scan_code,column_no) "
        "WHERE f.scan_code=%s AND (w.witnessed_by IS NULL OR w.invalidated) "
        "LIMIT 1", (code,),
    ).fetchone()
    if incomplete:
        raise DomainError(409, "Every assessed column needs a preservation witness")
    awaiting = conn.execute(
        "SELECT 1 FROM repair_flags WHERE scan_code=%s AND reverify_required LIMIT 1", (code,),
    ).fetchone()
    if awaiting:
        raise DomainError(409, "A column awaits supervisor re-verification after a sample correction")
    return conn.execute(
        "UPDATE questionnaire_scans SET state='accepted', accepted_by=%s, judged_version=%s "
        "WHERE code=%s RETURNING *", (actor, row["judged_version"], code),
    ).fetchone()
