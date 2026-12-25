# Pausa AI agents

Final project (Baraah & Layan): AI agents for Pausa, a production house.
Board: https://pausa-agents.atlassian.net/jira/software/projects/PAUSA/boards/1

## Sprint 1: intake, classification and routing

| Item | What it does |
|---|---|
| US-1 (PAUSA-28) | Website inquiry form, `GET /` and `POST /inquiries` |
| US-2 (PAUSA-29) | Email intake, `POST /intake/email` (n8n posts the raw email, protected by `X-Intake-Token`) |
| US-3 (PAUSA-30) | Claude Haiku classifies into quote / maintenance / general / urgent |
| US-4 (PAUSA-31) | Routing: maintenance to the maintenance owner, urgent or unsure to a human |
| INF-3 (PAUSA-15) | CI: Ruff, Bandit, pip-audit, Gitleaks, pytest with 80% coverage gate |
| SPK-1 (PAUSA-17) | `spike/spk1_eval.py`: Haiku accuracy on 30 made-up Hebrew inquiries |

Rules that protect the client:
- Claude only classifies. It never decides prices.
- If Claude is unsure (confidence below 0.7), fails, or the inquiry is urgent, a person handles it and the lead gets a careful reply.
- No real customer data in tests or in the spike dataset. Secrets live only in `.env` (see `.env.example`).

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # fill in ANTHROPIC_API_KEY and PAUSA_INTAKE_TOKEN
set -a; source .env; set +a
uvicorn app.main:app --reload    # form at http://localhost:8000
pytest                           # tests + coverage report
python -m spike.spk1_eval        # SPK-1 (uses the real API, costs a few cents)
```

## Working rules

See [CONTRIBUTING.md](CONTRIBUTING.md): every commit and PR starts with the Jira key, AI-assisted code is labeled `ai-assisted`, and every PR is reviewed by the other team member.

Tech debt: DEBT-2 (PAUSA-19), SQLite storage to be replaced after the MVP. Notifications are written to an `outbox` table; real email sending comes with US-12.
