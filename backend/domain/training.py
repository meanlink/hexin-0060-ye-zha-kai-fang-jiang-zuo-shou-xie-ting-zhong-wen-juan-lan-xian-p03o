import logging

from core.errors import DomainError
from core.jobs import enqueue

log = logging.getLogger(__name__)

LABELS = ("clean", "skew", "ink_crossing")
REJUDGEABLE_STATES = ("queued", "review", "rechecking", "recheck_failed")


def current_version(conn, *, update=False, share=False):
    if update:
        suffix = " FOR UPDATE"
    elif share:
        suffix = " FOR SHARE"
    else:
        suffix = ""
    row = conn.execute(f"SELECT version FROM training_state WHERE id=1{suffix}").fetchone()
    return int(row["version"]) if row else 0


def samples(conn):
    return conn.execute(
        "SELECT code, edge_count, interruption_pct, top_shift, bottom_shift, label, "
        "revision, corrected_at FROM line_anchors ORDER BY code"
    ).fetchall()


def correct(conn, corrections, actor):
    """Correct one or more training-sample labels and requeue open scans.

    One call advances the sample version once, no matter how many labels change.
    Every submitted scan that has not been signed off is queued for rejudgement
    against the newest sample set. Signed-off scans keep their original
    judgement and witnesses untouched.

    Lock order is training_state then questionnaire_scans. A sign-off takes the
    same order, so a correction and a sign-off that arrive together settle by
    which transaction reaches the scan row first: signed-off scans drop out of
    the requeue, while everything still open moves to rechecking and waits for
    the new judgement before it can be signed.
    """
    latest = {}
    for item in corrections:
        latest[item["code"]] = item["label"]

    if not latest:
        raise DomainError(400, "At least one training-sample correction is required")

    version = current_version(conn, update=True)
    changes = []
    for code, label in latest.items():
        if label not in LABELS:
            raise DomainError(400, "Unknown training label")
        anchor = conn.execute("SELECT code, label FROM line_anchors WHERE code=%s", (code,)).fetchone()
        if anchor is None:
            raise DomainError(404, "Training sample was not found")
        if anchor["label"] == label:
            continue
        changes.append({"code": code, "previous_label": anchor["label"], "label": label})

    if not changes:
        return {
            "changed": False,
            "version": version,
            "training_version": version,
            "corrected": [],
            "rescanned": [],
            "jobs": [],
        }

    for change in changes:
        conn.execute(
            "UPDATE line_anchors SET label=%s, revision=revision+1, corrected_at=now() WHERE code=%s",
            (change["label"], change["code"]),
        )

    previous = version
    version += 1
    conn.execute("UPDATE training_state SET version=%s, revised_at=now() WHERE id=1", (version,))

    candidates = conn.execute(
        "SELECT code FROM questionnaire_scans WHERE state = ANY(%s) ORDER BY code",
        (list(REJUDGEABLE_STATES),),
    ).fetchall()

    rescanned, job_ids = [], []
    for candidate in candidates:
        code = candidate["code"]
        # Re-read the state after the row lock: a sign-off that committed first
        # leaves an accepted scan whose old judgement and witnesses are kept.
        locked = conn.execute(
            "SELECT code FROM questionnaire_scans WHERE code=%s AND state = ANY(%s) FOR UPDATE",
            (code, list(REJUDGEABLE_STATES)),
        ).fetchone()
        if locked is None:
            continue
        job = enqueue(conn, "recheck-columns", {"code": code, "training_version": version})
        conn.execute(
            "UPDATE questionnaire_scans SET state='rechecking', job_id=%s WHERE code=%s",
            (job["id"], code),
        )
        rescanned.append(code)
        job_ids.append(job["id"])

    log.info("Training samples corrected to version %s by %s; requeued %s scans",
             version, actor, len(rescanned))
    return {
        "changed": True,
        "version": version,
        "training_version": version,
        "previous_version": previous,
        "corrected": changes,
        "rescanned": rescanned,
        "jobs": job_ids,
    }
