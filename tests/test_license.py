from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('license-record', {'license_key': 'permission1'}, role='operator')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'grant-sharing', {'license_key': None, 'recipe': 'noodle9', 'contributor': 'Rey', 'scope': 'excerpt', 'first': 10, 'last': 90}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'grant-sharing', {'license_key': 'permission1', 'recipe': 'noodle9', 'contributor': 'Rey', 'scope': 'excerpt', 'first': 10, 'last': 90}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'license-record', {'license_key': 'not-registered'}, role='operator', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'grant-sharing', {'license_key': 'permission1', 'recipe': 'noodle9', 'contributor': 'Rey', 'scope': 'excerpt', 'first': 10, 'last': 90}, role='admin', code='constraint')

    def test_permission_history(self):
        response = self.call('permission-history', {'recipe': 'noodle9'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_contributor_grants(self):
        response = self.call('contributor-grants', {'contributor': 'Rey'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_active_excerpt(self):
        response = self.call('active-excerpt', {'before': 22, 'after': 22}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_license_types(self):
        response = self.call('license-types', {'recipe': 'noodle9'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_revoked_licenses(self):
        response = self.call('revoked-licenses', {}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_expiring_rights(self):
        response = self.call('expiring-rights', {'last': 90}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_non_author_permissions(self):
        self.rejected(409, 'grant-sharing', {'license_key': 'permission1', 'recipe': 'noodle9', 'contributor': 'Other', 'scope': 'excerpt', 'first': 10, 'last': 90}, role='admin', code='unmatched_right')
