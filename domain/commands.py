"""Operations exposed to the HTTP and local CLI dispatchers."""
from domain import plate, copy, reading, ticket, verdict

OPERATIONS = {
    'enter-transcription': (reading.create, ("admin", "operator")),
    'file-glyph-review': (verdict.create, ("admin", "operator")),
    'glyph-evidence-shortlist': (ticket.shortlist, ("admin", "operator", "viewer")),
    'history-copy': (copy.history, ("admin", "operator")),
    'history-plate': (plate.history, ("admin", "operator")),
    'history-reading': (reading.history, ("admin", "operator")),
    'history-ticket': (ticket.history, ("admin", "operator")),
    'history-verdict': (verdict.history, ("admin", "operator")),
    'hold-plate': (plate.change, ("admin",)),
    'list-copy': (copy.list_records, ("admin", "operator", "viewer")),
    'list-plate': (plate.list_records, ("admin", "operator", "viewer")),
    'list-reading': (reading.list_records, ("admin", "operator", "viewer")),
    'list-ticket': (ticket.list_records, ("admin", "operator", "viewer")),
    'list-verdict': (verdict.list_records, ("admin", "operator", "viewer")),
    'log-rubbing': (copy.create, ("admin", "operator")),
    'open-glyph-ticket': (ticket.create, ("admin", "operator")),
    'plate-grid': (plate.grid, ("admin", "operator", "viewer")),
    'print-glyph-review': (verdict.candidate_readings, ("admin", "operator", "viewer")),
    'recall-rubbing': (copy.change, ("admin",)),
    'register-plate': (plate.create, ("admin", "operator")),
    'rubbing-lineage': (copy.lineage, ("admin", "operator", "viewer")),
    'verify-glyph-cell': (reading.by_cell, ("admin", "operator", "viewer")),
}

NO_REPLAY = ('glyph-evidence-shortlist', 'history-copy', 'history-plate', 'history-reading', 'history-ticket', 'history-verdict', 'list-copy', 'list-plate', 'list-reading', 'list-ticket', 'list-verdict', 'plate-grid', 'print-glyph-review', 'rubbing-lineage', 'verify-glyph-cell')
