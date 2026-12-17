# KLB LMS 2027

A runnable KLB Learn LMS built with the approved stack only:

- **Frontend:** React 18 + JavaScript + React Router + plain CSS
- **Backend:** Python + Django 5.2 + Django REST Framework
- **Database:** PostgreSQL

Project root:

`D:\Bencode Technologies Ltd\LMS\KLB_LMS_2027`

---

## 1. Environment files

The project-level `.env` file is the single source for database settings and the local sign-in accounts. Django reads it directly; no extra Python package is required.

File: `D:\Bencode Technologies Ltd\LMS\KLB_LMS_2027\.env`

```env
DB_NAME=LMS_2027
DB_USER=postgres
DB_PASSWORD=Bmk@2026
DB_HOST=localhost
DB_PORT=5432

API_BASE_URL=http://127.0.0.1:8000
FRONTEND_URL=http://localhost:3000
SIGNIN_PATH=/signin
PORTAL_PATH=/portal
```

A template is also provided at `.env.example`.

The browser-only environment file is `frontend\.env`. It contains only browser-safe values such as `REACT_APP_API_BASE_URL` and portal paths. **Do not put account passwords in `frontend\.env`; anything in that file is visible to the browser.**

---

## 2. Local sign-in accounts and portal paths

These accounts are created by the seed command in section 4. Sign in at `http://localhost:3000/signin` using the username and password below. The app then opens the correct portal automatically; the explicit path is included for direct navigation.

| Category | Username (sign-in value) | Password | Portal path |
| --- | --- | --- | --- |
| KLB administrator | `klbadmin@klb.local` | `klb@2026` | `/portal/admin` |
| School administrator | `schooladmin@klb.local` | `schooladmin@2026` | `/portal/school` |
| Teacher | `teacher@klb.local` | `teacher@2026` | `/portal/teacher` |
| Student / learner | `student@klb.local` | `student@2026` | `/portal/learner` |
| Parent / guardian | `parent@klb.local` | `parent@2026` | `/portal/parent` |

Example: open `http://localhost:3000/signin`, enter `klbadmin@klb.local` and `klb@2026`; the app opens `/portal/admin`.

The same values are stored in `.env` as:

```env
KLB_ADMIN_USERNAME=klbadmin@klb.local
KLB_ADMIN_PASSWORD=klb@2026
KLB_ADMIN_PATH=/portal/admin

SCHOOL_ADMIN_USERNAME=schooladmin@klb.local
SCHOOL_ADMIN_PASSWORD=schooladmin@2026
SCHOOL_ADMIN_PATH=/portal/school

TEACHER_USERNAME=teacher@klb.local
TEACHER_PASSWORD=teacher@2026
TEACHER_PATH=/portal/teacher

STUDENT_USERNAME=student@klb.local
STUDENT_PASSWORD=student@2026
STUDENT_PATH=/portal/learner

PARENT_USERNAME=parent@klb.local
PARENT_PASSWORD=parent@2026
PARENT_PATH=/portal/parent
```

These are local development accounts. Change them before any deployment beyond this machine.

---

## 3. Project structure

```text
KLB_LMS_2027/
├── .env
├── .env.example
├── README.md
├── IMPLEMENTATION_REPORT.md
├── STACK_COMPLIANCE.md
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── klb_config/          # settings, URLs, WSGI/ASGI
│   ├── users/               # custom user, roles, institution, seed command
│   ├── learning/            # subjects, courses, resources, assignments, results, parent links
│   └── api/                 # serializers, views, URLs, CORS middleware, tests
└── frontend/
    ├── .env
    ├── package.json
    ├── public/
    │   ├── index.html
    │   └── assets/
    │       ├── brand/       # official KLB brand images
    │       └── images/      # official KLB site photographs (pending approval)
    └── src/
        ├── App.js
        ├── index.js
        ├── styles.css
        ├── api/client.js
        ├── context/AuthContext.js
        ├── data/copy.js
        ├── components/
        ├── pages/
        └── portals/Portal.js
```

---

## 4. Exact run commands

### 4.1 Backend

Open PowerShell and run:

```powershell
cd "D:\Bencode Technologies Ltd\LMS\KLB_LMS_2027\backend"
python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py seed_accounts --sample-data
python manage.py runserver
```

If `python` is not recognised on Windows, use `py -3` in place of `python`.

The API is then available at `http://127.0.0.1:8000/api/`, health check at `http://127.0.0.1:8000/health/`, and Django admin at `http://127.0.0.1:8000/admin/`.

`--sample-data` creates clearly labelled local demo records so the learner, teacher and parent journeys have something to display. These records are not KLB publications and are not approval information. To create only the accounts, omit `--sample-data`.

To create a separate superuser instead of using the seeded KLB administrator:

```powershell
python manage.py createsuperuser
```

### 4.2 Frontend

In a second PowerShell window run:

```powershell
cd "D:\Bencode Technologies Ltd\LMS\KLB_LMS_2027\frontend"
npm install
npm run build
npm start
```

Open `http://localhost:3000`. Keep the backend server running in the other window.

---

## 5. Main routes

### Public

- `/` — Home
- `/about` — About KLB Learn
- `/learning-resources` — Learning Resources
- `/for-schools`, `/for-teachers`, `/for-learners`, `/for-parents`, `/for-tvet`
- `/help-support` — Help & Support
- `/contact` — Contact Kenya Literature Bureau
- `/signin`, `/password-recovery`

### Role portals

- `/portal/admin` — KLB administration
- `/portal/school` — school administration
- `/portal/teacher` — teacher
- `/portal/learner` — student / learner
- `/portal/parent` — parent / guardian

---

## 6. API summary

| Area | Endpoints |
| --- | --- |
| Account | `/api/`, `/api/auth/signin/`, `/api/auth/signout/`, `/api/auth/session/`, `/api/auth/password-recovery/`, `/api/profile/` |
| Learner | `/api/learner/dashboard/`, `/api/learner/subjects/`, `/api/learner/courses/`, `/api/learner/courses/<id>/`, `/api/learner/resources/`, `/api/learner/assignments/`, `/api/learner/assessments/`, `/api/learner/results/`, `/api/learner/progress/`, `/api/learner/activities/<id>/complete/` |
| Public catalogue | `/api/public/resources/` |
| Teacher | `/api/teacher/dashboard/`, `/api/teacher/classes/`, `/api/teacher/subjects/`, `/api/teacher/lessons/`, `/api/teacher/resources/`, `/api/teacher/assignments/`, `/api/teacher/assessments/`, `/api/teacher/marking/`, `/api/teacher/progress/`, `/api/teacher/reports/` |
| Parent | `/api/parent/dashboard/`, `/api/parent/learners/<id>/<section>/` |
| School admin | `/api/school/dashboard/`, `/api/school/learners/`, `/api/school/teachers/`, `/api/school/classes/`, `/api/school/subjects/`, `/api/school/enrolments/` |
| KLB admin | `/api/admin/dashboard/`, `/api/admin/institutions/`, `/api/admin/users/`, `/api/admin/curriculum/`, `/api/admin/digital-library/`, `/api/admin/learning-content/`, `/api/admin/assessments/`, `/api/admin/parent-links/`, `/api/admin/activity-logs/` |

Authentication uses DRF tokens. Send `Authorization: Token <token>` after sign-in.

---

## 7. Verification performed

- `python manage.py check` — passed with no issues.
- `python manage.py migrate` — applied all migrations to `LMS_2027`.
- `python manage.py test` — 10 API journey tests passed.
- `python manage.py seed_accounts --sample-data` — created/updated the five role accounts and demo records.
- Seeded-account smoke check — all five roles signed in and reached their role dashboard.
- `npm install` — completed with `react-scripts@5.0.1` and `react-router-dom@7.18.8` pinned.
- `npm run build` — compiled successfully.
- `npm start` — dev server compiled and served the app.
- Browser smoke check — public home page and all five role dashboards rendered with no console errors. Portal sidebars show collapsible grouped navigation with a live section search above Dashboard; group toggles, expanded-by-default active group, search auto-expand and Enter navigation verified. Role dashboards show overview charts; the KLB admin dashboard shows activity, users-by-role and content-status charts. Public site header and footer are hidden inside `/portal/*`.
- `npm audit --omit=dev --audit-level=high` — `found 0 vulnerabilities`.
- Official KLB brand PNG and site photograph assets verified as real PNG/JPEG files.
- Production build repeated after adding official KLB photographs.

Do not run `npm audit fix --force`; it previously replaced `react-scripts` with the placeholder `0.0.0` and broke `npm run build`/`npm start`. Versions are pinned in `frontend\package.json`.

See `IMPLEMENTATION_REPORT.md` for the detailed change log and `STACK_COMPLIANCE.md` for stack verification.

---

## 8. Content and approval notes

Public wording is taken from the supplied verified KLB copy. Feature-dependent wording is gated with “where enabled” or equivalent language. No unsupported claims about KICD approval, accreditation, free access, offline access, school-wide rollout, pricing, qualifications, or dedicated KLB Learn support channels are published.

Parent links are explicit, administrator-created records. Parent visibility is never enabled automatically for an adult learner.

Before any production launch, KLB must confirm contact details, institutional statements, legal pages, account/commercial model, and which product-dependent features are live.

The site now uses images copied from KLB's official website: a school photograph on the home hero and For Schools, the KLB printing press on the home page, and KLB printing equipment on About KLB Learn. They are recorded in `IMAGE_ASSET_REGISTER.md`. KLB Communications/Legal approval and learner image permissions are still required before production. The verified copy's specified tablet hero photograph has not been supplied, so the interim hero uses accurate school-photo alt text rather than claiming an image it does not show.
