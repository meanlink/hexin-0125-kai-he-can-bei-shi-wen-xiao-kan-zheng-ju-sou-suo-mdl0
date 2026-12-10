"""残字校勘位."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM glyph_tickets WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 残字校勘位", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('plate')
    if 'plate' in body:
        if type(criterion) is not str:
            raise BusinessError("plate has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM glyph_tickets WHERE "plate"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM glyph_tickets WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM glyph_tickets_revisions "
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
    plate = body.get('plate')
    if type(plate) is not str or not conn.execute(
        "SELECT 1 FROM stone_plates WHERE record_id=?", (plate,),
    ).fetchone():
        raise BusinessError("Unknown plate", 422, code="reference")
    line = body.get('line')
    if type(line) is not int or not 1 <= line <= 200:
        raise BusinessError("line must be an integer in 1–200", 400, code="input")
    column_no = body.get('column_no')
    if type(column_no) is not int or not 1 <= column_no <= 200:
        raise BusinessError("column_no must be an integer in 1–200", 400, code="input")
    if type(body.get('mask')) is not str:
        raise BusinessError("mask must be text", 400, code="input")
    mask = body['mask'].strip()
    if not 1 <= len(mask) <= 4:
        raise BusinessError("mask length outside 1–4", 400, code="input")
    minimum_quality = body.get('minimum_quality')
    if type(minimum_quality) is not int or not 1 <= minimum_quality <= 100:
        raise BusinessError("minimum_quality must be an integer in 1–100", 400, code="input")
    values = dict(plate=plate, line=line, column_no=column_no, mask=mask, minimum_quality=minimum_quality)
    previous = conn.execute("SELECT * FROM glyph_tickets WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO glyph_tickets ("record_id", "plate", "line", "column_no", "mask", "minimum_quality") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, plate, line, column_no, mask, minimum_quality),
    )
    return get(conn, record_id)


from domain import plate

def validate(conn,value):
    grid=plate.grid(conn,{'record_id':value['plate']},'viewer')
    if not 1<=value['line']<=grid['rows'] or value['column_no']>grid['columns']:
        raise BusinessError('Ticket exceeds inscription panel',422,code='cell')
    if not all(char=='?' or '㐀'<=char<='鿿' for char in value['mask']):
        raise BusinessError('Mask accepts CJK and question marks',422,code='mask')
    if '?' not in value['mask']:
        raise BusinessError('A correction ticket needs an unresolved position',422,code='known')

def collect(conn,query):
    grid=plate.grid(conn,{'record_id':query['plate']},'viewer')
    rows=conn.execute("""
        SELECT r.record_id, r.glyph, r.certainty, r.revision, s.matrix, s.quality, s.revision AS copy_revision
        FROM glyph_readings r JOIN rubbings s ON r.copy=s.record_id
        WHERE s.plate=? AND s.state='public' AND r.line=? AND r.column_no=? AND s.quality>=?
        ORDER BY r.certainty*s.quality DESC,r.record_id
    """,(query['plate'],query['line'],query['column_no'],query['minimum_quality'])).fetchall()
    ended=query['mask'].rstrip('?')
    known_by_matrix={}
    for row in rows:
        glyph=row['glyph']
        if len(glyph)>len(query['mask']) or len(glyph)<len(ended):
            continue
        if not all(mask=='?' or mask==letter for mask,letter in zip(query['mask'],glyph)):
            continue
        known_by_matrix.setdefault(row['matrix'],dict(row))
    return list(known_by_matrix.values()),grid['revision']

def shortlist(conn,body,role):
    query=get(conn,body.get('record_id'))
    matches,revision=collect(conn,query)
    return {'sources':matches,'plate_revision':revision}
