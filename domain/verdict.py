"""双人校订票."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM rubbing_reviews WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 双人校订票", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('ticket')
    if 'ticket' in body:
        if type(criterion) is not str:
            raise BusinessError("ticket has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM rubbing_reviews WHERE "ticket"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM rubbing_reviews WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM rubbing_reviews_revisions "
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
    ticket = body.get('ticket')
    if type(ticket) is not str or not conn.execute(
        "SELECT 1 FROM glyph_tickets WHERE record_id=?", (ticket,),
    ).fetchone():
        raise BusinessError("Unknown ticket", 422, code="reference")
    compose = body.get('compose')
    if compose not in ('literals', 'counts'):
        raise BusinessError("compose is outside its supported vocabulary", 400, code="input")
    source_count = body.get('source_count')
    if type(source_count) is not int or not 2 <= source_count <= 8:
        raise BusinessError("source_count must be an integer in 2–8", 400, code="input")
    if type(body.get('reviewed_by')) is not str:
        raise BusinessError("reviewed_by must be text", 400, code="input")
    reviewed_by = body['reviewed_by'].strip()
    if not 2 <= len(reviewed_by) <= 40:
        raise BusinessError("reviewed_by length outside 2–40", 400, code="input")
    values = dict(ticket=ticket, compose=compose, source_count=source_count, reviewed_by=reviewed_by)
    previous = conn.execute("SELECT * FROM rubbing_reviews WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO rubbing_reviews ("record_id", "ticket", "compose", "source_count", "reviewed_by") VALUES (?, ?, ?, ?, ?)',
        (record_id, ticket, compose, source_count, reviewed_by),
    )
    return get(conn, record_id)


from collections import Counter
from domain import ticket

def review_set(conn,value):
    query=ticket.get(conn,value['ticket'])
    sources,version=ticket.collect(conn,query)
    if len(sources)<value['source_count']:
        raise BusinessError('Too few independent rubbing matrices',code='need_sources')
    return sources,version

def validate(conn,value):
    review_set(conn,value)

def candidate_readings(conn,body,role):
    review=get(conn,body.get('record_id'))
    sources,plate_revision=review_set(conn,review)
    votes=Counter(row['glyph'] for row in sources)
    ranked=sorted(votes.items(),key=lambda row:(-row[1],row[0]))
    concise=[{'glyph':glyph,'independent_count':count} for glyph,count in ranked]
    return {'alternatives':concise,'evidence':sources if review['compose']=='literals' else [],
            'agreement':'disputed' if len(votes)>1 else 'unanimous','plate_revision':plate_revision,
            'review_revision':review['revision']}
