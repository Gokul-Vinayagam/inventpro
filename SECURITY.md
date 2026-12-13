# Security Policy

## Scope & Threat Model

InventPro is designed as a **local, single-machine, offline-first** desktop web application bound to `127.0.0.1` (localhost). It is not intended to be exposed directly to the public internet without a reverse proxy, TLS termination, and additional production hardening.

Key security practices built into the repository:

- Passwords are hashed locally with Werkzeug (`generate_password_hash` / `check_password_hash`).
- Session signing uses a per-installation random `SECRET_KEY` persisted in the local data directory (or configured via `INVENTPRO_SECRET_KEY`).
- All user-owned tables enforce `user_id` scoping per authenticated session.
- SQLite database files and backups remain exclusively on the user's machine; no telemetry or cloud calls are made.
- Database restore verifies both the `.db` extension and the SQLite 3 file header before overwriting.

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 2.0.x   | Yes       |
| 1.0.x   | Upgrade to 2.0.x |

## Reporting a Vulnerability

If you discover a security issue (such as cross-user data leakage, XSS in templates, path traversal, or unsafe database handling), please **do not** open a public issue with exploit details.

Instead, email **gokul.techster@gmail.com** with:

- A clear description of the vulnerability and affected file(s)
- Steps to reproduce or a minimal proof of concept
- Any suggested fix if available

Reports will be acknowledged and addressed as promptly as possible.
