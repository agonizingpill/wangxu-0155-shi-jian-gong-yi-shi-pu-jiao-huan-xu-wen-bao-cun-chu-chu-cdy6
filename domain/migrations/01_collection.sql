CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE collections (
    collection TEXT PRIMARY KEY,
    club TEXT NOT NULL,
    language TEXT NOT NULL CHECK(language IN ('en','zh','es')),
    editor TEXT NOT NULL,
    topic TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'sharing' CHECK(state IN ('sharing','held')),
    UNIQUE(club,topic)
);
