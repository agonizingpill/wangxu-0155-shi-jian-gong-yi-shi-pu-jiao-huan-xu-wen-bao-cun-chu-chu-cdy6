from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_reject_nonconforming_field(self):
        self.rejected(400, 'start-search', {'dialog': None, 'collection': 'spring', 'visitor': 'observer', 'day': 22, 'phrase': 'lemon noodle', 'scope': 'excerpt'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'dialog-record', {'dialog': 'not-registered'}, role='viewer', code='missing_record')

    def test_collection_sessions(self):
        response = self.call('collection-sessions', {'collection': 'spring'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_dialog_resolution(self):
        response = self.call('dialog-resolution', {'collection': 'spring'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_answer_citations(self):
        response = self.call('answer-citations', {'dialog': 'dialog7'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_expired_sessions(self):
        response = self.call('expired-sessions', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_visitor_context(self):
        response = self.call('visitor-context', {'visitor': 'observer'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_unknown_reading_scope(self):
        self.rejected(400, 'start-search', {'dialog': 'dialog7', 'collection': 'spring', 'visitor': 'observer', 'day': 22, 'phrase': 'lemon noodle', 'scope': 'all'}, role='operator', code='bad_lookup_scope')

    def test_uncited_storage_prompt_is_clarified(self):
        response = self.call('start-search', {'dialog': 'dialog7', 'collection': 'spring', 'visitor': 'observer', 'day': 22, 'phrase': 'lemon noodle', 'scope': 'excerpt'}, role='operator')

        response = self.call('answer-followup', {'dialog': 'dialog7', 'turn': 'a', 'kind': 'ingredients', 'day': 22}, role='operator')
        self.assertEqual(response['reason'], 'no_citation')
