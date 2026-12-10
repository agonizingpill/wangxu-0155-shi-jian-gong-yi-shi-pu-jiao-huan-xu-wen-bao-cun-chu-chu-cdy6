CREATE TABLE notes (
    note TEXT PRIMARY KEY,
    recipe TEXT NOT NULL REFERENCES recipes(recipe),
    kind TEXT NOT NULL CHECK(kind IN ('ingredients','storage','credit','serving')),
    words TEXT NOT NULL,
    page INTEGER NOT NULL CHECK(page>0),
    source TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'live' CHECK(state IN ('live','removed')),
    UNIQUE(recipe,kind,page)
);
