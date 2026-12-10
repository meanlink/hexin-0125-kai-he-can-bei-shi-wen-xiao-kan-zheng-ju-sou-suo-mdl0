from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class TicketTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('open-glyph-ticket', {'record_id': 'TKT-8-other', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'operator', self.database)
        contains(self, result, {'record_id': 'TKT-8-other', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65})

    def test_source_replay_is_idempotent(self):
        result = invoke('open-glyph-ticket', {'record_id': 'TKT-8-other', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('open-glyph-ticket', {'record_id': 'TKT-8-other', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-glyph-ticket', {'record_id': False, 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-glyph-ticket', {'record_id': 'TKT-8-other-denied', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_mask_disallows_arbitrary_symbols(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-glyph-ticket', {'record_id': 'mask_disallows_arbitrary_symbols', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '-', 'minimum_quality': 60}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'mask')

    def test_known_text_has_no_question_to_resolve(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-glyph-ticket', {'record_id': 'known_text_has_no_question_to_resolve', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '榮', 'minimum_quality': 60}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'known')

    def test_position_must_stay_on_plate(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-glyph-ticket', {'record_id': 'position_must_stay_on_plate', 'plate': 'ST-L3', 'line': 7, 'column_no': 26, 'mask': '????', 'minimum_quality': 60}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'cell')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-ticket', {'record_id': 'TKT-8-other'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('open-glyph-ticket', {'record_id': 'TKT-8-other', 'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}, 'operator', self.database)
        contains(self, result, {'record_id': 'TKT-8-other', 'revision': 1})
        result = invoke('history-ticket', {'record_id': 'TKT-8-other'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'plate': 'ST-L3', 'line': 7, 'column_no': 8, 'mask': '????', 'minimum_quality': 65}}]})
        result = invoke('history-ticket', {'record_id': 'TKT-8-other', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-ticket', {'plate': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-ticket', {'plate': 'ST-L3', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-ticket', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-ticket', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

