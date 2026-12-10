from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('collection-record', {'collection': 'spring'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'open-collection', {'collection': None, 'club': 'shared table', 'language': 'en', 'editor': 'Ida', 'topic': 'home recipes'}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'open-collection', {'collection': 'spring', 'club': 'shared table', 'language': 'en', 'editor': 'Ida', 'topic': 'home recipes'}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'collection-record', {'collection': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'open-collection', {'collection': 'spring', 'club': 'shared table', 'language': 'en', 'editor': 'Ida', 'topic': 'home recipes'}, role='admin', code='constraint')

    def test_club_booklets(self):
        response = self.call('club-booklets', {'club': 'shared table'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_language_booklets(self):
        response = self.call('language-booklets', {'language': 'en'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_editor_columns(self):
        response = self.call('editor-columns', {'editor': 'Ida'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_held_collections(self):
        response = self.call('held-collections', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_topic_match(self):
        response = self.call('topic-match', {'phrase': 'recipes'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_club_coverage(self):
        response = self.call('club-coverage', {'language': 'en'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_unlabelled_locale(self):
        self.rejected(400, 'open-collection', {'collection': 'spring', 'club': 'shared table', 'language': 'unknown', 'editor': 'Ida', 'topic': 'home recipes'}, role='admin', code='bad_language')
