# Proactive IVR Call Resolution with Google ADK

An anonymised UK retail-banking agent-assist proof of concept built with Google Agent Development Kit (ADK) and Gemini 2.5 Flash. The ADK web playground is the user interface.

## What it does

- Searches the local SOP portfolio before answering banking-service questions
- Provides grounded agent-assist responses with SOP citations
- Protects sensitive authentication information in its agent instructions
- Calculates the illustrative AHT, FCR, capacity, and annual-benefit scenario
- Records public regulatory references alongside applicable SOPs

All SOP content is synthetic demonstration material, not real bank policy.

## Setup

```bash
uv sync
cp .env.example .env
```

In `.env`, add your Gemini API key:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```

`.env` is Git-ignored. Do not commit or share the key.

## Run the web UI

```bash
uv run adk web --port 8000 .
```

Open [http://localhost:8000](http://localhost:8000), select `ivr_agent`, and ask a question such as:

```text
My debit card was stolen. What should I do?
```

The playground supports hot reload while `ivr_agent/agent.py` is open. ADK loads the project `.env` when it starts.

## Run tests

```bash
uv run pytest
```

## Generate PDFs

```bash
uv run python tools/generate_pdfs.py
```

Generated SOP and business-case PDFs are written to `output/pdf/`.

## Project layout

```text
ivr_agent/agent.py          Google ADK agent and its tools
data/sops.json              Synthetic UK retail-banking knowledge portfolio
src/ivr_resolution/         Retrieval, document loading, and impact calculation
tools/generate_pdfs.py      Reproducible PDF portfolio generator
output/pdf/                 Generated handbook, summary, and individual SOPs
```
