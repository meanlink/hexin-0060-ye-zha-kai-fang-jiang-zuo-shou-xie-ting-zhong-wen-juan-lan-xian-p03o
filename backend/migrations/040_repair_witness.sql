CREATE TABLE column_witnesses (
    scan_code text NOT NULL,
    column_no smallint NOT NULL,
    restamped_pixel integer CHECK(restamped_pixel BETWEEN 100 AND 4000),
    ink_preserved boolean NOT NULL,
    witnessed_by bigint NOT NULL REFERENCES users(id),
    PRIMARY KEY(scan_code,column_no),
    FOREIGN KEY(scan_code,column_no) REFERENCES repair_flags(scan_code,column_no)
);
