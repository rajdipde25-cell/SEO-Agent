# Module: auth.py

> 21 nodes · cohesion 0.22

## Key Concepts

- **Organization** (20 connections) — `backend/app/models/identity.py`
- **User** (15 connections) — `backend/app/models/identity.py`
- **OrgMembership** (13 connections) — `backend/app/models/identity.py`
- **auth.py** (9 connections) — `backend/app/api/auth.py`
- **OrgRole** (9 connections) — `backend/app/core/enums.py`
- **login()** (8 connections) — `backend/app/api/auth.py`
- **register()** (8 connections) — `backend/app/api/auth.py`
- **UserRegister** (7 connections) — `backend/app/api/auth.py`
- **Token** (6 connections) — `backend/app/api/auth.py`
- **UserOut** (6 connections) — `backend/app/api/auth.py`
- **Config** (5 connections) — `backend/app/api/auth.py`
- **identity.py** (4 connections) — `backend/app/models/identity.py`
- **BaseModel** (3 connections)
- **get_me()** (2 connections) — `backend/app/api/auth.py`
- **AsyncSession** (2 connections)
- **User** (2 connections)
- **verify_password()** (2 connections) — `backend/app/core/security.py`
- **Depends** (1 connections)
- **Authentication Router: handles user registration, JWT logins, and auth dependenc** (1 connections) — `backend/app/api/auth.py`
- **User / Organization / membership — the top of the Organization -> Project -> Web** (1 connections) — `backend/app/models/identity.py`
- **OAuth2PasswordRequestForm** (1 connections)

## Relationships

- [Database Schemas](Database_Schemas.md) (12 shared connections)
- [Module: deps.py](Module-_deps.py.md) (5 shared connections)
- [AI Provider Health Check](AI_Provider_Health_Check.md) (4 shared connections)
- [Core Enums & Types](Core_Enums_%26_Types.md) (3 shared connections)
- [Module: websites.py](Module-_websites.py.md) (3 shared connections)
- [Module: main.py](Module-_main.py.md) (1 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (1 shared connections)
- [API Routers: Issues & Users](API_Routers-_Issues_%26_Users.md) (1 shared connections)
- [Module: test_native_seo.py](Module-_test_native_seo.py.md) (1 shared connections)

## Source Files

- `backend/app/api/auth.py`
- `backend/app/core/enums.py`
- `backend/app/core/security.py`
- `backend/app/models/identity.py`

## Audit Trail

- EXTRACTED: 57 (46%)
- INFERRED: 68 (54%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*