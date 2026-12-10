"""原碑版面."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM stone_plates WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 原碑版面", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('serial')
    if 'serial' in body:
        if type(criterion) is not str:
            raise BusinessError("serial has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM stone_plates WHERE "serial"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM stone_plates WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM stone_plates_revisions "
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
    if type(body.get('serial')) is not str:
        raise BusinessError("serial must be text", 400, code="input")
    serial = body['serial'].strip()
    if not 3 <= len(serial) <= 40:
        raise BusinessError("serial length outside 3–40", 400, code="input")
    lines = body.get('lines')
    if type(lines) is not int or not 1 <= lines <= 200:
        raise BusinessError("lines must be an integer in 1–200", 400, code="input")
    columns = body.get('columns')
    if type(columns) is not int or not 1 <= columns <= 200:
        raise BusinessError("columns must be an integer in 1–200", 400, code="input")
    period = body.get('period')
    if period not in ('song', 'ming', 'qing'):
        raise BusinessError("period is outside its supported vocabulary", 400, code="input")
    state = body.get('state')
    if state not in ('open', 'hidden'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    values = dict(serial=serial, lines=lines, columns=columns, period=period, state=state)
    previous = conn.execute("SELECT * FROM stone_plates WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO stone_plates ("record_id", "serial", "lines", "columns", "period", "state") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, serial, lines, columns, period, state),
    )
    return get(conn, record_id)


def validate(conn,value):
    if value['state']!='open':
        raise BusinessError('Closed sources require an intake review',422,code='state')
    if value['lines']*value['columns']>5000:
        raise BusinessError('Divide a large inscription into panels',422,code='panel')

def grid(conn,body,role):
    plate=get(conn,body.get('record_id'))
    if plate['state']!='open':
        raise BusinessError('Inscription is on hold',code='hidden')
    return {'rows':plate['lines'],'columns':plate['columns'],'period':plate['period'],'revision':plate['revision']}


def change(conn, body, role):
    current = get(conn, body.get('record_id'))
    revision = body.get('expected')
    if type(revision) is not int or revision != current['revision']:
        raise BusinessError('Source revision does not match', code='stale')
    if current['state'] == 'hidden':
        return current
    if current['state'] != 'open':
        raise BusinessError('This state does not allow the transition', code='state')
    conn.execute('UPDATE stone_plates SET state=?,revision=revision+1 WHERE record_id=?',
                 ('hidden', current['record_id']))
    return get(conn, current['record_id'])
