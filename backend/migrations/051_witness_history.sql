CREATE TABLE column_witness_history (
    scan_code text NOT NULL,
    column_no smallint NOT NULL,
    restamped_pixel integer,
    ink_preserved boolean NOT NULL,
    witnessed_by bigint NOT NULL,
    witnessed_version bigint NOT NULL,
    witnessed_diagnosis text,
    witnessed_pixel_suggestion integer,
    invalidated boolean NOT NULL DEFAULT false,
    invalidated_reason text,
    superseded_at timestamptz NOT NULL DEFAULT now(),
    superseded_reason text NOT NULL,
    PRIMARY KEY(scan_code, column_no, superseded_at)
);
