CREATE TABLE questionnaire_scans (
    code text PRIMARY KEY,
    edition text NOT NULL REFERENCES form_editions(code),
    operator_id bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'recording' CHECK(state IN ('recording','queued','review','accepted')),
    job_id bigint REFERENCES jobs(id),
    accepted_by bigint REFERENCES users(id),
    UNIQUE(code,edition)
);
CREATE TABLE line_projections (
    scan_code text NOT NULL,
    edition text NOT NULL,
    column_no smallint NOT NULL,
    edge_count integer NOT NULL CHECK(edge_count BETWEEN 0 AND 100),
    interruption_pct double precision NOT NULL CHECK(interruption_pct BETWEEN 0 AND 100),
    top_shift integer NOT NULL CHECK(top_shift BETWEEN -40 AND 40),
    bottom_shift integer NOT NULL CHECK(bottom_shift BETWEEN -40 AND 40),
    PRIMARY KEY(scan_code,column_no),
    FOREIGN KEY(scan_code,edition) REFERENCES questionnaire_scans(code,edition),
    FOREIGN KEY(edition,column_no) REFERENCES column_marks(edition,column_no)
);
