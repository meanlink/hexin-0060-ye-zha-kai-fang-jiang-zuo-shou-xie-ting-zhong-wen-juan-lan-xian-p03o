ALTER TABLE jobs DROP CONSTRAINT IF EXISTS jobs_status_check;
ALTER TABLE jobs ADD CONSTRAINT jobs_status_check
    CHECK (status IN ('queued', 'succeeded', 'failed', 'superseded'));

ALTER TABLE questionnaire_scans DROP CONSTRAINT IF EXISTS questionnaire_scans_state_check;
ALTER TABLE questionnaire_scans ADD CONSTRAINT questionnaire_scans_state_check
    CHECK (state IN ('recording', 'queued', 'review', 'accepted', 'rechecking', 'recheck_failed'));
ALTER TABLE questionnaire_scans ADD COLUMN judged_version bigint;

CREATE TABLE training_state (
    id smallint PRIMARY KEY CHECK(id = 1),
    version bigint NOT NULL DEFAULT 0,
    revised_at timestamptz
);
INSERT INTO training_state(id, version) VALUES (1, 0) ON CONFLICT DO NOTHING;

ALTER TABLE line_anchors ADD COLUMN revision bigint NOT NULL DEFAULT 0;
ALTER TABLE line_anchors ADD COLUMN corrected_at timestamptz;

ALTER TABLE repair_flags ADD COLUMN training_version bigint NOT NULL DEFAULT 0;
ALTER TABLE repair_flags ADD COLUMN reverify_required boolean NOT NULL DEFAULT false;
ALTER TABLE repair_flags ADD COLUMN previous_diagnosis text;
ALTER TABLE repair_flags ADD COLUMN previous_pixel_suggestion integer;
ALTER TABLE repair_flags ADD COLUMN previous_training_version bigint;

ALTER TABLE column_witnesses ADD COLUMN witnessed_version bigint NOT NULL DEFAULT 0;
ALTER TABLE column_witnesses ADD COLUMN witnessed_diagnosis text;
ALTER TABLE column_witnesses ADD COLUMN witnessed_pixel_suggestion integer;
ALTER TABLE column_witnesses ADD COLUMN invalidated boolean NOT NULL DEFAULT false;
ALTER TABLE column_witnesses ADD COLUMN invalidated_at timestamptz;
ALTER TABLE column_witnesses ADD COLUMN invalidated_reason text;
