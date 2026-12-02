import logging

from core.errors import DomainError, Superseded
from core.jobs import enqueue
from domain import diagnosis, scans, training

log = logging.getLogger(__name__)

OPEN_STATES = ("rechecking", "recheck_failed")


def _flag(conn, code, column):
    return conn.execute(
        "SELECT * FROM repair_flags WHERE scan_code=%s AND column_no=%s", (code, column)
    ).fetchone()


def apply(conn, code, *, queued_version=None):
    """Reapply the active sample labels to one scan's flags.

    The scan row must already be locked by the caller. ``queued_version`` is the
    version a worker job was queued for; when a later correction has advanced
    the samples the job is declared superseded and leaves the scan untouched.
    """
    current = training.current_version(conn, share=True)
    if queued_version is not None and int(queued_version) < current:
        raise Superseded(int(queued_version))

    _library, records, labels = diagnosis.run_model(conn, code)
    changed, reverify = [], []
    for item, (label, margin) in zip(records, labels, strict=True):
        column = item["column_no"]
        pixel = None if label == "ink_crossing" else item["expected_pixel"]
        old = _flag(conn, code, column)
        if old is None:
            conn.execute(
                "INSERT INTO repair_flags(scan_code,column_no,diagnosis,pixel_suggestion,margin,"
                "training_version) VALUES (%s,%s,%s,%s,%s,%s)",
                (code, column, label, pixel, margin, current),
            )
            continue

        same_permission = (old["diagnosis"] != "ink_crossing") == (label != "ink_crossing")
        same_target = old["pixel_suggestion"] == pixel
        if same_permission and same_target:
            conn.execute(
                "UPDATE repair_flags SET margin=%s, training_version=%s, reverify_required=false "
                "WHERE scan_code=%s AND column_no=%s",
                (margin, current, code, column),
            )
            continue

        conn.execute(
            "UPDATE repair_flags SET diagnosis=%s, pixel_suggestion=%s, margin=%s, "
            "training_version=%s, reverify_required=true, previous_diagnosis=%s, "
            "previous_pixel_suggestion=%s, previous_training_version=%s "
            "WHERE scan_code=%s AND column_no=%s",
            (label, pixel, margin, current, old["diagnosis"], old["pixel_suggestion"],
             old["training_version"], code, column),
        )
        changed.append(column)
        reverify.append(column)
        _retire_witness(conn, code, column)

    conn.execute(
        "UPDATE questionnaire_scans SET state='review', judged_version=%s WHERE code=%s", (current, code)
    )
    return {
        "scan_code": code,
        "training_version": current,
        "changed_columns": changed,
        "reverify_columns": reverify,
        "diagnoses": {
            str(item["column_no"]): label
            for item, (label, _margin) in zip(records, labels, strict=True)
        },
    }


def _retire_witness(conn, code, column):
    """Retire a witness whose redraw permission or target coordinate changed.

    A witness recorded against the old judgement stays valid when the new
    judgement permits the same kind of redraw at the same template coordinate;
    otherwise the supervisor has to look at that column again. The witness row
    itself is kept as the old judgement's evidence, only flagged invalid.
    """
    witness = conn.execute(
        "SELECT invalidated FROM column_witnesses WHERE scan_code=%s AND column_no=%s", (code, column)
    ).fetchone()
    if witness is None or witness["invalidated"]:
        return
    conn.execute(
        "UPDATE column_witnesses SET invalidated=true, invalidated_at=now(), "
        "invalidated_reason='Redraw permission or template coordinate changed after sample correction' "
        "WHERE scan_code=%s AND column_no=%s", (code, column)
    )


def rejudge(conn, code, payload_version):
    """Worker entry point for a correction-queued rejudgement."""
    current = training.current_version(conn, share=True)
    if int(payload_version) < current:
        raise Superseded(int(payload_version))
    scan = scans.find(conn, code, lock=True)
    if scan["state"] not in OPEN_STATES:
        # Signed off before this rejudgement started: keep the old judgement.
        return {"scan_code": code, "training_version": current, "superseded": True}
    return apply(conn, code, queued_version=payload_version)


def requeue(conn, code, actor, *, reason="Training samples were corrected"):
    """Queue one scan for a fresh judgement against the active samples."""
    version = training.current_version(conn, share=True)
    job = enqueue(conn, "recheck-columns", {"code": code, "training_version": version})
    conn.execute(
        "UPDATE questionnaire_scans SET state='rechecking', job_id=%s WHERE code=%s", (job["id"], code)
    )
    log.info("Scan %s queued for rejudgement at training version %s (%s)", code, version, reason)
    return job


def fail(conn, code):
    """Mark a rejudgement that could not finish as retryable."""
    row = conn.execute("SELECT state FROM questionnaire_scans WHERE code=%s", (code,)).fetchone()
    if row is None or row["state"] != "rechecking":
        return False
    conn.execute(
        "UPDATE questionnaire_scans SET state='recheck_failed' WHERE code=%s AND state='rechecking'", (code,)
    )
    return True


def retry(conn, code, actor):
    scan = scans.find(conn, code, lock=True)
    if scan["state"] != "recheck_failed":
        raise DomainError(409, "Only a failed rejudgement can be retried")
    return requeue(conn, code, actor, reason="Rejudgement retry")
