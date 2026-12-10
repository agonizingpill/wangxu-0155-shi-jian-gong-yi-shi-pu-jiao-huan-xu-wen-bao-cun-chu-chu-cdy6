"""公益食谱交换刊。"""
from domain.inputs import fail, integer, one, rows, text


def open_collection(conn, body, role):
    collection = text(body, 'collection')
    club = text(body, 'club')
    language = text(body, 'language')
    editor = text(body, 'editor')
    topic = text(body, 'topic')
    if language not in ('en','zh','es'):
        fail('Choose an exchange booklet language',400,'bad_language')

    row_id = conn.execute(
        'INSERT INTO collections (collection, club, language, editor, topic) VALUES (?, ?, ?, ?, ?)',
        (collection, club, language, editor, topic,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT collection, club, language, editor, topic FROM collections WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def collection_record(conn, body, role):
    collection = text(body, 'collection')
    item = one(
        conn,
        'SELECT * FROM collections WHERE collection=?',
        (collection,),
        'Unknown collections reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def club_booklets(conn, body, role):
    club = text(body, 'club')

    data = rows(
        conn,
        'SELECT collection,editor,topic FROM collections WHERE club=? ORDER BY collection  LIMIT 100',
        (club,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def language_booklets(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT collection,club,topic FROM collections WHERE language=? ORDER BY club,collection  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def editor_columns(conn, body, role):
    editor = text(body, 'editor')

    data = rows(
        conn,
        'SELECT collection,topic,language FROM collections WHERE editor=? ORDER BY collection  LIMIT 100',
        (editor,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def held_collections(conn, body, role):

    data = rows(
        conn,
        "SELECT collection,revision FROM collections WHERE state='held' ORDER BY collection  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def topic_match(conn, body, role):
    phrase = text(body, 'phrase')

    data = rows(
        conn,
        'SELECT collection,topic FROM collections WHERE instr(lower(topic),lower(?))>0 ORDER BY collection  LIMIT 100',
        (phrase,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def club_coverage(conn, body, role):
    """供刊查询：各社当天可展册数与取书社团。

    ``language`` names the exchange language.  ``day`` limits displayability
    to submissions whose excerpt licence covers that day.  Naming a session
    returns that stall's pickup (and records it for an operator).
    """
    from domain import stall
    return stall.supply(conn, body, role)



def hold_collection(conn, body, role):
    collection = text(body, 'collection')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM collections WHERE collection=?',
        (collection,),
    )
    if previous['state'] != 'sharing':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE collections SET state=?, revision=revision+1 WHERE collection=?',
        ('held', collection),
    )

    return dict(one(
        conn,
        'SELECT collection, state, revision FROM collections WHERE collection=?',
        (collection,),
    ))
