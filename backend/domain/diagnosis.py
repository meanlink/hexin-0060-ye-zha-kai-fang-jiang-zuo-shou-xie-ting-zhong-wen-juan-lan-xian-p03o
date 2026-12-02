from core.errors import DomainError
from domain import linear_margin,scans,slices


def assess(conn,code):
    scan=scans.find(conn,code,lock=True)
    if scan["state"]!="queued":
        raise DomainError(409,"Submitted slices are no longer available")
    library=conn.execute("SELECT * FROM line_anchors ORDER BY code LIMIT 300").fetchall()
    records=slices.ordered(conn,code)
    result={}
    for item,(label,probability) in zip(records,linear_margin.infer(library,records),strict=True):
        pixel=None if label=="ink_crossing" else item["expected_pixel"]
        conn.execute(
            "INSERT INTO repair_flags(scan_code,column_no,diagnosis,pixel_suggestion,margin) VALUES (%s,%s,%s,%s,%s)",
            (code,item["column_no"],str(label),pixel,float(probability)),
        )
        result[str(item["column_no"])]=str(label)
    conn.execute("UPDATE questionnaire_scans SET state='review' WHERE code=%s",(code,))
    return {"scan_code":code,"training_rows":len(library),"diagnoses":result}
