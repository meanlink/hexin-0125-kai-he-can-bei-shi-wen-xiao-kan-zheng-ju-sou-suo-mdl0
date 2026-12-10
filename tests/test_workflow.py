from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class WorkflowTests(ServiceCase):
    def test_current_result_with_lineage(self):
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('glyph-evidence-shortlist', {'record_id': 'TKT-8'}, 'viewer', self.database)
        contains(self, result, {'sources': [{'matrix': 'MATRIX-D', 'record_id': 'READ-D'}, {'matrix': 'MATRIX-V', 'record_id': 'READ-E'}]})
        result = invoke('verify-glyph-cell', {'record_id': 'READ-C'}, 'viewer', self.database)
        contains(self, result, {'glyph': '榮', 'cell': [7, 8]})
        result = invoke('plate-grid', {'record_id': 'ST-L3'}, 'viewer', self.database)
        contains(self, result, {'rows': 14, 'columns': 25})

    def test_source_transition_removes_dependent_result(self):
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'need_sources')

    def test_permission_preserves_live_result(self):
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        with self.assertRaises(BusinessError) as rejected:
            invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 1}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('glyph-evidence-shortlist', {'record_id': 'TKT-8'}, 'viewer', self.database)
        contains(self, result, {'sources': [{'matrix': 'MATRIX-D', 'record_id': 'READ-D'}, {'matrix': 'MATRIX-V', 'record_id': 'READ-E'}]})
        result = invoke('verify-glyph-cell', {'record_id': 'READ-C'}, 'viewer', self.database)
        contains(self, result, {'glyph': '榮', 'cell': [7, 8]})
        result = invoke('plate-grid', {'record_id': 'ST-L3'}, 'viewer', self.database)
        contains(self, result, {'rows': 14, 'columns': 25})

    def test_stale_update_leaves_result_and_versions(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 99}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('glyph-evidence-shortlist', {'record_id': 'TKT-8'}, 'viewer', self.database)
        contains(self, result, {'sources': [{'matrix': 'MATRIX-D', 'record_id': 'READ-D'}, {'matrix': 'MATRIX-V', 'record_id': 'READ-E'}]})
        result = invoke('verify-glyph-cell', {'record_id': 'READ-C'}, 'viewer', self.database)
        contains(self, result, {'glyph': '榮', 'cell': [7, 8]})
        result = invoke('plate-grid', {'record_id': 'ST-L3'}, 'viewer', self.database)
        contains(self, result, {'rows': 14, 'columns': 25})

    def test_repeat_read_cannot_outlive_source(self):
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        contains(self, result, {'agreement': 'disputed', 'plate_revision': 1})
        result = invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'need_sources')
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'need_sources')

    def test_unknown_endpoint_rejects_missing_record(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': 'missing'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 404)
        self.assertEqual(rejected.exception.code, 'not_found')

    def test_repeated_transition_must_match_current_revision(self):
        result = invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('recall-rubbing', {'record_id': 'R-T2', 'expected': 1}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': 'V-17'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'need_sources')

    def test_bad_context_identifier_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('print-glyph-review', {'record_id': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

