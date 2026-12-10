"""投稿授权条款。"""
from domain.inputs import fail, integer, one, rows, text


def grant_sharing(conn, body, role):
    license_key = text(body, 'license_key')
    recipe = text(body, 'recipe')
    contributor = text(body, 'contributor')
    scope = text(body, 'scope')
    first = integer(body, 'first')
    last = integer(body, 'last')
    creator=one(conn,'SELECT author FROM recipes WHERE recipe=?',(recipe,))
    if creator['author']!=contributor or scope not in ('title','excerpt') or first>=last:
        fail('Scope and contributor must match the submitted recipe',code='unmatched_right')

    row_id = conn.execute(
        'INSERT INTO licenses (license_key, recipe, contributor, scope, first, last) VALUES (?, ?, ?, ?, ?, ?)',
        (license_key, recipe, contributor, scope, first, last,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT license_key, recipe, contributor, scope, first, last FROM licenses WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def license_record(conn, body, role):
    license_key = text(body, 'license_key')
    item = one(
        conn,
        'SELECT * FROM licenses WHERE license_key=?',
        (license_key,),
        'Unknown licenses reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def permission_history(conn, body, role):
    recipe = text(body, 'recipe')

    data = rows(
        conn,
        'SELECT license_key,scope,first,last FROM licenses WHERE recipe=? ORDER BY first,license_key  LIMIT 100',
        (recipe,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def contributor_grants(conn, body, role):
    contributor = text(body, 'contributor')

    data = rows(
        conn,
        'SELECT license_key,recipe,scope FROM licenses WHERE contributor=? ORDER BY recipe  LIMIT 100',
        (contributor,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def active_excerpt(conn, body, role):
    before = integer(body, 'before')
    after = integer(body, 'after')

    data = rows(
        conn,
        "SELECT license_key,recipe FROM licenses WHERE scope='excerpt' AND state='granted' AND first<=? AND last>? ORDER BY license_key  LIMIT 100",
        (before, after,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def license_types(conn, body, role):
    recipe = text(body, 'recipe')

    data = rows(
        conn,
        'SELECT scope,count(*) AS grants FROM licenses WHERE recipe=? GROUP BY scope  LIMIT 100',
        (recipe,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def revoked_licenses(conn, body, role):

    data = rows(
        conn,
        "SELECT license_key,revision FROM licenses WHERE state='revoked' ORDER BY license_key  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def expiring_rights(conn, body, role):
    last = integer(body, 'last')

    data = rows(
        conn,
        'SELECT license_key,last,recipe FROM licenses WHERE last<=? ORDER BY last,license_key  LIMIT 100',
        (last,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def revoke_license(conn, body, role):
    license_key = text(body, 'license_key')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM licenses WHERE license_key=?',
        (license_key,),
    )
    if previous['state'] != 'granted':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE licenses SET state=?, revision=revision+1 WHERE license_key=?',
        ('revoked', license_key),
    )

    return dict(one(
        conn,
        'SELECT license_key, state, revision FROM licenses WHERE license_key=?',
        (license_key,),
    ))




def authorized(conn,recipe,scope,tick):
    eligible=rows(conn,"SELECT * FROM licenses WHERE recipe=? AND state='granted' AND first<=? AND last>? AND scope=? ORDER BY first DESC,license_key",(recipe,tick,tick,scope))
    if not eligible and scope=='title':
        eligible=rows(conn,"SELECT * FROM licenses WHERE recipe=? AND state='granted' AND first<=? AND last>? AND scope='excerpt' ORDER BY first DESC,license_key",(recipe,tick,tick))
    return eligible[0] if eligible else None
