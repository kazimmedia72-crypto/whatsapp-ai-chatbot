# WhatsApp AI Chatbot

A production-ready Python FastAPI chatbot that connects the **Meta WhatsApp Cloud API** with **Google Gemini AI**. Incoming WhatsApp messages are forwarded to Gemini, and the AI reply is sent back through the WhatsApp Business API. Conversation history is persisted in **Supabase** so the bot remembers context per user.

## Features

- **Webhook verification** — Meta-compatible `GET /webhook` handshake with `hub.verify_token`.
- **Message handling** — `POST /webhook` parses inbound text messages, deduplicates, and replies.
- **Google Gemini AI** — context-aware replies using `google-generativeai` with configurable system instruction and model.
- **Conversation persistence** — per-phone-number history stored in Supabase Postgres.
- **Structured logging** — JSON-friendly stdout logs via Python `logging`.
- **Health check** — `GET /health` endpoint for Cloud Run probes.
- **Dockerized** — slim Python 3.12 image, runs on any container host.
- **Cloud Run ready** — `cloudbuild.yaml`, `app.yaml`, and step-by-step deploy guide.

## Project Structure

```
.
├── app/
│   ├── __init__.py
│   ├── config.py          # Pydantic settings (env-driven)
│   ├── logging_config.py   # Structured logging setup
│   ├── main.py             # FastAPI app factory + entrypoint
│   ├── webhook.py          # GET/POST webhook routes + message parsing
│   ├── whatsapp.py         # Meta WhatsApp Cloud API client
│   ├── gemini.py           # Google Gemini AI integration
│   └── supabase_client.py  # Conversation persistence
├── Dockerfile
├── requirements.txt
├── .env.example
├── app.yaml                # Cloud Run service config
├── cloudbuild.yaml         # Cloud Build pipeline
└── README.md
```

## Prerequisites

1. **Meta Developer Account** with a WhatsApp Business app.
2. A **WhatsApp Business phone number** configured in the Meta App Dashboard.
3. A **Google AI Studio API key** for Gemini — get one at <https://aistudio.google.com/app/apikey>.
4. A **Supabase project** (or remove persistence if not needed).
5. The **Google Cloud CLI** (`gcloud`) installed and authenticated.

## Local Development

```bash
# 1. Clone and install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 3. Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

### Exposing the webhook locally

Meta needs a public HTTPS URL to reach your local server. Use Cloudflare Tunnel or ngrok:

```bash
# Cloudflare Tunnel (recommended, free)
cloudflared tunnel --url http://localhost:8080

# or ngrok
ngrok http 8080
```

Then set the webhook URL in the Meta App Dashboard to:

```
https://<your-tunnel-url>/webhook
```

Use the `WHATSAPP_VERIFY_TOKEN` value from your `.env` when prompted by Meta.

## Configuration

All settings are environment variables (see `.env.example`):

| Variable | Description |
|---|---|
| `WHATSAPP_TOKEN` | Meta permanent access token for the WhatsApp Business API. |
| `WHATSAPP_PHONE_NUMBER_ID` | Phone number ID from the Meta dashboard. |
| `WHATSAPP_VERIFY_TOKEN` | Arbitrary string you choose; Meta uses it to verify your webhook. |
| `WHATSAPP_API_VERSION` | Meta Graph API version (default `v21.0`). |
| `GEMINI_API_KEY` | Google AI Studio API key. |
| `GEMINI_MODEL` | Gemini model name (default `gemini-1.5-flash`). |
| `GEMINI_SYSTEM_INSTRUCTION` | System prompt shaping the bot's persona. |
| `CONVERSATION_HISTORY_LIMIT` | Number of past messages sent as context (default `20`). |
| `SUPABASE_URL` | Supabase project URL. |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key (server-side only). |
| `PORT` | Server port (Cloud Run injects this automatically). |
| `LOG_LEVEL` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/webhook` | Meta webhook verification handshake. |
| `POST` | `/webhook` | Receives inbound WhatsApp messages. |
| `GET` | `/health` | Health check for Cloud Run probes. |

## Docker

```bash
docker build -t whatsapp-ai-chatbot .
docker run -p 8080:8080 --env-file .env whatsapp-ai-chatbot
```

## Deploy to Google Cloud Run

### Option A — One-command deploy

```bash
gcloud run deploy whatsapp-ai-chatbot \
  --source . \
  --region us-central1 \
  --port 8080 \
  --memory 512Mi \
  --cpu 1 \
  --concurrency 80 \
  --max-instances 10 \
  --min-instances 0 \
  --timeout 60 \
  --allow-unauthenticated \
  --set-env-vars "WHATSAPP_API_VERSION=v21.0"
```

When prompted, grant the required permissions and choose your project. Then set the remaining secrets:

```bash
gcloud run services update whatsapp-ai-chatbot \
  --region us-central1 \
  --set-env-vars "WHATSAPP_TOKEN=...,WHATSAPP_PHONE_NUMBER_ID=...,WHATSAPP_VERIFY_TOKEN=...,GEMINI_API_KEY=...,SUPABASE_URL=...,SUPABASE_SERVICE_ROLE_KEY=..."
```

For production, use **Secret Manager** instead of plaintext env vars:

```bash
# Create secrets
echo -n "your_token" | gcloud secrets create whatsapp_token --data-file=-
echo -n "your_key"   | gcloud secrets create gemini_api_key --data-file=-

# Grant Cloud Run access
gcloud run services update whatsapp-ai-chatbot \
  --region us-central1 \
  --set-secrets "WHATSAPP_TOKEN=whatsapp_token:latest,GEMINI_API_KEY=gemini_api_key:latest"
```

### Option B — Cloud Build pipeline

```bash
# Trigger a build + deploy
gcloud builds submit --config cloudbuild.yaml .
```

### After deployment

1. Copy the Cloud Run service URL (e.g. `https://whatsapp-ai-chatbot-xxxx.run.app`).
2. In the Meta App Dashboard, set the webhook URL to `https://<service-url>/webhook`.
3. Subscribe to the `messages` webhook field.
4. Send a WhatsApp message to your business number — the bot should reply.

## How It Works

```
User sends WhatsApp message
        │
        ▼
Meta Cloud API  ──POST──▶  /webhook  (FastAPI)
                               │
                    ┌──────────┴──────────┐
                    │  Parse message       │
                    │  Save user msg to    │
                    │  Supabase            │
                    │  Fetch history       │
                    └──────────┬──────────┘
                               │
                        Gemini.generate_content()
                               │
                    ┌──────────┴──────────┐
                    │  Save AI reply to    │
                    │  Supabase            │
                    │  Send reply via      │
                    │  WhatsApp API        │
                    └─────────────────────┘
```

## Security Notes

- **Never commit `.env`** — it contains secrets. The `.gitignore` excludes it.
- The `/webhook` POST endpoint is open (Meta requires it). In production, consider validating Meta's `X-Hub-Signature-256` header for request authenticity.
- Supabase service role key bypasses RLS — keep it server-side only.
- Use Secret Manager for all secrets in Cloud Run production deployments.

## License

MIT
