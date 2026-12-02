CREATE TABLE repair_flags (
    scan_code text NOT NULL,
    column_no smallint NOT NULL,
    diagnosis text NOT NULL CHECK(diagnosis IN ('clean','skew','ink_crossing')),
    pixel_suggestion integer,
    margin double precision NOT NULL,
    PRIMARY KEY(scan_code,column_no),
    FOREIGN KEY(scan_code,column_no) REFERENCES line_projections(scan_code,column_no),
    CHECK((diagnosis='ink_crossing') = (pixel_suggestion IS NULL))
);
