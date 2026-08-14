# Module: deps.py

> 18 nodes · cohesion 0.14

## Key Concepts

- **security.py** (8 connections) — `backend/app/core/security.py`
- **get_current_user()** (7 connections) — `backend/app/api/deps.py`
- **get_current_org_id()** (5 connections) — `backend/app/api/deps.py`
- **deps.py** (4 connections) — `backend/app/api/deps.py`
- **encrypt_secret()** (4 connections) — `backend/app/core/security.py`
- **create_access_token()** (3 connections) — `backend/app/core/security.py`
- **decode_access_token()** (3 connections) — `backend/app/core/security.py`
- **decrypt_secret()** (3 connections) — `backend/app/core/security.py`
- **_fernet()** (3 connections) — `backend/app/core/security.py`
- **AsyncSession** (2 connections)
- **User** (2 connections)
- **hash_password()** (2 connections) — `backend/app/core/security.py`
- **Any** (2 connections)
- **Depends** (1 connections)
- **Common dependencies for API routing (Authentication and Organization contexts).** (1 connections) — `backend/app/api/deps.py`
- **Resolve the organization the user belongs to from the JWT token or DB.** (1 connections) — `backend/app/api/deps.py`
- **Password hashing, JWT issuance/verification, and symmetric encryption for secret** (1 connections) — `backend/app/core/security.py`
- **oauth2_scheme** (1 connections)

## Relationships

- [Module: auth.py](Module-_auth.py.md) (5 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (3 shared connections)
- [Module: main.py](Module-_main.py.md) (1 shared connections)

## Source Files

- `backend/app/api/deps.py`
- `backend/app/core/security.py`

## Audit Trail

- EXTRACTED: 44 (83%)
- INFERRED: 9 (17%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*