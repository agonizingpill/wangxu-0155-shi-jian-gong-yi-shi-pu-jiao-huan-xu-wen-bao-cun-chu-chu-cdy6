"""分章节来源片段。"""
from domain.inputs import fail, integer, one, rows, text


def file_note(conn, body, role):
    note = text(body, 'note')
    recipe = text(body, 'recipe')
    kind = text(body, 'kind')
    words = text(body, 'words')
    page = integer(body, 'page', 1,1000)
    source = text(body, 'source')
    if kind not in ('ingredients','storage','credit','serving'):
        fail('Notes require a recognized recipe section',400,'unknown_section')

    row_id = conn.execute(
        'INSERT INTO notes (note, recipe, kind, words, page, source) VALUES (?, ?, ?, ?, ?, ?)',
        (note, recipe, kind, words, page, source,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT note, recipe, kind, words, page, source FROM notes WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def note_record(conn, body, role):
    note = text(body, 'note')
    item = one(
        conn,
        'SELECT * FROM notes WHERE note=?',
        (note,),
        'Unknown notes reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def recipe_sources(conn, body, role):
    recipe = text(body, 'recipe')

    data = rows(
        conn,
        'SELECT note,kind,page,source FROM notes WHERE recipe=? ORDER BY page,note  LIMIT 100',
        (recipe,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def publication_page(conn, body, role):
    source = text(body, 'source')
    page = integer(body, 'page', 1,1000)

    data = rows(
        conn,
        'SELECT note,kind,page FROM notes WHERE source=? AND page=? ORDER BY note  LIMIT 100',
        (source, page,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def citation_sections(conn, body, role):
    recipe = text(body, 'recipe')

    data = rows(
        conn,
        'SELECT kind,count(*) AS notes FROM notes WHERE recipe=? GROUP BY kind ORDER BY kind  LIMIT 100',
        (recipe,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def deleted_sections(conn, body, role):

    data = rows(
        conn,
        "SELECT note,revision FROM notes WHERE state='removed' ORDER BY note  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def publisher_coverage(conn, body, role):
    ceiling = integer(body, 'ceiling', 1,1000)

    data = rows(
        conn,
        'SELECT source,count(DISTINCT recipe) AS recipes FROM notes WHERE page<=? GROUP BY source  LIMIT 100',
        (ceiling,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def recipe_excerpt_metadata(conn, body, role):
    kind = text(body, 'kind')
    collection = text(body, 'collection')

    data = rows(
        conn,
        'SELECT n.note,n.page,r.title FROM notes n JOIN recipes r USING(recipe) WHERE n.kind=? AND r.collection=? ORDER BY n.page  LIMIT 100',
        (kind, collection,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.license import authorized

def remove_note(conn, body, role):
    note = text(body, 'note')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM notes WHERE note=?',
        (note,),
    )
    if previous['state'] != 'live':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE notes SET state=?, revision=revision+1 WHERE note=?',
        ('removed', note),
    )

    return dict(one(
        conn,
        'SELECT note, state, revision FROM notes WHERE note=?',
        (note,),
    ))




def relevant_notes(conn,recipe,kind,day):
    proof=authorized(conn,recipe,'excerpt',day)
    if not proof:
        return []
    return [dict(item,license_key=proof['license_key'],license_revision=proof['revision']) for item in rows(conn,"SELECT * FROM notes WHERE recipe=? AND kind=? AND state='live' ORDER BY page,note LIMIT 8",(recipe,kind))]
