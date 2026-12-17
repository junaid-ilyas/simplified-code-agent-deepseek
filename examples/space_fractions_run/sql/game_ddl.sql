-- Space Fractions — game table (GameComponent data ownership).
-- Extracted from D. Detailed Technical Design > GameComponent > Data model / schema.
CREATE TABLE IF NOT EXISTS games (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  game_state TEXT NOT NULL DEFAULT 'Playing'
    CHECK (game_state IN ('Playing', 'Paused', 'GameOver')),
  score INTEGER NOT NULL DEFAULT 0,
  current_question_index INTEGER NOT NULL DEFAULT 0,
  total_questions INTEGER NOT NULL DEFAULT 0,
  question_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_games_user_id ON games (user_id);
CREATE INDEX IF NOT EXISTS idx_games_state ON games (game_state);
