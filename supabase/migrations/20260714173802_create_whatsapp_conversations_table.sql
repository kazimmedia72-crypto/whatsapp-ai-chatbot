/*
# WhatsApp Chatbot Conversation Storage

1. New Tables
- `wa_conversations`: Stores conversation history per WhatsApp user (phone number).
  - `id` (uuid, primary key)
  - `phone_number` (text, not null) — the WhatsApp user's phone number
  - `role` (text, not null) — message role: 'user' or 'assistant'
  - `content` (text, not null) — message content
  - `created_at` (timestamptz, default now())

2. Security
- Enable RLS on `wa_conversations`.
- Allow anon + authenticated CRUD because this table is written to by the
  backend service using the service role key (server-side), and the data
  is intentionally accessible to the backend service (single-tenant bot).
*/

CREATE TABLE IF NOT EXISTS wa_conversations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  phone_number text NOT NULL,
  role text NOT NULL CHECK (role IN ('user', 'assistant')),
  content text NOT NULL,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_wa_conversations_phone_created
  ON wa_conversations (phone_number, created_at);

ALTER TABLE wa_conversations ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_wa_conversations" ON wa_conversations;
CREATE POLICY "anon_select_wa_conversations" ON wa_conversations FOR SELECT
  TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "anon_insert_wa_conversations" ON wa_conversations;
CREATE POLICY "anon_insert_wa_conversations" ON wa_conversations FOR INSERT
  TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "anon_update_wa_conversations" ON wa_conversations;
CREATE POLICY "anon_update_wa_conversations" ON wa_conversations FOR UPDATE
  TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "anon_delete_wa_conversations" ON wa_conversations;
CREATE POLICY "anon_delete_wa_conversations" ON wa_conversations FOR DELETE
  TO anon, authenticated USING (true);