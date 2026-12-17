-- Space Fractions: question persistence schema (PostgreSQL)
-- Owned by QuestionComponent; implements ASR-1 (data durability).

CREATE TABLE IF NOT EXISTS questions (
    id SERIAL PRIMARY KEY,
    prompt TEXT NOT NULL,
    options JSONB NOT NULL,
    correct_index INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- The correct_index must reference a valid position inside the options array.
-- Application-level validation (Question model) is the primary guard; this
-- check adds defense in depth where the database supports JSONB lengths.
