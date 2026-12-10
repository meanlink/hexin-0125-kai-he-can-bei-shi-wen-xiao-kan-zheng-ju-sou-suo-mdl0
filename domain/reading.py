"""审读字形."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM glyph_readings WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 审读字形", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('copy')
    if 'copy' in body:
        if type(criterion) is not str:
            raise BusinessError("copy has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM glyph_readings WHERE "copy"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM glyph_readings WHERE record_id>? ORDER BY record_id LIMIT ?",
            (after, limit + 1),
        ).fetchall()
    return {"items": [dict(row) for row in rows[:limit]],
            "next": rows[limit - 1]["record_id"] if len(rows) > limit else None}


def history(conn, body, role):
    current = get(conn, body.get("record_id"))
    since, limit = body.get("after_revision", 0), body.get("limit", 25)
    if type(since) is not int or not 0 <= since <= current["revision"]:
        raise BusinessError("Revision cursor is out of range", 400, code="input")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("History limit must be in 1–100", 400, code="input")
    rows = conn.execute(
        "SELECT revision,snapshot,recorded_at FROM glyph_readings_revisions "
        "WHERE record_id=? AND revision>? ORDER BY revision LIMIT ?",
        (current["record_id"], since, limit + 1),
    ).fetchall()
    return {
        "record_id": current["record_id"], "revision": current["revision"],
        "history": [{"revision": row["revision"], "recorded_at": row["recorded_at"],
                      "snapshot": json.loads(row["snapshot"])} for row in rows[:limit]],
        "next_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
    }


def create(conn, body, role):
    record_id = body.get("record_id")
    if type(record_id) is not str or not 1 <= len(record_id.strip()) <= 64:
        raise BusinessError("record_id must identify the source record", 400, code="input")
    record_id = record_id.strip()
    copy = body.get('copy')
    if type(copy) is not str or not conn.execute(
        "SELECT 1 FROM rubbings WHERE record_id=?", (copy,),
    ).fetchone():
        raise BusinessError("Unknown copy", 422, code="reference")
    line = body.get('line')
    if type(line) is not int or not 1 <= line <= 200:
        raise BusinessError("line must be an integer in 1–200", 400, code="input")
    column_no = body.get('column_no')
    if type(column_no) is not int or not 1 <= column_no <= 200:
        raise BusinessError("column_no must be an integer in 1–200", 400, code="input")
    if type(body.get('glyph')) is not str:
        raise BusinessError("glyph must be text", 400, code="input")
    glyph = body['glyph'].strip()
    if not 1 <= len(glyph) <= 4:
        raise BusinessError("glyph length outside 1–4", 400, code="input")
    certainty = body.get('certainty')
    if type(certainty) is not int or not 0 <= certainty <= 100:
        raise BusinessError("certainty must be an integer in 0–100", 400, code="input")
    orientation = body.get('orientation')
    if orientation not in ('upright', 'mirror'):
        raise BusinessError("orientation is outside its supported vocabulary", 400, code="input")
    values = dict(copy=copy, line=line, column_no=column_no, glyph=glyph, certainty=certainty, orientation=orientation)
    previous = conn.execute("SELECT * FROM glyph_readings WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO glyph_readings ("record_id", "copy", "line", "column_no", "glyph", "certainty", "orientation") VALUES (?, ?, ?, ?, ?, ?, ?)',
        (record_id, copy, line, column_no, glyph, certainty, orientation),
    )
    return get(conn, record_id)


from domain import copy, plate

def validate(conn,value):
    source=copy.get(conn,value['copy'])
    grid=plate.get(conn,source['plate'])
    if source['state']!='public' or grid['state']!='open':
        raise BusinessError('The rubbing is unavailable',422,code='unavailable')
    if not source['line_first']<=value['line']<=source['line_last'] or value['column_no']>grid['columns']:
        raise BusinessError('Word is outside physical coverage',422,code='cell')
    glyph=value['glyph']
    if not all('㐀'<=letter<='鿿' for letter in glyph):
        raise BusinessError('Record CJK text or leave the field unidentified',422,code='glyph')
    if value['orientation']!='upright' or value['certainty']<45:
        raise BusinessError('Image needs orientation or human confirmation',422,code='reading')

def by_cell(conn,body,role):
    seen=get(conn,body.get('record_id'))
    source=copy.get(conn,seen['copy'])
    if source['state']!='public':
        raise BusinessError('Source was recalled',code='unavailable')
    return {'glyph':seen['glyph'],'cell':[seen['line'],seen['column_no']],
            'copy_revision':source['revision'],'reading_revision':seen['revision']}
