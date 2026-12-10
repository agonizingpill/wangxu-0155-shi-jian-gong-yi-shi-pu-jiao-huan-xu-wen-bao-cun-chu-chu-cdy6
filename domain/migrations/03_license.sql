CREATE TABLE licenses (
    license_key TEXT PRIMARY KEY,
    recipe TEXT NOT NULL REFERENCES recipes(recipe),
    contributor TEXT NOT NULL,
    scope TEXT NOT NULL CHECK(scope IN ('title','excerpt')),
    first INTEGER NOT NULL,
    last INTEGER NOT NULL CHECK(last>first),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'granted' CHECK(state IN ('granted','revoked')),
    UNIQUE(recipe,scope,first)
);
