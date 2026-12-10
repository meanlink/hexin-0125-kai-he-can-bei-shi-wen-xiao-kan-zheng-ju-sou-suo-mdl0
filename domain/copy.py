"""拓片母本."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM rubbings WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 拓片母本", 404, code="not_found")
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
        rows = conn.execute('SELECT * FROM rubbings WHERE "plate"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM rubbings WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM rubbings_revisions "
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
    if type(body.get('matrix')) is not str:
        raise BusinessError("matrix must be text", 400, code="input")
    matrix = body['matrix'].strip()
    if not 2 <= len(matrix) <= 50:
        raise BusinessError("matrix length outside 2–50", 400, code="input")
    line_first = body.get('line_first')
    if type(line_first) is not int or not 1 <= line_first <= 200:
        raise BusinessError("line_first must be an integer in 1–200", 400, code="input")
    line_last = body.get('line_last')
    if type(line_last) is not int or not 1 <= line_last <= 200:
        raise BusinessError("line_last must be an integer in 1–200", 400, code="input")
    quality = body.get('quality')
    if type(quality) is not int or not 0 <= quality <= 100:
        raise BusinessError("quality must be an integer in 0–100", 400, code="input")
    state = body.get('state')
    if state not in ('public', 'recalled'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    values = dict(plate=plate, matrix=matrix, line_first=line_first, line_last=line_last, quality=quality, state=state)
    previous = conn.execute("SELECT * FROM rubbings WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO rubbings ("record_id", "plate", "matrix", "line_first", "line_last", "quality", "state") VALUES (?, ?, ?, ?, ?, ?, ?)',
        (record_id, plate, matrix, line_first, line_last, quality, state),
    )
    return get(conn, record_id)


from domain import plate

def validate(conn,value):
    frame=plate.get(conn,value['plate'])
    if frame['state']!='open' or value['state']!='public':
        raise BusinessError('Rubbing intake is not public',422,code='state')
    if not 1<=value['line_first']<=value['line_last']<=frame['lines']:
        raise BusinessError('Rubbing lies outside the original panel',422,code='coverage')
    if value['quality']<35:
        raise BusinessError('Mark unreadable images for re-capture',422,code='quality')

def lineage(conn,body,role):
    source=get(conn,body.get('record_id'))
    siblings=conn.execute('SELECT record_id FROM rubbings WHERE plate=? AND matrix=? AND state=? ORDER BY record_id',
         (source['plate'],source['matrix'],'public')).fetchall()
    return {'matrix':source['matrix'],'copies':[row['record_id'] for row in siblings],
            'coverage':[source['line_first'],source['line_last']],'revision':source['revision']}


def change(conn, body, role):
    current = get(conn, body.get('record_id'))
    revision = body.get('expected')
    if type(revision) is not int or revision != current['revision']:
        raise BusinessError('Source revision does not match', code='stale')
    if current['state'] == 'recalled':
        return current
    if current['state'] != 'public':
        raise BusinessError('This state does not allow the transition', code='state')
    conn.execute('UPDATE rubbings SET state=?,revision=revision+1 WHERE record_id=?',
                 ('recalled', current['record_id']))
    return get(conn, current['record_id'])
