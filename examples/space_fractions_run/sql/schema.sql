-- Space Fractions — combined PostgreSQL schema.
-- Applied by docker-compose on first boot. Executed as a unit in CI/local
-- postgres environments. The three DDL files in this directory are kept as
-- the canonical component-level deliverables referenced by the architecture.
\ir game_ddl.sql
\ir question_ddl.sql
\ir user_ddl.sql

-- Seed a default admin user (password: admin123) and a starter question set.
INSERT INTO users (id, username, password_hash, role)
VALUES ('00000000-0000-4000-8000-000000000001', 'admin', '$2b$10$7JB720yubVSZvUI0rEqK/.VqGOZTH.ulu33dHOiBE8ByOhJIrdAu2', 'admin')
ON CONFLICT (id) DO NOTHING;

INSERT INTO questions (id, prompt, options, correct_answer_index, explanation)
VALUES
  ('q-001', 'What is 1/2 + 1/4?', '["1/6","2/6","3/4","1/8"]'::jsonb, 2, '1/2 = 2/4, so 2/4 + 1/4 = 3/4.'),
  ('q-002', 'What is 2/3 of 12?', '["8","6","4","9"]'::jsonb, 0, '2/3 * 12 = 24/3 = 8.'),
  ('q-003', 'Which fraction is equivalent to 3/6?', '["1/3","1/2","2/3","3/4"]'::jsonb, 1, '3/6 reduces to 1/2.'),
  ('q-004', 'What is 3/5 - 1/5?', '["4/5","2/5","1/5","3/5"]'::jsonb, 1, '3/5 - 1/5 = 2/5.'),
  ('q-005', 'What is 1/3 + 1/6?', '["2/9","1/2","2/6","3/6"]'::jsonb, 1, '1/3 = 2/6, so 2/6 + 1/6 = 3/6 = 1/2.')
ON CONFLICT (id) DO NOTHING;
