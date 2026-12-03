# ADR-006 — Admin login: signed session cookie

## Status
Accepted (Admin, 2026-10-18)

## Context
MVP has a single admin login (D6), the API must stay stateless, and voter data is only visible to logged-in users (C5).

## Options
| Option | Pros | Cons | Cost | Scales? |
|--------|------|------|------|---------|
| **Signed httpOnly session cookie + argon2 password hash from configuration** | Stateless; not readable by JS; easy to extend to users table | Needs CSRF protection | Low | Yes |
| JWT bearer token | Common | Token in JS storage (XSS); hard logout | Medium | Yes |
| HTTP Basic | Trivial | Poor UX; password on every request | Very low | Poor |

## Decision
Login checks the password against an **argon2** hash supplied through configuration, then issues a **signed, time-limited, httpOnly, Secure, SameSite=strict** cookie (`itsdangerous`). State-changing requests also require a CSRF token (double-submit). Failed logins are rate-limited.

## Consequences
- Moving to multiple operators later means adding a `users` table. The cookie format stays the same.
- Logout is enforced by cookie expiry plus a server-side "session version" setting that can be bumped to invalidate all sessions.
- Logout deletes the cookie in the browser but does not revoke a copied cookie: the session is a stateless signed token, so a copy stays valid until it expires or until `session_version` is bumped (which logs everybody out). The lifetime default is 120 minutes (`session_ttl_minutes`, was 480; changed 2026-12-03 after the security review, optimizer round 4 finding 3). A server-side session list with a revoke option would need a table and a migration and is not planned while there is one operator.
