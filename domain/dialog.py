"""多轮查找与返引答复。"""
from domain.inputs import fail, integer, one, rows, text


def start_search(conn, body, role):
    dialog = text(body, 'dialog')
    collection = text(body, 'collection')
    visitor = text(body, 'visitor')
    day = integer(body, 'day')
    phrase = text(body, 'phrase')
    scope = text(body, 'scope')
    if scope not in ('title','excerpt'):
        fail('Select a supported reading scope',400,'bad_lookup_scope')
    matches=search_titles(conn,body,role)['matches']
    selected=None
    if matches and (len(matches)==1 or matches[0]['score']>matches[1]['score']):
        candidate=matches[0]['recipe']
        if authorized(conn,candidate,scope,day):
            selected=current(conn,candidate)

    row_id = conn.execute(
        'INSERT INTO dialogs (dialog, collection, visitor, day, phrase, scope) VALUES (?, ?, ?, ?, ?, ?)',
        (dialog, collection, visitor, day, phrase, scope,),
    ).lastrowid
    conn.execute('UPDATE dialogs SET recipe=?,recipe_revision=?,collection_revision=?,state=? WHERE dialog=?',(selected['recipe'] if selected else None,selected['revision'] if selected else None,selected['collection_version'] if selected else None,'active' if selected else 'clarify',dialog))
    recorded = one(
        conn,
        'SELECT dialog, collection, visitor, day, phrase, scope FROM dialogs WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def dialog_record(conn, body, role):
    dialog = text(body, 'dialog')
    item = one(
        conn,
        'SELECT * FROM dialogs WHERE dialog=?',
        (dialog,),
        'Unknown dialogs reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def collection_sessions(conn, body, role):
    collection = text(body, 'collection')

    data = rows(
        conn,
        'SELECT dialog,recipe,state FROM dialogs WHERE collection=? ORDER BY dialog  LIMIT 100',
        (collection,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def dialog_resolution(conn, body, role):
    collection = text(body, 'collection')

    data = rows(
        conn,
        'SELECT state,count(*) AS sessions FROM dialogs WHERE collection=? GROUP BY state  LIMIT 100',
        (collection,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def answer_citations(conn, body, role):
    dialog = text(body, 'dialog')

    data = rows(
        conn,
        'SELECT turn,note,note_revision FROM cited_sections WHERE dialog=? ORDER BY turn,note  LIMIT 100',
        (dialog,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def expired_sessions(conn, body, role):

    data = rows(
        conn,
        "SELECT dialog,recipe FROM dialogs WHERE state='expired' ORDER BY dialog  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def visitor_context(conn, body, role):
    visitor = text(body, 'visitor')

    data = rows(
        conn,
        'SELECT dialog,recipe,revision FROM dialogs WHERE visitor=? ORDER BY day,dialog  LIMIT 100',
        (visitor,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.recipe import current
from domain.license import authorized
from domain.note import relevant_notes
from runtime.errors import BusinessError


def search_titles(conn,body,role):
    collection=text(body,'collection');phrase=text(body,'phrase');day=integer(body,'day')
    terms=set(phrase.casefold().split())
    matches=[]
    for row in rows(conn,"SELECT r.* FROM recipes r JOIN collections c USING(collection) WHERE r.collection=? AND r.state='visible' AND c.state='sharing' ORDER BY r.recipe",(collection,)):
        license=authorized(conn,row['recipe'],'title',day)
        name=set(row['title'].casefold().split())
        if not license or not terms&name:
            continue
        matches.append({'recipe':row['recipe'],'title':row['title'],'score':round(len(terms&name)/len(terms|name),6),'revision':row['revision']})
    return {'matches':sorted(matches,key=lambda x:(-x['score'],x['recipe']))[:10]}


def live_context(conn,entry,day):
    if not entry['recipe'] or entry['state']!='active' or day<entry['day']:
        return False
    try:
        recipe=current(conn,entry['recipe'])
    except BusinessError:
        return False
    return recipe['revision']==entry['recipe_revision'] and recipe['collection_version']==entry['collection_revision'] and bool(authorized(conn,entry['recipe'],entry['scope'],day))


def answer_followup(conn,body,role):
    entry=dialog_record(conn,body,role);turn=text(body,'turn');kind=text(body,'kind');day=integer(body,'day')
    if not live_context(conn,entry,day):
        return {'state':'clarify','answer':None,'reason':'context_revoked','citations':[]}
    if kind not in ('ingredients','storage','credit','serving'):
        return {'state':'clarify','answer':None,'reason':'unknown_section','citations':[]}
    if entry['scope']!='excerpt':
        return {'state':'clarify','answer':None,'reason':'title_only','citations':[]}
    evidence=relevant_notes(conn,entry['recipe'],kind,day)
    if not evidence:
        return {'state':'clarify','answer':None,'reason':'no_citation','citations':[]}
    if conn.execute('SELECT 1 FROM cited_sections WHERE dialog=? AND turn=?',(entry['dialog'],turn)).fetchone():
        fail('Follow-up turn is already recorded',code='duplicate_turn')
    citations=[]
    statements=[]
    for note in evidence:
        conn.execute('INSERT INTO cited_sections VALUES (?,?,?,?,?,?)',(entry['dialog'],turn,note['note'],note['revision'],note['license_key'],note['license_revision']))
        citations.append({'source':note['source'],'page':note['page'],'note':note['note'],'version':note['revision']})
        statements.append(f"{note['words']} ({note['source']}, p. {note['page']})")
    return {'state':'cited','answer':' '.join(statements),'reason':'verbatim_sourced','citations':citations}


def expire(conn):
    conn.execute("UPDATE dialogs SET state='expired',revision=revision+1 WHERE state='active' AND EXISTS(SELECT 1 FROM recipes r JOIN collections c USING(collection) WHERE r.recipe=dialogs.recipe AND (r.revision!=dialogs.recipe_revision OR c.revision!=dialogs.collection_revision OR r.state!='visible' OR c.state!='sharing'))")
    conn.execute("UPDATE dialogs SET state='expired',revision=revision+1 WHERE state='active' AND EXISTS(SELECT 1 FROM cited_sections s JOIN notes n USING(note) JOIN licenses l USING(license_key) WHERE s.dialog=dialogs.dialog AND (n.revision!=s.note_revision OR n.state!='live' OR l.revision!=s.license_revision OR l.state!='granted'))")
