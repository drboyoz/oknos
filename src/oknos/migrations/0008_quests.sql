-- NULL on old attempts. Infer their level from placement in the course being viewed.
ALTER TABLE attempts ADD COLUMN study_level TEXT;

CREATE TABLE dialogue_listens (
    curriculum TEXT NOT NULL,
    stage TEXT NOT NULL,
    block_id TEXT NOT NULL,
    heard_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('play', 'self')),
    PRIMARY KEY (curriculum, stage, block_id)
);

CREATE TABLE quest_finishes (
    curriculum TEXT NOT NULL,
    stage TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    PRIMARY KEY (curriculum, stage)
);
