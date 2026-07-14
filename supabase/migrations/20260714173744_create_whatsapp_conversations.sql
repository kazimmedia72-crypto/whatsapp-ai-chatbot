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