# Energy Intelligence MVP

Dashboard para automatizar la recoleccion de informacion publica estrategica de clima, seguridad, economia y regulacion, orientada a decisiones del sector electrico.

## Stack

- Backend: FastAPI, SQLAlchemy, BeautifulSoup, Requests.
- Frontend: React, Vite, Recharts, Lucide.
- Base de datos local: SQLite. Puede cambiarse con `DATABASE_URL`.
- Infraestructura: Docker Compose para backend, frontend y volumen persistente.

## Modelo relacional

```text
sources
  id PK
  name
  category: clima | seguridad | economia | regulacion
  url
  strategy: html | json
  selector: selector CSS o ruta JSON
  refresh_minutes
  active
  created_at

records
  id PK
  source_id FK -> sources.id
  title
  summary
  value
  risk_level: bajo | medio | alto | critico
  payload JSON serializado
  collected_at
```

## Ejecutar con Docker

```bash
docker compose up --build
```

- Dashboard: http://localhost:5173
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs

## Ejecutar en desarrollo

Prerequisitos en Ubuntu/Debian si no existen `venv` o `pip`:

```bash
sudo apt install python3.12-venv python3-pip
```

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Endpoints principales

- `GET /sources`: listar fuentes.
- `POST /sources`: crear fuente.
- `PATCH /sources/{id}`: actualizar fuente.
- `DELETE /sources/{id}`: eliminar fuente.
- `GET /records`: listar registros filtrables por `category` y `risk_level`.
- `POST /records`: crear registro manual.
- `PATCH /records/{id}`: actualizar registro.
- `DELETE /records/{id}`: eliminar registro.
- `POST /scrape/{source_id}`: ejecutar scraping para una fuente.
- `POST /scrape`: ejecutar scraping para todas las fuentes activas.
- `GET /dashboard/summary`: metricas para el dashboard.

## Scraping

Cada fuente define una estrategia:

- `html`: usa `selector` como selector CSS, por ejemplo `h1, h2, .title`.
- `json`: usa `selector` como ruta de propiedades, por ejemplo `current.temperature_2m`.

El sistema calcula un nivel de riesgo inicial con palabras clave y conserva metadatos tecnicos en `payload`.

## GitHub

Para entregar:

```bash
git init
git add .
git commit -m "Build energy intelligence MVP"
git branch -M main
git remote add origin https://github.com/<usuario>/<repositorio>.git
git push -u origin main
```

## Evidencia de iteracion

El historial del repositorio separa el avance en entregas pequeñas: base del MVP, mejoras del scraping, documentacion de versiones y ejemplos de verificacion manual de la API. Ver `CHANGELOG.md` y `docs/api-examples.http`.
