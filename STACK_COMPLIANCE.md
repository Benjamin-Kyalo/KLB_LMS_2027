# KLB LMS 2027 stack compliance

Approved stack:

> React + JavaScript + Python + Django REST Framework + PostgreSQL

Status: **compliant** for the current build.

## Frontend

Approved files and packages:

- `frontend/package.json`
  - Runtime dependencies: `react`, `react-dom`, `react-router-dom`
  - Build tool: `react-scripts`
  - No `axios`, `styled-components`, `responsivevoice`, TypeScript or other UI/animation libraries
- `frontend/public/index.html`
- `frontend/src/**/*.js`
- `frontend/src/styles.css`
- Official PNG brand assets in `frontend/public/assets/brand/`

All application code is JavaScript/JSX. Styling is plain CSS. API calls use the browser's built-in `fetch`.

Removed from the frontend:

- `styled-components`
- `axios`
- `responsivevoice`
- Broken imports of `reportWebVitals` and `assets/css/main.css`
- Placeholder footer links and non-functional sign-in button

## Backend

Approved files and packages:

- `backend/requirements.txt`
  - `Django==5.2.5`
  - `djangorestframework==3.16.1`
  - `psycopg2-binary==2.9.10`
- Python packages/apps: `klb_config`, `users`, `learning`, `api`
- `backend/manage.py`

No PHP, Node.js runtime, Ruby, TypeScript or other backend language is used. CORS is implemented with a small Python middleware in `backend/api/middleware.py`; no `django-cors-headers` or `django-filter` dependency is present.

Authentication uses Django REST Framework tokens. Permissions are DRF permission classes plus explicit role checks.

## Database

`backend/klb_config/settings.py` uses:

```python
ENGINE = "django.db.backends.postgresql"
NAME = LMS_2027
USER = postgres
PASSWORD = from .env
HOST = localhost
PORT = 5432
```

Django ORM migrations are the only schema mechanism. The earlier `backend/init-db.sql` was removed.

## Verification

| Check | Evidence |
| --- | --- |
| `npm run build` | Compiled successfully with React Scripts |
| `npm install` | Only approved runtime dependencies plus `react-scripts` |
| `python manage.py check` | 0 issues |
| `python manage.py test` | 9 API journey tests passed |
| File scan | No `.ts`, `.tsx`, `.php`, `styled-components`, `axios` or `responsivevoice` imports in active source |
| Asset scan | Brand assets are valid PNG files |

## Notes

- `react-scripts` is a development/build dependency; the shipped frontend output is static JavaScript/CSS/HTML.
- `.env` values are read by Django through a small standard-library loader in `settings.py`.
- `frontend/.env` contains only `REACT_APP_` values that are safe to expose in the browser.
- The npm install reported transitive dependency advisories from the React Scripts toolchain. No unapproved runtime library was added to resolve them.
