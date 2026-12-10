"""业务命令和角色边界。"""
from domain import collection, recipe, license, note, dialog, stall

OPERATIONS = {
    'open-collection': (collection.open_collection, ('admin',)),
    'collection-record': (collection.collection_record, ('viewer', 'operator', 'admin')),
    'club-booklets': (collection.club_booklets, ('viewer', 'operator', 'admin')),
    'language-booklets': (collection.language_booklets, ('viewer', 'operator', 'admin')),
    'editor-columns': (collection.editor_columns, ('operator', 'admin')),
    'held-collections': (collection.held_collections, ('operator', 'admin')),
    'topic-match': (collection.topic_match, ('viewer', 'operator', 'admin')),
    'club-coverage': (collection.club_coverage, ('viewer', 'operator', 'admin')),
    'hold-collection': (collection.hold_collection, ('admin',)),
    'club-supply': (stall.supply, ('viewer', 'operator', 'admin')),
    'stall-pickup': (stall.stall_pickup, ('operator', 'admin')),
    'pickup-record': (stall.pickup_record, ('viewer', 'operator', 'admin')),
    'submit-recipe': (recipe.submit_recipe, ('operator', 'admin')),
    'recipe-record': (recipe.recipe_record, ('operator', 'admin')),
    'booklet-recipes': (recipe.booklet_recipes, ('operator', 'admin')),
    'author-recipes': (recipe.author_recipes, ('operator', 'admin')),
    'small-portions': (recipe.small_portions, ('operator', 'admin')),
    'culinary-topics': (recipe.culinary_topics, ('operator', 'admin')),
    'withdrawn-recipes': (recipe.withdrawn_recipes, ('operator', 'admin')),
    'search-recipe-titles': (recipe.search_recipe_titles, ('operator', 'admin')),
    'withdraw-recipe': (recipe.withdraw_recipe, ('admin',)),
    'grant-sharing': (license.grant_sharing, ('admin',)),
    'license-record': (license.license_record, ('operator', 'admin')),
    'permission-history': (license.permission_history, ('operator', 'admin')),
    'contributor-grants': (license.contributor_grants, ('operator', 'admin')),
    'active-excerpt': (license.active_excerpt, ('operator', 'admin')),
    'license-types': (license.license_types, ('operator', 'admin')),
    'revoked-licenses': (license.revoked_licenses, ('admin',)),
    'expiring-rights': (license.expiring_rights, ('operator', 'admin')),
    'revoke-license': (license.revoke_license, ('admin',)),
    'file-note': (note.file_note, ('operator', 'admin')),
    'note-record': (note.note_record, ('operator', 'admin')),
    'recipe-sources': (note.recipe_sources, ('viewer', 'operator', 'admin')),
    'publication-page': (note.publication_page, ('viewer', 'operator', 'admin')),
    'citation-sections': (note.citation_sections, ('viewer', 'operator', 'admin')),
    'deleted-sections': (note.deleted_sections, ('operator', 'admin')),
    'publisher-coverage': (note.publisher_coverage, ('viewer', 'operator', 'admin')),
    'recipe-excerpt-metadata': (note.recipe_excerpt_metadata, ('viewer', 'operator', 'admin')),
    'remove-note': (note.remove_note, ('admin',)),
    'start-search': (dialog.start_search, ('operator', 'admin')),
    'dialog-record': (dialog.dialog_record, ('viewer', 'operator', 'admin')),
    'collection-sessions': (dialog.collection_sessions, ('operator', 'admin')),
    'dialog-resolution': (dialog.dialog_resolution, ('operator', 'admin')),
    'answer-citations': (dialog.answer_citations, ('operator', 'admin')),
    'expired-sessions': (dialog.expired_sessions, ('operator', 'admin')),
    'visitor-context': (dialog.visitor_context, ('operator', 'admin')),
    'search-titles': (dialog.search_titles, ('viewer', 'operator', 'admin')),
    'answer-followup': (dialog.answer_followup, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def read_only(command, body):
    """Commands served from a read snapshot with no audit event.

    A stall's supply listing is a pure lookup, so it must stay inside the
    4 ms p95 budget.  Asking for a specific session turns the same query into
    the recorded pickup, which is a mutation.
    """
    if command == 'pickup-record':
        return True
    if command in ('club-supply', 'club-coverage'):
        # A session-scoped supply query records a pickup, so only the plain
        # listing takes the read-only path.
        return not any(key in body for key in stall.SESSION_KEYS)
    return False


def worker_once(conn):
    dialog.expire(conn)
