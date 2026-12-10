CREATE TABLE recipes (
    recipe TEXT PRIMARY KEY,
    collection TEXT NOT NULL REFERENCES collections(collection),
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    serve INTEGER NOT NULL CHECK(serve>0),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'visible' CHECK(state IN ('visible','withdrawn')),
    UNIQUE(collection,title,author)
);
