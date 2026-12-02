# Threat model and decisions

| Boundary | Threat | Control |
| --- | --- | --- |
| Browser and API | Forged state changes, script injection or credential disclosure | Cookie origin checks, explicit CORS and hosts, CSP, Secure HttpOnly cookies, and private cache controls |
| TLS edge and private proxy | Forged forwarding headers or shared rate-limit identity | The TLS edge overwrites its client header, Nginx accepts it from a fixed peer and overwrites the app header, and FastAPI accepts that header from Nginx only |
| Users and PostgreSQL | Cross-account data access or conflicting edits | Scoped reads, ownership checks, database constraints, per-account write serialization and atomic cache versions |
| Authentication | Reused refresh tokens, stale email links or password guessing | Token families, locked single-use token updates, current-password checks, login rate limiting and bcrypt admission |
| Worker and SMTP relay | Lost, stale or duplicate delivery | Transactional outbox, persisted leases, token checks, bounded backoff and SMTP TLS |
| Backups and operations | Disclosure of financial records or credential digests | Least-privilege database roles, restricted metrics, encrypted off-host backups and deliberate retention |

## Decisions

- **PostgreSQL is authoritative.** Financial values and report invalidation versions commit together. Redis serves expiring derived reports. A cache error can fall back to SQL, while failure of the shared Redis rate limiter returns a temporary service error. Protect the shared Redis deployment from memory pressure.
- **One denomination per account.** Record the currency at account creation or migration. Values use `numeric(12,2)`. Conversion, multi-currency aggregation and per-currency rounding rules are outside the product scope.
- **A row represents outstanding delivery.** Beat polls through the existing Celery broker. Missing polls leave the rows in PostgreSQL. Workers use a bounded lease and check that a token is current before SMTP. The send can race with a newer token and deliver a link that is already invalid. A crash after SMTP acceptance and before acknowledgement can repeat the email. SMTP supplies no shared transactional acknowledgement with PostgreSQL.
- **Reports are computed on demand.** Scheduled warming created unbounded account fan-out with no saved report artifact. The balance trend remains a bounded, supported API route. Legacy OAuth tables and old Celery task names remain for compatibility. The UI exposes no OAuth or audit export.
- **Browser sessions use cookie rotation.** Web Locks coordinate recovery where supported. Older access tokens without a family claim expire on their original schedule or are invalidated by the global account version. New sessions carry an explicit family claim. Registration intentionally reports duplicate identity conflicts. Reset initiation returns a generic response.
- **Compromise assumptions.** A malicious deployment administrator, compromised application signing key or database superuser is outside the application trust boundary. Signing key rotation invalidates JWTs and can require reissuing pending account mail. Keep migrations, registry publication and backup access limited to designated operators.
