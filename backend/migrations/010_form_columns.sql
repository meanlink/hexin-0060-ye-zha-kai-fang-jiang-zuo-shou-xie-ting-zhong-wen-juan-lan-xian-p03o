CREATE TABLE form_editions (
    code text PRIMARY KEY,
    lecture text NOT NULL,
    required_columns smallint NOT NULL CHECK(required_columns BETWEEN 2 AND 12)
);
CREATE TABLE column_marks (
    edition text NOT NULL REFERENCES form_editions(code),
    column_no smallint NOT NULL,
    expected_pixel integer NOT NULL CHECK(expected_pixel BETWEEN 100 AND 4000),
    PRIMARY KEY(edition,column_no),
    UNIQUE(edition,expected_pixel)
);
CREATE TABLE line_anchors (
    code text PRIMARY KEY,
    edge_count integer NOT NULL,
    interruption_pct double precision NOT NULL,
    top_shift integer NOT NULL,
    bottom_shift integer NOT NULL,
    label text NOT NULL CHECK(label IN ('clean','skew','ink_crossing'))
);
