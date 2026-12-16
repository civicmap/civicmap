# Backend Flask (T06)

API-ul CivicMAP: Flask, PostgreSQL (Flask-SQLAlchemy) și autentificare JWT (Flask-JWT-Extended).
Scriptul pentru stratul ArcGIS este separat, în `feature_layer/`.

## Pornire cu Docker (recomandat)

Din rădăcina repo-ului:

```bash
cp backend/.env.example backend/.env   # o singură dată
docker compose up --build              # db :5432, backend :5000, frontend :4200
```

Deschideți http://localhost:4200. Cererile spre `/api` trec prin proxy-ul Angular la backend.
Codul backend-ului și al frontend-ului se reîncarcă singur la salvare.

```bash
docker compose down        # oprește containerele, păstrează datele
docker compose down -v     # oprește containerele și ȘTERGE baza de date
docker compose exec backend flask --app app create-admin admin@exemplu.ro   # cere numele și parola
docker compose exec backend pytest
```

### Schema bazei de date

Nu folosim migrări. Schema este în `init.sql`, iar Postgres o rulează **doar la primul start**,
când volumul `pgdata` e gol. După o schimbare în `init.sql`, rulați `docker compose down -v`
(datele se pierd) și porniți din nou. Țineți `init.sql` sincronizat de mână cu `app/models.py`:
testele folosesc modelele, nu `init.sql`.

Tabele: `users` și `status_history` (istoricul statusurilor raportărilor din ArcGIS, legat
prin `report_global_id` = GlobalID-ul raportării, fără acolade și cu litere mici).

## Pornire fără Docker

Aveți nevoie de un Postgres local cu baza și userul din `.env`.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
psql -U civicmap -d civicmap -f init.sql
flask --app app run --debug
pytest
```

Pe Linux, după ce ați folosit `docker compose`, rămân în `frontend/` folderele goale
`node_modules` și `.angular`, create de Docker ca root. Înainte de un `npm install` local, opriți
containerele și ștergeți-le cu `rm -r frontend/node_modules frontend/.angular` (nu e nevoie de sudo).

## API

Toate erorile au forma `{"error": "mesaj"}`.

| Metodă | Cale | Corp | Răspuns |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | `{name, email, password}` | 201 `{user}`; 400 date invalide; 409 email existent |
| POST | `/api/auth/login` | `{email, password}` | 200 `{access_token, user}`; 401 |
| GET | `/api/auth/me` | — | 200 `{user}`; 401 |
| GET | `/api/reports` | — | 200 `{reports}`; 502 ArcGIS nu răspunde; 503 lipsește configurarea |

- `/api/reports` este public și dă raportările pentru hartă, citite din view-ul ArcGIS (T28):
  `{id, category, status, description, created_at, longitude, latitude}`. `id` este GlobalID-ul, iar
  `created_at` este în milisecunde. Are nevoie de `ARCGIS_VIEW_URL` și `ARCGIS_API_KEY` în `.env`.
- Email-ul se salvează cu litere mici. Parola are între 8 și 128 de caractere.
- Token-ul se trimite ca `Authorization: Bearer <token>` și este valabil 8 ore. Nu există refresh
  token: la expirare, utilizatorul se autentifică din nou. Logout-ul înseamnă că frontend-ul șterge token-ul.
- Token-ul conține rolul (`CETATEAN` sau `ADMIN`). Dacă rolul unui utilizator se schimbă,
  token-urile deja emise păstrează rolul vechi până expiră.
- Rutele de administrare folosesc decoratorul `admin_required` din `app/auth.py`.
- Administratorii nu se pot înregistra prin API: se creează cu `flask create-admin`.
