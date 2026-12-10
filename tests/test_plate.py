from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class PlateTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('register-plate', {'record_id': 'ST-L3-other', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        contains(self, result, {'record_id': 'ST-L3-other', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'})

    def test_source_replay_is_idempotent(self):
        result = invoke('register-plate', {'record_id': 'ST-L3-other', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('register-plate', {'record_id': 'ST-L3-other', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-plate', {'record_id': False, 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-plate', {'record_id': 'ST-L3-other-denied', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_large_panel_must_be_split(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-plate', {'record_id': 'large_panel_must_be_split', 'serial': 'L3-191', 'lines': 180, 'columns': 40, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'panel')

    def test_closed_plate_not_ready(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-plate', {'record_id': 'closed_plate_not_ready', 'serial': 'L3-191', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'hidden'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'state')

    def test_catalog_serial_required(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-plate', {'record_id': 'catalog_serial_required', 'serial': '', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-plate', {'record_id': 'ST-L3-other'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('register-plate', {'record_id': 'ST-L3-other', 'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}, 'operator', self.database)
        contains(self, result, {'record_id': 'ST-L3-other', 'revision': 1})
        result = invoke('history-plate', {'record_id': 'ST-L3-other'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'serial': 'L3-192', 'lines': 14, 'columns': 25, 'period': 'ming', 'state': 'open'}}]})
        result = invoke('history-plate', {'record_id': 'ST-L3-other', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-plate', {'serial': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-plate', {'serial': 'L3-192', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-plate', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-plate', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

