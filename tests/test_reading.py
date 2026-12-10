from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class ReadingTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('enter-transcription', {'record_id': 'READ-C-other', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        contains(self, result, {'record_id': 'READ-C-other', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'})

    def test_source_replay_is_idempotent(self):
        result = invoke('enter-transcription', {'record_id': 'READ-C-other', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('enter-transcription', {'record_id': 'READ-C-other', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('enter-transcription', {'record_id': False, 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('enter-transcription', {'record_id': 'READ-C-other-denied', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_reverse_image_needs_review(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('enter-transcription', {'record_id': 'reverse_image_needs_review', 'copy': 'R-P4', 'line': 7, 'column_no': 8, 'glyph': '榮', 'certainty': 76, 'orientation': 'mirror'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'reading')

    def test_latin_code_not_a_glyph(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('enter-transcription', {'record_id': 'latin_code_not_a_glyph', 'copy': 'R-P4', 'line': 7, 'column_no': 8, 'glyph': 'xx', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'glyph')

    def test_line_not_present_in_rubbing(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('enter-transcription', {'record_id': 'line_not_present_in_rubbing', 'copy': 'R-P4', 'line': 3, 'column_no': 8, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'cell')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-reading', {'record_id': 'READ-C-other'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('enter-transcription', {'record_id': 'READ-C-other', 'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}, 'operator', self.database)
        contains(self, result, {'record_id': 'READ-C-other', 'revision': 1})
        result = invoke('history-reading', {'record_id': 'READ-C-other'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'copy': 'R-P4', 'line': 7, 'column_no': 9, 'glyph': '榮', 'certainty': 76, 'orientation': 'upright'}}]})
        result = invoke('history-reading', {'record_id': 'READ-C-other', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-reading', {'copy': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-reading', {'copy': 'R-P4', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-reading', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-reading', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

