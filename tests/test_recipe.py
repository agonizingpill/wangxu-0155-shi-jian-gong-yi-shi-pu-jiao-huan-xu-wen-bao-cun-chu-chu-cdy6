from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('recipe-record', {'recipe': 'noodle9'}, role='operator')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'submit-recipe', {'recipe': None, 'collection': 'spring', 'title': 'Lemon noodle lunch', 'author': 'Rey', 'cuisine': 'home', 'serve': 2}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'recipe-record', {'recipe': 'not-registered'}, role='operator', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'submit-recipe', {'recipe': 'noodle9', 'collection': 'spring', 'title': 'Lemon noodle lunch', 'author': 'Rey', 'cuisine': 'home', 'serve': 2}, role='operator', code='constraint')

    def test_booklet_recipes(self):
        response = self.call('booklet-recipes', {'collection': 'spring'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_author_recipes(self):
        response = self.call('author-recipes', {'author': 'Rey'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_small_portions(self):
        response = self.call('small-portions', {'maximum': 2}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_culinary_topics(self):
        response = self.call('culinary-topics', {'collection': 'spring'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_withdrawn_recipes(self):
        response = self.call('withdrawn-recipes', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_search_recipe_titles(self):
        response = self.call('search-recipe-titles', {'query': 'lemon'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_unknown_recipe_series(self):
        self.rejected(404, 'submit-recipe', {'recipe': 'noodle9', 'collection': 'unknown', 'title': 'Lemon noodle lunch', 'author': 'Rey', 'cuisine': 'home', 'serve': 2}, role='operator', code='missing_record')
