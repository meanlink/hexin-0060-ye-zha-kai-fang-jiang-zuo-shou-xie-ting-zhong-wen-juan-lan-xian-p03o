def seed(conn):
    conn.execute(
        "INSERT INTO form_editions(code,lecture,required_columns) VALUES ('F-14','青园开放天文讲座',3) ON CONFLICT DO NOTHING"
    )
    for number,pixel in enumerate((340,650,1000),1):
        conn.execute("INSERT INTO column_marks(edition,column_no,expected_pixel) VALUES ('F-14',%s,%s) ON CONFLICT DO NOTHING",
                     (number,pixel))
    for label,edges,holes,top,bottom in (
        ("clean",8,3,1,2),("skew",12,8,17,-12),("ink_crossing",67,45,5,7),
    ):
        for change in range(-3,5):
            conn.execute(
                "INSERT INTO line_anchors(code,edge_count,interruption_pct,top_shift,bottom_shift,label) "
                "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (f"{label}-{change}",edges+change,holes+change/2,top+change,bottom-change,label),
            )
