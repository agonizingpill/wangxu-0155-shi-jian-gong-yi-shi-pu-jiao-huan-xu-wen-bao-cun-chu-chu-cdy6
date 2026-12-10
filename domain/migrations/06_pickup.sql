-- Physical copy ledger for mobile book-stall pickups.
CREATE TABLE IF NOT EXISTS stall_pickups (
    session TEXT PRIMARY KEY,
    day INTEGER NOT NULL,
    club TEXT,
    state TEXT NOT NULL CHECK(state IN ('picked','shortage')),
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS pickup_booklets (
    session TEXT NOT NULL REFERENCES stall_pickups(session),
    collection TEXT NOT NULL UNIQUE REFERENCES collections(collection),
    club TEXT NOT NULL,
    cuisines TEXT NOT NULL DEFAULT '[]',
    recipes TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY(session, collection)
);
CREATE INDEX IF NOT EXISTS collections_supply
    ON collections(language, state, club, collection);
CREATE INDEX IF NOT EXISTS recipes_supply
    ON recipes(collection, state, cuisine);
CREATE INDEX IF NOT EXISTS licenses_supply
    ON licenses(recipe, scope, state, first, last);
CREATE INDEX IF NOT EXISTS pickup_booklets_club
    ON pickup_booklets(club);
