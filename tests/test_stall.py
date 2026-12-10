"""供刊查询与取书回归测试。"""
import time

from runtime.storage import connect
from tests.base import ScenarioCase


class StallCase(ScenarioCase):
    def setUp(self):
        super().setUp()

    def recipe(self, collection, title, cuisine, scope='excerpt', first=10, last=90, club=None):
        if not self.booklet_exists(collection):
            self.call(
                'open-collection',
                {'collection': collection, 'club': club or collection, 'language': 'zh',
                 'editor': 'A', 'topic': collection},
                role='admin',
            )
        self.call('submit-recipe', {'recipe': title, 'collection': collection,
                                    'title': title, 'author': 'Rey', 'cuisine': cuisine, 'serve': 2})
        self.call('grant-sharing', {'license_key': 'L' + title, 'recipe': title,
                                    'contributor': 'Rey', 'scope': scope,
                                    'first': first, 'last': last}, role='admin')

    def register_empty(self, club, prefix, count):
        for index in range(count):
            self.call('open-collection', {'collection': f'{prefix}{index}', 'club': club,
                                          'language': 'zh', 'editor': 'D',
                                          'topic': f'{prefix}-{index}'}, role='admin')

    def booklet_exists(self, collection):
        with connect(self.db) as conn:
            return conn.execute(
                'SELECT 1 FROM collections WHERE collection=?', (collection,)
            ).fetchone() is not None

    def supply(self, **body):
        return self.call('club-supply', {'language': 'zh', **body}, role='viewer')

    def club(self, response, name):
        return next(item for item in response['records'] if item['club'] == name)


class SupplyTests(StallCase):
    def test_more_booklets_then_cuisines_pick_the_club(self):
        # 甲社: one home-style booklet.  乙社: two booklets, four cuisines.
        self.recipe('jia', 'jia0', '家常', club='甲社')
        self.recipe('yi1', 'yi1a', '汤', club='乙社')
        self.recipe('yi1', 'yi1b', '米饭')
        self.recipe('yi2', 'yi2a', '面食', club='乙社')
        self.recipe('yi2', 'yi2b', '烧烤')

        response = self.supply(day=22)

        chosen = self.club(response, '乙社')
        self.assertEqual(chosen['booklets'], 2)
        self.assertEqual(set(chosen['cuisines']), {'汤', '米饭', '面食', '烧烤'})
        self.assertEqual(response['selected_club'], '乙社')
        self.assertEqual(response['recommended_booklets'], 2)

    def test_more_booklets_beats_more_cuisines(self):
        self.recipe('jia1', 'jia1r', '家常', club='甲社')
        self.recipe('jia2', 'jia2r', '家常', club='甲社')
        self.recipe('jia3', 'jia3r', '家常', club='甲社')
        self.recipe('yi1', 'yi1a', '汤', club='乙社')
        self.recipe('yi1', 'yi1b', '米饭')
        self.recipe('yi1', 'yi1c', '面食')
        self.recipe('yi1', 'yi1d', '烧烤')

        response = self.supply(day=22)

        self.assertEqual(response['selected_club'], '甲社')

    def test_empty_booklets_do_not_increase_displayable_count(self):
        self.recipe('jia0', 'jia0r', '家常', club='甲社')
        self.recipe('jia1', 'jia1r', '家常', club='甲社')
        self.recipe('jia2', 'jia2r', '家常', club='甲社')
        self.register_empty('甲社', 'jia-empty-', 4)

        response = self.supply(day=22)

        jia = self.club(response, '甲社')
        self.assertEqual(jia['booklets'], 3)
        self.assertEqual(jia['registered'], 7)
        self.assertEqual(sorted(jia['booklet_ids']), ['jia0', 'jia1', 'jia2'])

    def test_booklet_needs_live_booklet_and_covering_excerpt_licence(self):
        self.recipe('jia', 'jia0', '家常', club='甲社')
        self.recipe('jia', 'only-title', '家常', scope='title')
        self.recipe('jia', 'out-of-window', '家常', first=30, last=60)
        self.call('open-collection', {'collection': 'held-booklet', 'club': '丙社',
                                      'language': 'zh', 'editor': 'E', 'topic': '暂停'}, role='admin')
        self.recipe('held-booklet', 'held', '家常')
        self.call('hold-collection', {'collection': 'held-booklet', 'revision': 1}, role='admin')

        response = self.supply(day=22)

        jia = self.club(response, '甲社')
        self.assertEqual(jia['booklet_ids'], ['jia'])
        self.assertEqual(jia['booklets'], 1)
        self.assertEqual(self.club(response, '丙社')['booklets'], 0)

    def test_withdrawn_recipe_is_not_a_submission(self):
        self.recipe('jia', 'jia0', '家常', club='甲社')
        self.call('withdraw-recipe', {'recipe': 'jia0', 'revision': 1}, role='admin')

        response = self.supply(day=22)

        jia = self.club(response, '甲社')
        self.assertEqual(jia['booklet_ids'], [])

    def test_language_filter_excludes_other_languages(self):
        self.recipe('jia', 'jia0', '家常', club='甲社')
        self.call('open-collection', {'collection': 'english', 'club': 'English Club',
                                      'language': 'en', 'editor': 'F', 'topic': 'home'}, role='admin')
        self.call('submit-recipe', {'recipe': 'eng0', 'collection': 'english', 'title': 'eng0',
                                    'author': 'Rey', 'cuisine': 'home', 'serve': 2})
        self.call('grant-sharing', {'license_key': 'Leng0', 'recipe': 'eng0', 'contributor': 'Rey',
                                    'scope': 'excerpt', 'first': 10, 'last': 90}, role='admin')

        response = self.supply(day=22)

        self.assertNotIn('English Club', [item['club'] for item in response['records']])
        self.assertEqual(response['language'], 'zh')

    def test_supply_listing_writes_no_audit_event(self):
        self.recipe('jia', 'jia0', '家常', club='甲社')
        with connect(self.db) as conn:
            before = conn.execute('SELECT count(*) FROM service_events').fetchone()[0]
        self.supply(day=22)
        with connect(self.db) as conn:
            after = conn.execute('SELECT count(*) FROM service_events').fetchone()[0]
        self.assertEqual(before, after)


class PickupTests(StallCase):
    def setUp(self):
        super().setUp()
        self.recipe('jia0', 'jia0r', '家常', club='甲社')
        self.recipe('jia1', 'jia1r', '家常', club='甲社')
        self.recipe('jia2', 'jia2r', '家常', club='甲社')
        self.recipe('yi1', 'yi1a', '汤', club='乙社')
        self.recipe('yi1', 'yi1b', '米饭')
        self.recipe('yi2', 'yi2a', '面食', club='乙社')
        self.recipe('yi2', 'yi2b', '烧烤')

    def test_two_sessions_get_disjoint_booklets(self):
        morning = self.call('club-supply', {'session': 'stall-am', 'day': 22})
        afternoon = self.call('club-supply', {'session': 'stall-pm', 'day': 22})

        self.assertEqual(morning['club'], '甲社')
        self.assertEqual(sorted(morning['booklet_ids']), ['jia0', 'jia1', 'jia2'])
        self.assertEqual(afternoon['club'], '乙社')
        self.assertEqual(sorted(afternoon['booklet_ids']), ['yi1', 'yi2'])
        self.assertFalse(set(morning['booklet_ids']) & set(afternoon['booklet_ids']))

    def test_only_one_club_left_shortages_the_other(self):
        first = self.call('stall-pickup', {'session': 'one', 'day': 22})
        second = self.call('stall-pickup', {'session': 'two', 'day': 22})
        third = self.call('stall-pickup', {'session': 'three', 'day': 22})

        self.assertEqual(first['state'], 'picked')
        self.assertEqual(second['state'], 'picked')
        self.assertEqual(third['state'], 'shortage')
        self.assertEqual(third['booklet_ids'], [])
        self.assertEqual(third['count'], 0)
        self.assertTrue(third['shortage'])

    def test_retry_returns_same_batch_without_relending(self):
        first = self.call('club-supply', {'session': 'retry-me', 'day': 22})
        repeat = self.call('club-supply', {'session': 'retry-me', 'day': 22})
        self.assertEqual(first['booklet_ids'], repeat['booklet_ids'])
        self.assertEqual(first['club'], repeat['club'])
        with connect(self.db) as conn:
            rows = conn.execute(
                'SELECT collection FROM pickup_booklets WHERE session=?', ('retry-me',)
            ).fetchall()
        self.assertEqual(sorted(row[0] for row in rows), sorted(first['booklet_ids']))

    def test_idempotency_key_retry_matches(self):
        first = self.call('stall-pickup', {'session': 'keyed', 'day': 22}, key='pickup-key')
        repeat = self.call('stall-pickup', {'session': 'keyed', 'day': 22}, key='pickup-key')
        self.assertEqual(first, repeat)

    def test_retry_after_new_arrivals_keeps_original_batch(self):
        first = self.call('stall-pickup', {'session': 'stable', 'day': 22})
        self.recipe('late', 'late0', '甜品', club='乙社')
        repeat = self.call('stall-pickup', {'session': 'stable', 'day': 22})
        self.assertEqual(first['booklet_ids'], repeat['booklet_ids'])

    def test_concurrent_sessions_do_not_share_booklets(self):
        from threading import Thread

        results = {}

        def take(name):
            results[name] = self.call('stall-pickup', {'session': name, 'day': 22})

        workers = [Thread(target=take, args=(f'concurrent-{index}',)) for index in range(3)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()

        claimed = [booklet for result in results.values() for booklet in result['booklet_ids']]
        self.assertEqual(len(claimed), len(set(claimed)))
        self.assertEqual(sum(1 for result in results.values() if result['state'] == 'shortage'), 1)

    def test_selected_club_carries_every_displayable_booklet(self):
        result = self.call('stall-pickup', {'session': 'whole-club', 'day': 22})
        self.assertEqual(sorted(result['booklet_ids']), ['jia0', 'jia1', 'jia2'])
        self.assertEqual(self.club({'records': [{'club': '甲社', 'booklets': 3}]}, '甲社')['booklets'], result['count'])

    def test_pickup_record_reports_selected_club_and_cuisines(self):
        self.call('club-supply', {'session': 'lookup', 'day': 22})
        record = self.call('pickup-record', {'session': 'lookup'}, role='viewer')
        self.assertEqual(record['club'], '甲社')
        self.assertEqual(record['selected_club'], '甲社')
        self.assertEqual(set(record['cuisines']), {'家常'})
        self.assertEqual(sorted(record['booklet_ids']), ['jia0', 'jia1', 'jia2'])

    def test_unknown_session_record_is_missing(self):
        self.rejected(404, 'pickup-record', {'session': 'not-there'}, role='viewer', code='missing_record')

    def test_viewer_cannot_record_pickup(self):
        self.rejected(403, 'stall-pickup', {'session': 'nope', 'day': 22}, role='viewer', code='forbidden')


class SupplyLatencyTests(StallCase):
    def test_p95_supply_latency_under_four_milliseconds(self):
        # 256 registered Chinese booklets across two clubs, 251 still empty.
        for index in range(256):
            self.call('open-collection', {
                'collection': f'z{index:03d}',
                'club': '甲社' if index % 2 else '乙社',
                'language': 'zh', 'editor': 'E', 'topic': f't{index}',
            }, role='admin')
        for index in range(5):
            self.recipe(f'z{index:03d}', f'filled{index}', '家常')

        for _ in range(10):
            self.supply(day=22)
        timings = []
        for _ in range(40):
            started = time.perf_counter()
            self.supply(day=22)
            timings.append((time.perf_counter() - started) * 1000)
        timings.sort()
        self.assertLessEqual(timings[int(0.95 * len(timings)) - 1], 4.0)
