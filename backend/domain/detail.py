from domain.scans import find


def report(conn,code):
    header=find(conn,code)
    marks=conn.execute(
        "SELECT f.*,w.restamped_pixel,w.ink_preserved FROM repair_flags f LEFT JOIN column_witnesses w "
        "USING(scan_code,column_no) WHERE f.scan_code=%s ORDER BY column_no",(code,),
    ).fetchall()
    return {"header":header,"column_marks":marks}
