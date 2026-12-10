from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('note-record', {'note': 'page4'}, role='operator')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'file-note', {'note': None, 'recipe': 'noodle9', 'kind': 'storage', 'words': 'Store leftovers covered in the refrigerator. Follow the original date label.', 'page': 4, 'source': 'community booklet A'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'note-record', {'note': 'not-registered'}, role='operator', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'file-note', {'note': 'page4', 'recipe': 'noodle9', 'kind': 'storage', 'words': 'Store leftovers covered in the refrigerator. Follow the original date label.', 'page': 4, 'source': 'community booklet A'}, role='operator', code='constraint')

    def test_recipe_sources(self):
        response = self.call('recipe-sources', {'recipe': 'noodle9'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_publication_page(self):
        response = self.call('publication-page', {'source': 'community booklet A', 'page': 4}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_citation_sections(self):
        response = self.call('citation-sections', {'recipe': 'noodle9'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_deleted_sections(self):
        response = self.call('deleted-sections', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_publisher_coverage(self):
        response = self.call('publisher-coverage', {'ceiling': 4}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_recipe_excerpt_metadata(self):
        response = self.call('recipe-excerpt-metadata', {'kind': 'storage', 'collection': 'spring'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_unknown_recipe_section(self):
        self.rejected(400, 'file-note', {'note': 'page4', 'recipe': 'noodle9', 'kind': 'private diary', 'words': 'Store leftovers covered in the refrigerator. Follow the original date label.', 'page': 4, 'source': 'community booklet A'}, role='operator', code='unknown_section')
