from core.errors import DomainError
from domain import linear_margin, scans, slices, training


def run_model(conn, code):
    """Run the border-line model for one scan against the active samples."""
    library = training.samples(conn)
    if not library:
        raise DomainError(409, "No training samples are available for judgement")
    records = slices.ordered(conn, code)
    labels = [(str(label), float(margin)) for label, margin in linear_margin.infer(library, records)]
    return library, records, labels


def assess(conn, code):
    # Take the training-state lock before the scan row, matching every other
    # path, so an in-flight sample correction serialises behind this judgement.
    version = training.current_version(conn, share=True)
    scan = scans.find(conn, code, lock=True)
    if scan["state"] != "queued":
        raise DomainError(409, "Submitted slices are no longer available")
    library, records, labels = run_model(conn, code)
    result = {}
    for item, (label, probability) in zip(records, labels, strict=True):
        pixel = None if label == "ink_crossing" else item["expected_pixel"]
        conn.execute(
            "INSERT INTO repair_flags(scan_code,column_no,diagnosis,pixel_suggestion,margin,"
            "training_version) VALUES (%s,%s,%s,%s,%s,%s)",
            (code, item["column_no"], label, pixel, probability, version),
        )
        result[str(item["column_no"])] = label
    conn.execute(
        "UPDATE questionnaire_scans SET state='review', judged_version=%s WHERE code=%s",
        (version, code),
    )
    return {"scan_code": code, "training_rows": len(library), "training_version": version,
            "diagnoses": result}
