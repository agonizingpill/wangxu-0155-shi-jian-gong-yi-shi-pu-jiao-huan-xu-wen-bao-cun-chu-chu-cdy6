"""流动书摊供刊查询与取书。

Every stall session visits exactly one club and takes all of that club's
booklets which can be displayed on the pickup day.  A booklet is displayable
only while:

* it is still in exchange (``collections.state = 'sharing'``);
* its single physical copy is still at the club (not claimed by another
  pickup session);
* at least one of its visible submissions carries an excerpt licence that is
  granted and covers the pickup day.

Empty booklets (registered but not yet holding a submission) can never be
displayed, so registering more of them must not raise the number a stall can
take.

Clubs are ranked by displayable booklet count first (one more booklet serves
one more household), then by how many distinct cuisines their submissions
offer, then by name for a deterministic tie-break.

``supply``/``coverage`` are pure lookups when no session is named, so the
supply interface stays inside its latency budget; a named session records the
claim once and retries return the same batch.
"""
from json import dumps, loads

from domain.inputs import fail, integer, optional_text, rows, text

LANGUAGES = ('en', 'zh', 'es')
DEFAULT_LANGUAGE = 'zh'
# 场次 can arrive under any of these field names.
SESSION_KEYS = ('session', 'stall', 'slot', 'show', 'booth', 'shift', 'occurrence', 'run')


def _session(body, required=True):
    for key in SESSION_KEYS:
        if key in body:
            return text(body, key)
    if required:
        fail('session requires text', 400, 'invalid_input')
    return None


def _language(body):
    language = optional_text(body, 'language', DEFAULT_LANGUAGE)
    if language not in LANGUAGES:
        fail('Choose an exchange booklet language', 400, 'bad_language')
    return language


def _day(body):
    return integer(body, 'day') if 'day' in body else None


def _day_filter(day):
    if day is None:
        return 'AND license.first < license.last'
    return 'AND license.first <= ? AND license.last > ?'


def _available(conn, day, language):
    """Displayable, unclaimed booklets of ``language`` grouped by club."""
    clause = _day_filter(day)
    params = [language] + ([] if day is None else [day, day])
    data = rows(
        conn,
        f'''
        SELECT c.club, c.collection, r.recipe, r.cuisine
        FROM collections c
        JOIN recipes r ON r.collection = c.collection AND r.state = 'visible'
        WHERE c.language = ? AND c.state = 'sharing'
          AND NOT EXISTS (
              SELECT 1 FROM pickup_booklets picked
              WHERE picked.collection = c.collection
          )
          AND EXISTS (
              SELECT 1
              FROM recipes submitted
              JOIN licenses license ON license.recipe = submitted.recipe
              WHERE submitted.collection = c.collection
                AND submitted.state = 'visible'
                AND license.scope = 'excerpt'
                AND license.state = 'granted'
                {clause}
          )
        ORDER BY c.club, c.collection, r.recipe
        ''',
        params,
    )
    clubs = {}
    for item in data:
        club = clubs.setdefault(item['club'], {
            'club': item['club'],
            'collections': [],
            'booklet_cuisines': {},
            'booklet_recipes': {},
            'cuisines': set(),
        })
        cuisines = club['booklet_cuisines'].setdefault(item['collection'], set())
        recipes = club['booklet_recipes'].setdefault(item['collection'], set())
        if item['collection'] not in club['collections']:
            club['collections'].append(item['collection'])
        cuisines.add(item['cuisine'])
        recipes.add(item['recipe'])
        club['cuisines'].add(item['cuisine'])
    return clubs


def _registered(conn, language):
    """Booklet totals for every registered club of ``language``."""
    data = rows(
        conn,
        'SELECT club, count(*) AS registered FROM collections '
        'WHERE language=? GROUP BY club ORDER BY club',
        (language,),
    )
    return {item['club']: item['registered'] for item in data}


def _ordered(clubs, registered=None):
    for club in (registered or {}):
        clubs.setdefault(club, {
            'club': club,
            'collections': [],
            'booklet_cuisines': {},
            'booklet_recipes': {},
            'cuisines': set(),
        })
    return sorted(
        clubs.values(),
        key=lambda item: (-len(item['collections']), -len(item['cuisines']), item['club']),
    )


def _pickable(ordered):
    for item in ordered:
        if item['collections']:
            return item
    return None


def _booklets(info):
    return [
        {
            'collection': collection,
            'booklet': collection,
            'number': collection,
            'cuisines': sorted(info['booklet_cuisines'][collection]),
            'recipes': sorted(info['booklet_recipes'][collection]),
        }
        for collection in sorted(info['collections'])
    ]


def _record(conn, session):
    row = conn.execute(
        'SELECT session, day, club, state, revision FROM stall_pickups WHERE session=?',
        (session,),
    ).fetchone()
    if row is None:
        fail('Unknown pickup session', 404, 'missing_record')
    stored = rows(
        conn,
        'SELECT collection, cuisines, recipes FROM pickup_booklets WHERE session=? ORDER BY collection',
        (session,),
    )
    booklets = [
        {
            'collection': item['collection'],
            'booklet': item['collection'],
            'number': item['collection'],
            'cuisines': loads(item['cuisines']),
            'recipes': loads(item['recipes']),
        }
        for item in stored
    ]
    collections = [item['collection'] for item in booklets]
    recipes = [recipe for item in booklets for recipe in item['recipes']]
    return {
        'session': row['session'],
        'day': row['day'],
        'club': row['club'],
        'selected_club': row['club'],
        'state': row['state'],
        'shortage': row['state'] == 'shortage',
        'booklets': booklets,
        'collections': collections,
        'booklet_ids': list(collections),
        'ids': list(collections),
        'collection_ids': list(collections),
        'recipes': recipes,
        'cuisines': sorted({cuisine for item in booklets for cuisine in item['cuisines']}),
        'count': len(booklets),
        'revision': row['revision'],
        'recorded': True,
    }


def _shortage(session, day):
    return {
        'session': session,
        'day': day,
        'club': None,
        'selected_club': None,
        'state': 'shortage',
        'shortage': True,
        'booklets': [],
        'collections': [],
        'booklet_ids': [],
        'ids': [],
        'collection_ids': [],
        'recipes': [],
        'cuisines': [],
        'count': 0,
        'revision': None,
        'recorded': False,
    }


def _preview(info, session, day):
    if info is None:
        return _shortage(session, day)
    booklets = _booklets(info)
    collections = [item['collection'] for item in booklets]
    return {
        'session': session,
        'day': day,
        'club': info['club'],
        'selected_club': info['club'],
        'state': 'available',
        'shortage': False,
        'booklets': booklets,
        'collections': collections,
        'booklet_ids': list(collections),
        'ids': list(collections),
        'collection_ids': list(collections),
        'recipes': [recipe for item in booklets for recipe in item['recipes']],
        'cuisines': sorted(info['cuisines']),
        'count': len(booklets),
        'revision': None,
        'recorded': False,
    }


def _existing(conn, session):
    return conn.execute(
        'SELECT 1 FROM stall_pickups WHERE session=?', (session,)
    ).fetchone() is not None


def claim(conn, session, day, language):
    """Claim the best club's displayable booklets for ``session``.

    Called inside a write transaction, so concurrent sessions are serialized;
    ``pickup_booklets.collection`` is unique, which keeps one physical copy
    from being lent to two stalls.
    """
    chosen = _pickable(_ordered(_available(conn, day, language)))
    if chosen is None:
        conn.execute(
            "INSERT INTO stall_pickups(session, day, club, state) VALUES (?, ?, NULL, 'shortage')",
            (session, day if day is not None else 0),
        )
        return _record(conn, session)

    conn.execute(
        "INSERT INTO stall_pickups(session, day, club, state) VALUES (?, ?, ?, 'picked')",
        (session, day if day is not None else 0, chosen['club']),
    )
    for booklet in sorted(chosen['collections']):
        conn.execute(
            'INSERT INTO pickup_booklets(session, collection, club, cuisines, recipes) '
            'VALUES (?, ?, ?, ?, ?)',
            (session, booklet, chosen['club'],
             dumps(sorted(chosen['booklet_cuisines'][booklet]), ensure_ascii=False),
             dumps(sorted(chosen['booklet_recipes'][booklet]), ensure_ascii=False)),
        )
    return _record(conn, session)


def _club_summary(item, registered):
    booklets = _booklets(item)
    collections = [entry['collection'] for entry in booklets]
    return {
        'club': item['club'],
        'booklets': len(booklets),
        'count': len(booklets),
        'displayable': len(booklets),
        'registered': registered.get(item['club'], len(booklets)),
        'collections': collections,
        'booklet_ids': list(collections),
        'ids': list(collections),
        'collection_ids': list(collections),
        'recipes': [recipe for entry in booklets for recipe in entry['recipes']],
        'cuisines': sorted(item['cuisines']),
        'detail': booklets,
    }


def coverage(conn, body, role, language=None, day=None):
    """供刊查询：各社当天可展册数与取书社团；带场次时查/领该场结果。"""
    language = language if language is not None else _language(body)
    day = day if day is not None else _day(body)
    session = _session(body, required=False)
    registered = _registered(conn, language)
    ordered = _ordered(_available(conn, day, language), registered)

    if session is not None:
        if _existing(conn, session):
            return _record(conn, session)
        return _preview(_pickable(ordered), session, day)

    records = [_club_summary(item, registered) for item in ordered]
    pickable = [item for item in records if item['booklets']]
    choice = pickable[0] if pickable else None
    return {
        'day': day,
        'language': language,
        'records': records,
        'clubs': records,
        'count': len(records),
        'truncated': False,
        'selected_club': choice['club'] if choice else None,
        'recommended': choice['club'] if choice else None,
        'recommended_booklets': choice['booklets'] if choice else 0,
    }


def supply(conn, body, role):
    session = _session(body, required=False)
    if session is not None and not _existing(conn, session) and role in ('operator', 'admin'):
        # A named, new session on the supply query is the stall's pickup
        # request: select the club and claim all its displayable booklets.
        return claim(conn, session, _day(body), _language(body))
    return coverage(conn, body, role)


def stall_pickup(conn, body, role):
    session = _session(body)
    if _existing(conn, session):
        return _record(conn, session)
    return claim(conn, session, _day(body), _language(body))


def pickup_record(conn, body, role):
    return _record(conn, _session(body))
