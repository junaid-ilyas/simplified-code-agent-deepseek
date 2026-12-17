-- Space Fractions: game persistence schema (PostgreSQL)
-- Owned by GameComponent; implements ASR-1 (data durability).
--
-- The SQLite implementation in src/storage/repository.py mirrors this schema
-- using SQLite-compatible types (TEXT/INTEGER) while keeping the same columns.

CREATE TABLE IF NOT EXISTS games (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(64),
    game_state JSONB NOT NULL,
    score INTEGER NOT NULL DEFAULT 0,
    total_questions INTEGER NOT NULL DEFAULT 0,
    correct_answers INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_games_user_id ON games (user_id);
