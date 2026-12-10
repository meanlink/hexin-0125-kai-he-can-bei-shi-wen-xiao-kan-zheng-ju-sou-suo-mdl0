from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class VerdictTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('file-glyph-review', {'record_id': 'V-17-other', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'operator', self.database)
        contains(self, result, {'record_id': 'V-17-other', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'})

    def test_source_replay_is_idempotent(self):
        result = invoke('file-glyph-review', {'record_id': 'V-17-other', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('file-glyph-review', {'record_id': 'V-17-other', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-glyph-review', {'record_id': False, 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-glyph-review', {'record_id': 'V-17-other-denied', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_reprinted_matrix_does_not_add_independence(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-glyph-review', {'record_id': 'reprinted_matrix_does_not_add_independence', 'ticket': 'TKT-8', 'compose': 'literals', 'source_count': 3, 'reviewed_by': '微芒'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'need_sources')

    def test_single_source_not_enough(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-glyph-review', {'record_id': 'single_source_not_enough', 'ticket': 'TKT-8', 'compose': 'literals', 'source_count': 1, 'reviewed_by': '微芒'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_reviewer_required(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-glyph-review', {'record_id': 'reviewer_required', 'ticket': 'TKT-8', 'compose': 'literals', 'source_count': 2, 'reviewed_by': ''}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-verdict', {'record_id': 'V-17-other'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('file-glyph-review', {'record_id': 'V-17-other', 'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}, 'operator', self.database)
        contains(self, result, {'record_id': 'V-17-other', 'revision': 1})
        result = invoke('history-verdict', {'record_id': 'V-17-other'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'ticket': 'TKT-8', 'compose': 'counts', 'source_count': 2, 'reviewed_by': '微芒'}}]})
        result = invoke('history-verdict', {'record_id': 'V-17-other', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-verdict', {'ticket': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-verdict', {'ticket': 'TKT-8', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-verdict', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-verdict', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

