PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK(id=1),
    version INTEGER NOT NULL DEFAULT 1,
    map_id INTEGER NOT NULL DEFAULT 1,
    demo INTEGER NOT NULL CHECK(demo IN(0,1))
);
CREATE TABLE IF NOT EXISTS grade_ids (
    id INTEGER PRIMARY KEY CHECK(id BETWEEN 1 AND 5),
    original TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mappings (
    map_id INTEGER NOT NULL,
    grade_id INTEGER NOT NULL REFERENCES grade_ids(id),
    label TEXT NOT NULL COLLATE NOCASE,
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
    PRIMARY KEY(map_id, grade_id),
    UNIQUE(map_id, label), UNIQUE(map_id, priority)
);
CREATE VIEW IF NOT EXISTS grades AS
    SELECT i.id, i.original, m.label, m.priority
    FROM grade_ids i JOIN mappings m ON m.grade_id=i.id
    JOIN settings s ON s.map_id=m.map_id;
CREATE TABLE IF NOT EXISTS people (
    id TEXT PRIMARY KEY,
    login TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT,
    name TEXT NOT NULL,
    title TEXT NOT NULL,
    team TEXT NOT NULL,
    grade_id INTEGER NOT NULL REFERENCES grade_ids(id),
    admin INTEGER NOT NULL DEFAULT 0 CHECK(admin IN (0,1))
);
CREATE TABLE IF NOT EXISTS sessions (
    digest TEXT PRIMARY KEY,
    person TEXT NOT NULL REFERENCES people(id),
    context TEXT NOT NULL,
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS docs (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES people(id),
    team TEXT NOT NULL,
    title TEXT NOT NULL, topic TEXT NOT NULL,
    body TEXT NOT NULL, keywords TEXT NOT NULL,
    slot TEXT CHECK(slot IN ('A','B')),
    amount INTEGER CHECK(amount BETWEEN 0 AND 9999999999999),
    metric TEXT NOT NULL DEFAULT '',
    grade_id INTEGER NOT NULL REFERENCES grade_ids(id),
    access TEXT NOT NULL CHECK(access IN ('organization','team','invited')),
    published INTEGER NOT NULL CHECK(published IN (0,1)),
    updated TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 1,
    CHECK((slot IS NULL AND amount IS NULL) OR
        (slot IS NOT NULL AND amount IS NOT NULL AND length(metric)>0))
);
CREATE TABLE IF NOT EXISTS grants (
    doc TEXT REFERENCES docs(id) ON DELETE CASCADE,
    person TEXT REFERENCES people(id),
    permission TEXT NOT NULL CHECK(permission IN ('read','edit','owner')),
    PRIMARY KEY(doc, person)
);
CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY, person TEXT NOT NULL REFERENCES people(id),
    prompt TEXT NOT NULL, created TEXT NOT NULL,
    selected TEXT NOT NULL, version INTEGER NOT NULL, trace TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS question_owners ON questions(person,created DESC);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, created TEXT NOT NULL,
    actor TEXT NOT NULL REFERENCES people(id), action TEXT NOT NULL,
    details TEXT NOT NULL, version INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY, actor TEXT NOT NULL REFERENCES people(id),
    version INTEGER NOT NULL, expires INTEGER NOT NULL,
    changes TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
    id TEXT PRIMARY KEY, creator TEXT NOT NULL REFERENCES people(id),
    recipient TEXT NOT NULL REFERENCES people(id), note TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','granted','declined','cancelled')),
    created TEXT NOT NULL, resolved TEXT
);
CREATE INDEX IF NOT EXISTS requests_to ON requests(recipient,state);
CREATE INDEX IF NOT EXISTS requests_from ON requests(creator,state);
