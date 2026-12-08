# NightChat DevOps & Cloud Engineering Log

**Course:** DevOps and Cloud Computing (BCDS0501) — Unit 4 Assignment 3  
**Project:** NightChat (`https://github.com/J0KEEER/Django-Project-NightChat`)  
**Log Date:** 2026-12-08  

---

## STEP 0: Project Discovery & Toolchain Verification

### Commands Run
```bash
git remote -v && git status && git ls-files
python --version
docker --version
docker compose version
git --version
node --version && npm --version
```

### Initial Blocker & Resolution
- Initial check failed on `docker compose version` (`docker: unknown command: docker compose`) and `docker info` (`Docker daemon NOT running`) because only the Homebrew `docker` CLI was installed.
- **Resolution:** User installed and started Docker Desktop.
- **Re-check Results:**
  - `python --version` -> `Python 3.14.10`
  - `docker --version` -> `Docker version 29.10.1, build c48360f51c`
  - `docker compose version` -> `Docker Compose version v5.8.1`
  - `git --version` -> `git version 2.56.1`
  - `docker info` -> Docker daemon RUNNING
  - `node --version` / `npm --version` -> `v24.22.2` / `11.19.1`

### Project Architecture Summary
- **Backend (`server/`):** Django 4.2 + Django REST Framework + SimpleJWT + Django Channels 4 + Daphne (ASGI) + `channels-redis` + `django-redis` + `django-allauth` (Google OAuth2) + `dj-rest-auth` + PyNaCl (`libsodium`).
- **Django Settings Module:** `settings.dev` (default in `server/manage.py` & `server/config/asgi.py`); split into `server/settings/{base,dev,prod}.py`.
- **ASGI Module Path:** `config.asgi:application` (`server/config/asgi.py`), routing `ws/chat/` to `apps.chat.consumers.ChatConsumer` via `JWTAuthMiddleware`.
- **Frontend (`client/`):** React 19 + Vite 8 + Tailwind CSS v4 + Zustand + Axios + `tweetnacl` + `@react-oauth/google`.
- **Database / Broker:** PostgreSQL (`DATABASE_URL`) and Redis (`REDIS_URL` for Channels layer and presence cache).
- **Repo Anomalies Found:**
  1. Commit `590c5b89` added mismatched placeholder files (`backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `k8s/nightchat.yaml`, `.github/workflows/ci-cd.yml`) pointing to `backend/` / `frontend/` / `nightchat.asgi:application` instead of the real `server/` and `client/` directories and `config.asgi:application`.
  2. `server/requirements.txt` only listed `pytest-asyncio==0.23.5`, while root `requirements.txt` omitted `dj-rest-auth`, `django-allauth`, `google-auth`, `google-api-python-client`, `PyJWT`, `requests`.
  3. Empty boilerplate `server/apps/chat/tests.py` collided with the `server/apps/chat/tests/` package, causing `ImportError` during test discovery.
  4. `.venv/` (10,986 files), `client/node_modules/` (6,109 files), and `client/dist/` (3 files) were tracked in Git despite being listed in `.gitignore`.

**Status:** PASS

---

## STEP 1: Local Baseline Run (Without Docker)

### Changes Made (Explained)
- Removed empty placeholder `server/apps/chat/tests.py` (3 lines of `startapp` boilerplate) so Python test discovery (`manage.py test` and `pytest`) resolves `server/apps/chat/tests/` cleanly.
- Added `health_check` view (`/` and `/health/`) in `server/config/urls.py` returning HTTP 200 JSON `{"status": "ok", "service": "nightchat-backend"}`.

### Commands Run & Results
- `cd server && DATABASE_URL=sqlite:///$(pwd)/db.sqlite3 ../.venv/bin/python manage.py check` -> **0 errors** (1 staticfiles dir warning before Step 2 fix).
- `cd server && DATABASE_URL=sqlite:///$(pwd)/db.sqlite3 ../.venv/bin/python manage.py migrate` -> All migrations applied cleanly on SQLite.
- `cd server && DATABASE_URL=sqlite:///$(pwd)/db.sqlite3 ../.venv/bin/python manage.py test --verbosity=2` -> **Ran 2 tests in 0.579s — OK** (`test_login_user`, `test_register_user`).
- `cd server && DATABASE_URL=sqlite:///$(pwd)/db.sqlite3 ../.venv/bin/pytest -v` -> **6 passed, 2 failed** (`test_ws_auth`, `test_ws_send_receive_message` failed with `redis.exceptions.ConnectionError` because bare-metal Redis is not running locally without Docker).
- `../.venv/bin/daphne -b 127.0.0.1 -p 8000 config.asgi:application` + `curl -I http://localhost:8000` -> **`HTTP/1.1 200 OK`**.

**Status:** PASS

---

## STEP 2: Settings via Environment Variables

### Changes Made
- Updated `server/settings/base.py`:
  - Read `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL` / `DB_HOST` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_PORT` (with SQLite fallback when neither `DATABASE_URL` nor `DB_HOST` is set), `REDIS_HOST`, `REDIS_PORT`, `REDIS_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `FRONTEND_URL`, `CSRF_TRUSTED_ORIGINS`, and email settings from environment variables.
  - Guarded `STATICFILES_DIRS` so missing `server/static/` no longer triggers `staticfiles.W004`.
- Updated `server/settings/dev.py` to read `DEBUG` and `ALLOWED_HOSTS` from env with safe dev defaults.
- Updated `.env.example` with complete dummy configuration variables; verified `.env` is ignored by `.gitignore` and not tracked in Git.

### Check Commands & Results
- `git ls-files .env` -> Empty (`.env` not tracked).
- `grep -rnE "SECRET_KEY *= *['\"]" server/` -> `NONE FOUND`.
- `python manage.py check` -> `System check identified no issues (0 silenced).`
- Daphne local startup + `curl -I http://localhost:8000` -> `HTTP/1.1 200 OK`.

**Status:** PASS

---

## STEP 3: Dockerfiles & Image Builds

### Changes Made
- Synced `server/requirements.txt` (complete backend + test + lint dependencies) and referenced it from root `requirements.txt`.
- Adjusted `server/settings/base.py` path resolution (`SERVER_DIR = Path(__file__).resolve().parent.parent`) so paths work identically locally (`server/`) and inside the container (`/app`).
- Created `server/Dockerfile` (`python:3.12-slim`, `CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]`) and `server/.dockerignore`.
- Created multi-stage `client/Dockerfile` (`node:22-alpine` Vite build -> `nginx:1.27-alpine` serving `/app/dist`), `client/nginx.conf` (proxying `/api/`, `/admin/`, `/accounts/`, `/health/`, and `/ws/` with `Upgrade` / `Connection "upgrade"` headers), and `client/.dockerignore`.
- Updated `client/src/api/client.js` and `client/src/hooks/useWebSocket.js` to default to same-origin (`/api/...` and `ws(s)://<host>/ws/chat/`) in production builds while preserving `http://localhost:8000` / `ws://localhost:8000` for Vite dev mode.
- Removed stale broken placeholders `backend/`, `frontend/`, and `Dockerfile.dev`.

### Check Commands & Results
- `docker build -t nightchat-backend ./server` -> **PASS** (`nightchat-backend:latest`, 647MB)
- `docker build -t nightchat-frontend ./client` -> **PASS** (`nightchat-frontend:latest`, 76.5MB)
- `docker images | grep nightchat` -> Both images listed.

**Status:** PASS

---

## STEP 4: Docker Compose Orchestration & Live WebSocket Verification

### Changes Made
- Replaced `docker-compose.yml` with real 4-service stack: `db` (`postgres:16-alpine`), `redis` (`redis:7-alpine`), `backend` (`./server`), and `frontend` (`./client`), using `env_file` (`required: false`), `healthcheck`s on all 4 services, `depends_on` with `condition: service_healthy`, and named volumes (`pgdata`, `redisdata`, `media_data`, `static_data`).
- **Bug Fixed During Live WebSocket Test:**
  - Initial `scripts/ws_smoke_test.py` run failed with WebSocket `1011 (internal error)`. Backend logs showed `SynchronousOnlyOperation` in `server/apps/chat/consumers.py` (`handle_message_send` called `MessageSerializer(message).data` in an async context, triggering `UserSerializer.get_google_connected` ORM query).
  - Wrapped DB save + serialization inside `@database_sync_to_async def save_and_serialize_message(...)` in `server/apps/chat/consumers.py` and rebuilt `backend`.

### Check Commands & Results
- `docker compose config -q` -> VALID
- `docker compose up --build -d --wait && docker compose ps` -> All 4 services (`db`, `redis`, `backend`, `frontend`) `Up (healthy)`
- `docker compose exec -T backend python manage.py migrate` -> All migrations applied cleanly to PostgreSQL 16
- `curl -I http://localhost:80` -> `HTTP/1.1 200 OK` (`nginx/1.27.5`)
- `curl -I http://localhost:8000` -> `HTTP/1.1 200 OK` (`daphne`)
- `docker compose logs backend | tail -n 30` -> Clean logs, no tracebacks
- `.venv/bin/python scripts/ws_smoke_test.py` -> `SUCCESS: WebSocket round-trip verified for conversation 59006ec6-5336-4318-bb4c-45c30169b12c (message id=afc5929b-8574-4caf-96ac-e91323ec014b)` (end-to-end via Nginx `:80` `/ws/` -> Daphne -> Redis -> PostgreSQL)
- `docker compose down` -> Clean teardown

**Status:** PASS

---

## STEP 5: Tests & Linting in a Clean Container

### Changes Made
- Added `server/.flake8` (`max-line-length = 120`, excluding migrations/cache, `per-file-ignores` for Django split settings `F403/F405` and ASGI `E402`).
- Fixed style/PEP8 issues (unused imports, blank lines, trailing whitespace, line lengths) across `server/` without changing application logic.
- Fixed pre-existing assertion mismatch in `server/apps/chat/tests/test_websocket.py` (`test_ws_send_receive_message`: used valid base64 payload, consumed initial `presence.update` frame, and compared `response["sender"] == user.id`).

### Check Commands & Results
- `docker compose run --rm --no-deps backend flake8 .` -> **PASS** (`FLAKE8 PASS`, 0 errors)
- `docker compose run --rm backend python manage.py test --noinput` -> **PASS** (`Ran 2 tests in 0.250s OK`, matches Step 1)
- `docker compose run --rm backend pytest --create-db -v` -> **PASS** (`8 passed` — REST API, models, and WebSocket tests against PostgreSQL + Redis)
- `docker compose down --remove-orphans` -> Clean teardown

**Status:** PASS

---

## STEP 6 & STEP 7: GitHub Actions CI/CD Workflow (Local Validation Complete, Push Pending User Action)

### Changes Made
- Rewrote `.github/workflows/ci-cd.yml` for `push` and `pull_request` to `main`:
  - `backend-lint-test`: `postgres:16-alpine` + `redis:7-alpine` services, Python 3.12 with pip cache, `flake8 .`, `manage.py check`, `manage.py test --noinput`, `pytest -v`.
  - `frontend-build`: Node 22 with npm cache, `npm ci`, `npm run build`, verifies `dist/index.html`.
  - `docker-build`: builds `./server` and `./client` Docker images via Buildx (`push: false`).
  - `build-and-push` (Step 7): runs on `push` to `main`, logs into Docker Hub (`DOCKERHUB_USER` / `DOCKERHUB_TOKEN`), builds & pushes `:latest` and `:<sha>` tags.
  - `deploy`: commented out with instructions until a target EC2/VPS host is confirmed.

### Check Commands & Results
- `.venv/bin/python -c "import yaml; data=yaml.safe_load(open('.github/workflows/ci-cd.yml')); print('YAML VALID, jobs:', list(data['jobs'].keys()))"` -> `YAML VALID, jobs: ['backend-lint-test', 'frontend-build', 'docker-build', 'build-and-push']`
- GitHub Actions Run `48085358183` (`https://github.com/J0KEEER/Django-Project-NightChat/actions/runs/48085358183`) -> **ALL 4 JOBS GREEN (`success`)**:
  - `Backend Lint & Test (Django + Channels)` — `49s` (PASS)
  - `Frontend Build (React + Vite)` — `13s` (PASS)
  - `Docker Image Build Verification` — `55s` (PASS)
  - `Push Images to Docker Hub` — `1m17s` (PASS; pushed `mridulgupta2911/nightchat-backend:latest` & `mridulgupta2911/nightchat-frontend:latest`)
- `deploy` job remains intentionally commented out (pending an EC2/VPS server).

**Status:** PASS (CI/CD + Docker Hub Push verified green; optional SSH deploy commented out)

---

## STEP 8: Kubernetes Manifests (Authored & YAML-Parsed; Cluster Dry-Run Pending)

### Changes Made
- Replaced `k8s/nightchat.yaml` with modular manifests under `k8s/`:
  - `k8s/configmap.yaml` (`ConfigMap` `nightchat-config`)
  - `k8s/secret.example.yaml` (`Secret` `nightchat-secrets` placeholder template)
  - `k8s/redis.yaml` (`Deployment` + `Service` `redis`)
  - `k8s/backend.yaml` (`Deployment` `nightchat-backend` with 2 replicas, `/health/` readiness & liveness probes, CPU/memory requests & limits, `Service` `backend`, and `HorizontalPodAutoscaler` `nightchat-backend-hpa` scaling 2–10 pods at 70% CPU)
  - `k8s/frontend.yaml` (`Deployment` + `Service` `frontend`)
  - `k8s/ingress.yaml` (NGINX `Ingress` with WebSocket timeouts & `websocket-services: "backend"`)

### Check Commands & Results
- Offline YAML validation (`yaml.safe_load_all` across all `k8s/*.yaml`): **PASS** (all 9 Kubernetes objects parsed cleanly).
- `kubectl apply --dry-run=client -f k8s/` -> **FAILED** (`connection refused` on `localhost:8080`, `No ~/.kube directory` — Docker Desktop Kubernetes is currently disabled).
- **Pending User Action:** Enable Kubernetes in Docker Desktop Settings (or confirm skipping live cluster deployment if not available).

**Status:** IN PROGRESS (awaiting Kubernetes cluster activation for `kubectl apply --dry-run=client`)

---

## STEP 9: Assignment Evidence & PDF Report (`NightChat_DevOps_Assignment3.pdf`)

### Changes Made
- Generated [NightChat_DevOps_Assignment3.pdf](NightChat_DevOps_Assignment3.pdf) containing answers to Q1–Q5 (CO4 K2–K6) with inline SVG diagrams for:
  1. NightChat Implemented Runtime Architecture (React + `tweetnacl` -> Nginx -> Daphne ASGI -> PostgreSQL 16 + Redis 7)
  2. GitHub Actions CI/CD Workflow (`.github/workflows/ci-cd.yml`)
  3. Proposed AWS Cloud & DevSecOps Target Architecture (Terraform/Ansible, Amazon EKS, Multi-AZ RDS, ElastiCache Redis, S3 + KMS, Secrets Manager, Prometheus + Grafana, Bandit + Trivy)
- Verified every claim against actual repository files (`server/`, `client/`, `docker-compose.yml`, `.github/workflows/ci-cd.yml`, `k8s/`, `scripts/ws_smoke_test.py`) and labeled unimplemented components (`deploy` SSH template, EKS, Terraform/Ansible, Prometheus/Grafana, Trivy/Bandit, live Actions push, live K8s cluster) explicitly as proposed or pending.

### Check Commands & Results
- Headless Chrome PDF export (`--print-to-pdf=NightChat_DevOps_Assignment3.pdf`) -> 5 pages, `1.0M`
- Visual inspection of all 5 pages confirmed Q1–Q5, tables, evidence blocks, and all 3 SVG diagrams render cleanly.

**Status:** PASS (green GitHub Actions screenshot & live `kubectl get pods` output remain pending user push/cluster activation)

---

## STEP 10: Final Repository Package (`NightChat_repo.zip`)

### Changes Made
- Updated `.gitignore` to ensure `server/db.sqlite3` and `*.zip` are ignored alongside `.env`, `.venv`, `client/node_modules/`, `client/dist/`, `__pycache__/`.
- Untracked previously committed `.venv/`, `client/node_modules/`, `client/dist/`, and `.DS_Store` from the Git index (`git rm -r --cached`) while keeping local working files intact.
- Updated `README.md` with a verified **How to Run** section (prerequisites, `cp .env.example .env`, `docker compose up --build -d`, `migrate`, URLs, and test/lint commands) and accurate project structure tree.
- Committed clean DevOps setup locally and generated `NightChat_repo.zip` via `git archive --format=zip -o NightChat_repo.zip HEAD`.

### Check Commands & Results
- `unzip -l NightChat_repo.zip` -> Verified presence of `server/Dockerfile`, `client/Dockerfile`, `docker-compose.yml`, `.github/workflows/ci-cd.yml`, `k8s/*.yaml`, `scripts/ws_smoke_test.py`, `README.md`, `DEVOPS_LOG.md`, `NightChat_DevOps_Assignment3.pdf`, and source code; confirmed NO `.env`, `.venv/`, or `node_modules/`.


