# RSI Platform V1 Starter Kit

A private-deployment starter for a general-purpose Recursive Self-Improvement platform.

## V1 workflow
1. Create a task.
2. Register knowledge bases and skills.
3. Execute a baseline run.
4. Evaluate the run.
5. Create an improvement experiment and candidate.
6. Run candidate evaluation.
7. Request human approval.
8. Promote the candidate only after approval.

The included demo uses deterministic mock execution/evaluation so the control loop works without an LLM. Replace the adapters in `app/services/` with LangGraph and an OpenAI-compatible local model endpoint.

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000/docs  
Health: http://localhost:8000/health

Create demo data and run the loop:

```bash
python scripts/demo_flow.py
```

The demo creates a task, runs a baseline, creates a candidate, evaluates it, requests approval, and promotes it.

## Important V1 design decisions
- PostgreSQL is the source of truth for metadata and state.
- Git is the intended source of truth for versioned skills/prompts/workflows.
- MinIO is intended for large traces and artifacts.
- Every execution stores an immutable asset snapshot.
- Candidate promotion requires an explicit approval record.
- The demo evaluator is synthetic; do not treat its scores as real model quality.

## Project layout

```text
app/
  api/              FastAPI routes
  db/               SQLAlchemy models and database session
  schemas/           Pydantic request/response schemas
  services/          execution, evaluation, improvement, promotion
  main.py
database/
  init.sql           PostgreSQL schema reference
openapi/
  openapi.yaml       API contract starter
scripts/
  demo_flow.py       End-to-end demo
deployment/
  docker-compose.yml
```

## Next production-hardening steps
1. Add OIDC/SSO and RBAC; the starter has no authentication.
2. Add a sandbox with strict filesystem/network isolation before executing generated code.
3. Add Alembic migrations and CI migration tests.
4. Replace mock adapters with LangGraph + local model adapters.
5. Add benchmark dataset versioning, blind holdout sets, repeated trials, and evaluator calibration.
6. Add an outbox pattern for reliable event delivery.
7. Pin container images and scan dependencies before production use.
