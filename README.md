# Proactive IVR Call Resolution with GenAI

A deliberately small Python proof of concept for a large UK retail bank. The solution uses telemetry and retrieval-augmented generation (RAG) to help contact-centre agents resolve customer queries during an IVR-assisted call. It retrieves relevant SOPs and process guidance, dynamically selects the amount of context, ranks the results, and asks an OpenAI model for a grounded response.

The bank is intentionally anonymised. No customer data, confidential process material, or institution-specific branding is included.

## What it demonstrates

- Hybrid retrieval: normalized BM25-style keyword scoring (40%) plus OpenAI embeddings (60%)
- Dynamic top-k: retrieves 3–5 documents based on query breadth, capped at 6
- Context ranking and source IDs in generated answers
- A safety prompt that prohibits collection of PINs, passwords, one-time passcodes, and full card numbers
- JSONL telemetry for latency, retrieval score, model, and sources
- A business-impact model connecting 10% lower AHT to capacity and FCR indicators

The included current-account, card, cash-machine, payment, digital-banking, and KYC SOPs are fictional examples. They must not be treated as the policy of any real financial institution.

## UK portfolio coverage

The knowledge base contains 17 compact documents covering representative UK retail-banking journeys:

| Portfolio area | Example call reasons |
| --- | --- |
| Current accounts | Overdraft difficulty, address changes, cash-machine disputes |
| Cards and payments | Lost cards, declines, Direct Debits, Faster Payments, APP scams |
| Savings | Cash ISA withdrawals and flexible-ISA considerations |
| Lending | Credit-card, personal-loan, and mortgage payment difficulty |
| Servicing | Digital access, complaints, bereavement, third-party authority |
| Customer support | Vulnerability, accessibility, and specialist escalation |

Several records include a `source_url` to current public guidance from the FCA, GOV.UK, or the Financial Ombudsman Service. Those links supply regulatory context; the operational steps remain synthetic and require review by the bank's legal, compliance, fraud, product, and operations owners before any real use.

## Solution flow

1. Receive the caller's transcribed query from an IVR or agent desktop.
2. Search SOPs using keyword relevance and OpenAI embeddings.
3. Adjust top-k based on the breadth of the query.
4. Rank and pass the best context to the response model.
5. Generate concise next-best actions with SOP source IDs.
6. Record retrieval and latency telemetry for later evaluation.

## Setup with `uv`

```bash
uv sync
export OPENAI_API_KEY="your-api-key"
```

Resolve a call reason:

```bash
uv run ivr-resolve resolve "My debit card was stolen. What should I do?"
```

Set another available response model if needed:

```bash
OPENAI_MODEL="your-model-id" uv run ivr-resolve resolve "The cash machine debited me but gave no cash"
```

The default response model is `gpt-5.6-luna`; embeddings use `text-embedding-3-small`.

## Illustrative business case

```bash
uv run ivr-resolve impact
```

Default assumptions:

- 24 million calls per year
- 8.5-minute average handling time
- 10% AHT reduction
- $24 fully loaded agent cost per hour
- 2 percentage-point illustrative FCR lift

These assumptions produce 340,000 saved hours, 11.11% potential capacity gain, 480,000 additional first-call resolutions, and **$8.16 million estimated annual benefit**.

The framework links three operational measures:

- **Average handling time:** a projected reduction from 8.5 to 7.65 minutes
- **First-call resolution:** an illustrative improvement from 70% to 72%
- **Agent productivity:** 340,000 hours released, equivalent to 11.11% potential capacity gain

This is a scenario, not a guaranteed saving. Production validation should measure containment, answer quality, adoption, average handling time, repeat calls, first-call resolution, and cost per contact. Currency and cost assumptions can be changed through the CLI.

Example with organisation-approved inputs:

```bash
uv run ivr-resolve impact \
  --annual-calls 24000000 \
  --aht-minutes 8.5 \
  --aht-reduction 10 \
  --agent-cost 24
```

## Production considerations

- Replace the fictional JSON knowledge base with approved, versioned SOP content.
- Apply role-based access, data minimisation, redaction, retention, and audit controls.
- Require human confirmation for regulated, fraud-related, or financially consequential actions.
- Evaluate retrieval recall, groundedness, citation accuracy, safety, latency, and cost before rollout.
- Monitor outcomes by call reason and route low-confidence answers to a trained colleague.

## Tests

```bash
uv run pytest
```

Tests use a fake embeddings client and do not call the OpenAI API.

## Project layout

```text
data/sops.json             Fictional banking knowledge base
src/ivr_resolution/        Retrieval, generation, telemetry, CLI, impact model
tests/                     Unit tests
```
