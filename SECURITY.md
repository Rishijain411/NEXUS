# NEXUS — SECURITY.md
## Secret Management, No-Hardcode Rules, and Security Posture

---

## Cardinal Rule

> **No secret, credential, API key, token, password, or connection string may ever appear in any file committed to this repository — including comments, commit messages, log outputs, or error messages.**

Violations are treated as security incidents requiring rotation of the exposed credential.

---

## Secret Management Rules

### What Is a Secret

Any value that, if exposed, could grant unauthorized access:
- API keys (IMD, ISRO, OpenMeteo, FOIS, etc.)
- Database passwords (PostgreSQL, Neo4j)
- JWT signing secrets
- MLflow tracking server credentials
- Vector store credentials
- Any bearer token or OAuth secret

### Where Secrets Live

| Location | Allowed? |
|---------|---------|
| Environment variables (`.env` file, gitignored) | ✅ Yes |
| Cloud secrets manager (AWS SSM, GCP Secret Manager) | ✅ Yes |
| CI/CD secrets (GitHub Actions secrets) | ✅ Yes |
| `.env.example` (key names only, no values) | ✅ Yes |
| Source code (any file in the repo) | ❌ Never |
| Docker Compose `environment:` with literal values | ❌ Never |
| Commit messages | ❌ Never |
| Log output | ❌ Never |
| Error messages | ❌ Never |
| Jupyter notebook output cells | ❌ Never |

### Loading Secrets in Code

```python
# CORRECT — load from environment, fail fast if missing
import os
from functools import lru_cache

@lru_cache
def get_settings():
    api_key = os.environ.get("IMD_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "IMD_API_KEY is not set. See .env.example for required variables."
        )
    return api_key

# FORBIDDEN — hardcoded secret
API_KEY = "abc123xyz"  # ← never do this
```

### Secret Rotation

If a secret is accidentally committed:
1. Immediately rotate the credential with the provider
2. Force-push to remove from history (coordinate with team)
3. Run `git log --all --grep="<partial secret>"` to confirm removal
4. File a security incident report

---

## No-Hardcode Rules

Beyond secrets, these values must also be externalized:

| Value | Where to Externalize |
|-------|-------------------|
| Database connection strings | `DATABASE_URL` environment variable |
| API base URLs | `IMD_API_URL`, `OPENMETEO_URL`, etc. in `.env.example` |
| Feature flags | `DATA_MODE` environment variable |
| Model registry URI | `MLFLOW_TRACKING_URI` environment variable |
| Frontend API URL | `NEXT_PUBLIC_API_URL` environment variable |
| Log levels | `LOG_LEVEL` environment variable |

---

## Database Security

- PostgreSQL runs on a non-default port in production (change `POSTGRES_PORT` in `.env`)
- No `postgres` superuser for application connections — use a dedicated `nexus_app` role with minimum required privileges
- Connection strings use SSL in production (`?sslmode=require`)
- Database migrations run with a separate `nexus_migrate` role in CI

---

## API Security

- All API endpoints require authentication in production (JWT or API key header)
- Rate limiting applied at the API gateway level
- Input validation via Pydantic — no raw request body passed to database queries
- CORS configured to allow only known origins (`ALLOWED_ORIGINS` environment variable)
- No sensitive data in URL parameters — plant IDs and dates only, never credentials

---

## Frontend Security

- No API keys in `apps/web/` source code
- `NEXT_PUBLIC_*` variables are public by design — never put secrets in them
- Content Security Policy headers configured
- No `dangerouslySetInnerHTML` without sanitization

---

## CI/CD Security

- GitHub Actions secrets are used for all credentials in CI
- No secrets in workflow YAML files
- `make demo` runs in fixture mode in CI — no live API credentials required
- Dependency scanning: `pip-audit` runs on every PR (added at M8)

---

## Fixture Mode Security

Even in fixture mode, security rules apply:
- Fixture data files contain no real personal data or credentials
- `DATA_MODE=fixture` is the default — live mode requires explicit opt-in
- Fixture data is committed to the repository and must be reviewed for accidental inclusion of real data

---

## Reporting Security Issues

Do not file public GitHub issues for security vulnerabilities. Contact the project maintainer directly with:
- Description of the vulnerability
- Steps to reproduce
- Potential impact

Response time: 24 hours for critical, 72 hours for non-critical.
