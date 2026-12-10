CREATE TABLE dialogs (
    dialog TEXT PRIMARY KEY,
    collection TEXT NOT NULL REFERENCES collections(collection),
    visitor TEXT NOT NULL,
    day INTEGER NOT NULL,
    phrase TEXT NOT NULL,
    scope TEXT NOT NULL CHECK(scope IN ('title','excerpt')),
    recipe TEXT REFERENCES recipes(recipe),
    recipe_revision INTEGER,
    collection_revision INTEGER,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','clarify','expired'))
);
CREATE TABLE cited_sections (
    dialog TEXT NOT NULL REFERENCES dialogs(dialog),
    turn TEXT NOT NULL,
    note TEXT NOT NULL REFERENCES notes(note),
    note_revision INTEGER NOT NULL,
    license_key TEXT NOT NULL REFERENCES licenses(license_key),
    license_revision INTEGER NOT NULL,
    PRIMARY KEY(dialog,turn,note)
);
