from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class CopyTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('log-rubbing', {'record_id': 'R-P4-other', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        contains(self, result, {'record_id': 'R-P4-other', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'})

    def test_source_replay_is_idempotent(self):
        result = invoke('log-rubbing', {'record_id': 'R-P4-other', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('log-rubbing', {'record_id': 'R-P4-other', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-rubbing', {'record_id': False, 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-rubbing', {'record_id': 'R-P4-other-denied', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_rubbing_cannot_span_missing_rows(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-rubbing', {'record_id': 'rubbing_cannot_span_missing_rows', 'plate': 'ST-L3', 'matrix': 'MATRIX-D', 'line_first': 4, 'line_last': 16, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'coverage')

    def test_rubbing_coverage_must_increase(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-rubbing', {'record_id': 'rubbing_coverage_must_increase', 'plate': 'ST-L3', 'matrix': 'MATRIX-D', 'line_first': 13, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'coverage')

    def test_poor_capture_needs_retake(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-rubbing', {'record_id': 'poor_capture_needs_retake', 'plate': 'ST-L3', 'matrix': 'MATRIX-D', 'line_first': 4, 'line_last': 12, 'quality': 33, 'state': 'public'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'quality')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-copy', {'record_id': 'R-P4-other'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('log-rubbing', {'record_id': 'R-P4-other', 'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}, 'operator', self.database)
        contains(self, result, {'record_id': 'R-P4-other', 'revision': 1})
        result = invoke('history-copy', {'record_id': 'R-P4-other'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'plate': 'ST-L3', 'matrix': 'MATRIX-Z', 'line_first': 4, 'line_last': 12, 'quality': 80, 'state': 'public'}}]})
        result = invoke('history-copy', {'record_id': 'R-P4-other', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-copy', {'plate': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-copy', {'plate': 'ST-L3', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-copy', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-copy', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

