"""投稿食谱与出处。"""
from domain.inputs import fail, integer, one, rows, text


def submit_recipe(conn, body, role):
    recipe = text(body, 'recipe')
    collection = text(body, 'collection')
    title = text(body, 'title')
    author = text(body, 'author')
    cuisine = text(body, 'cuisine')
    serve = integer(body, 'serve', 1,30)
    if one(conn,'SELECT state FROM collections WHERE collection=?',(collection,))['state']!='sharing':
        fail('This booklet is paused',code='collection_held')

    row_id = conn.execute(
        'INSERT INTO recipes (recipe, collection, title, author, cuisine, serve) VALUES (?, ?, ?, ?, ?, ?)',
        (recipe, collection, title, author, cuisine, serve,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT recipe, collection, title, author, cuisine, serve FROM recipes WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def recipe_record(conn, body, role):
    recipe = text(body, 'recipe')
    item = one(
        conn,
        'SELECT * FROM recipes WHERE recipe=?',
        (recipe,),
        'Unknown recipes reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def booklet_recipes(conn, body, role):
    collection = text(body, 'collection')

    data = rows(
        conn,
        'SELECT recipe,title,serve FROM recipes WHERE collection=? ORDER BY recipe  LIMIT 100',
        (collection,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def author_recipes(conn, body, role):
    author = text(body, 'author')

    data = rows(
        conn,
        'SELECT recipe,title,collection FROM recipes WHERE author=? ORDER BY title  LIMIT 100',
        (author,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def small_portions(conn, body, role):
    maximum = integer(body, 'maximum', 1,30)

    data = rows(
        conn,
        'SELECT recipe,title,serve FROM recipes WHERE serve<=? ORDER BY serve,recipe  LIMIT 100',
        (maximum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def culinary_topics(conn, body, role):
    collection = text(body, 'collection')

    data = rows(
        conn,
        'SELECT cuisine,count(*) AS recipes FROM recipes WHERE collection=? GROUP BY cuisine  LIMIT 100',
        (collection,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdrawn_recipes(conn, body, role):

    data = rows(
        conn,
        "SELECT recipe,revision FROM recipes WHERE state='withdrawn' ORDER BY recipe  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def search_recipe_titles(conn, body, role):
    query = text(body, 'query')

    data = rows(
        conn,
        'SELECT recipe,title,author FROM recipes WHERE instr(lower(title),lower(?))>0 ORDER BY title  LIMIT 100',
        (query,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdraw_recipe(conn, body, role):
    recipe = text(body, 'recipe')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM recipes WHERE recipe=?',
        (recipe,),
    )
    if previous['state'] != 'visible':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE recipes SET state=?, revision=revision+1 WHERE recipe=?',
        ('withdrawn', recipe),
    )

    return dict(one(
        conn,
        'SELECT recipe, state, revision FROM recipes WHERE recipe=?',
        (recipe,),
    ))




def current(conn,recipe):
    item=one(conn,'SELECT r.*,c.revision AS collection_version,c.state AS collection_state FROM recipes r JOIN collections c USING(collection) WHERE recipe=?',(recipe,))
    if item['state']!='visible' or item['collection_state']!='sharing':
        fail('The contributor or editor has withdrawn the entry',code='closed_recipe')
    return item
