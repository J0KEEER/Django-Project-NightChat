<div align="center">
  <img src="https://img.icons8.com/color/96/000000/night.png" alt="NightChat Logo" width="120" />
  <h1>🌙 NightChat</h1>
  <p><strong>Production-Grade Real-Time E2E Encrypted Chat Application</strong></p>

  [![Django](https://img.shields.io/badge/Django-4.2-092E20?style=for-the-badge&logo=django)](https://www.djangoproject.com/)
  [![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://reactjs.org/)
  [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql)](https://www.postgresql.org/)
  [![Redis](https://img.shields.io/badge/Redis-7.2-DC382D?style=for-the-badge&logo=redis)](https://redis.io/)
  [![libsodium](https://img.shields.io/badge/Security-libsodium-blueviolet?style=for-the-badge)](https://libsodium.gitbook.io/doc/)
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

  <p align="center">
    <a href="#-key-features">Features</a> •
    <a href="#-architecture">Architecture</a> •
    <a href="#-tech-stack">Tech Stack</a> •
    <a href="#-security-zero-trust-model">Security</a> •
    <a href="#-how-to-run">How to Run</a> •
    <a href="#-contributing">Contributing</a>
  </p>
</div>

---

**NightChat** is a highly scalable, real-time chat application built with **Django Channels** and **React**. Designed from the ground up with a **Zero-Knowledge Architecture**, it delivers instantaneous messaging capabilities (under 100ms latency) while guaranteeing absolute privacy through strict End-to-End (E2E) encryption. The server acts purely as a relayer and ciphertext store — it never sees your plaintext.

---

## ✨ Key Features

*   **⚡ Sub-100ms Real-Time Delivery**: Blazing fast bi-directional communication powered by Django Channels, Daphne, and Redis.
*   **🔒 Absolute Privacy (E2E Encryption)**: Client-side encryption using `libsodium` (X25519 + XSalsa20-Poly1305). The server only stores `bytea` ciphertext.
*   **👥 Scalable Group Chats**: Seamlessly handles private 1-on-1 conversations and massive group chats with up to 1,000 members.
*   **📎 Secure Media Sharing**: Encrypted file attachments with support for payloads up to 100MB, stored securely.
*   **🌐 Seamless Integration**: Features Google OAuth2 integration for frictionless onboarding and contact synchronization.
*   **📈 Built for Scale**: Architected to comfortably support ~10,000 concurrent WebSocket connections with horizontal scalability.
*   **🎨 Premium UI/UX**: A highly responsive, modern glassmorphic interface built with React, Vite, and Tailwind CSS.

---

## 🏗️ Architecture

NightChat employs a decoupled, service-oriented architecture optimized for real-time WebSocket traffic and heavy cryptographic workloads.

```mermaid
graph TD
    Client[React Client + libsodium.js] <-->|WebSockets / HTTP| Daphne[Daphne ASGI Server]
    Daphne <-->|Auth & REST APIs| Django[Django ORM / DRF]
    Daphne <-->|Real-time Routing| Channels[Django Channels]
    Channels <-->|Pub/Sub| Redis[(Redis 7.2)]
    Django <-->|Ciphertext Storage| Postgres[(PostgreSQL 16)]
    Django -.->|Async Tasks| Celery[Celery Workers]
    Celery <--> Redis
```

1.  **Client-Side**: Generates ephemeral and persistent encryption keys. All cryptographic operations occur in the browser.
2.  **WebSocket Layer**: Daphne terminates the WebSocket connections and passes them to Django Channels.
3.  **Persistence Layer**: PostgreSQL 16 securely stores binary ciphertext using optimized `bytea` columns.
4.  **Asynchronous Layer**: Celery handles heavy lifting like background notifications, media processing, and transcriptions without blocking the main event loop.

---

## 🛠️ Tech Stack

### 🔙 Backend (Core)
| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Framework** | Django 4.2 LTS | Rock-solid foundation, robust ORM. |
| **Real-Time** | Django Channels 4.1+ | Native ASGI WebSocket handling. |
| **ASGI Server** | Daphne | High-concurrency protocol server. |
| **REST API** | DRF + SimpleJWT | Stateless token-based authentication. |
| **Task Queue** | Celery + Redis | Asynchronous job execution. |

### 🎨 Frontend
| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Framework** | React 18 (Vite) | Lightning-fast HMR and modern UI rendering. |
| **State** | Zustand | Zero-boilerplate, high-performance state management. |
| **Styling** | Tailwind CSS | Utility-first styling for rapid UI development. |
| **Crypto** | `libsodium.js` | WebAssembly-backed client-side cryptography. |

### 🗄️ Infrastructure & Data
| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Primary DB** | PostgreSQL 16 | ACID compliance, `bytea`, and `tsvector`. |
| **In-Memory** | Redis 7.2 | Channel layer backplane and rapid caching. |
| **Deployment** | Docker & Compose | Deterministic, containerized environments. |

---

## 🛡️ Security: Zero Trust Model

NightChat operates on a strict **Zero Trust** principle. The server is considered an untrusted environment.

*   **Key Exchange**: Perfect Forward Secrecy (PFS) powered by **X25519 Diffie-Hellman** key agreement.
*   **Symmetric Encryption**: Message payloads are encrypted using the authenticated encryption cipher **XSalsa20-Poly1305**.
*   **Ciphertext Only**: The database schema enforces security by only accepting binary blobs (`bytea`). The backend logic is intentionally unaware of message contents.
*   **Authentication**: Passwords (where applicable) are hashed using **Argon2**, currently the strongest available key derivation function.

---

## 🚀 How to Run

### Prerequisites
*   [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/) (`docker compose version`)
*   *(Optional)* [Node.js](https://nodejs.org/) 20+ and [Python](https://www.python.org/) 3.10+ for bare-metal local development

### 🐳 Quick Start (Docker Compose — Recommended)

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/J0KEEER/Django-Project-NightChat.git
    cd Django-Project-NightChat
    ```

2.  **Create environment configuration:**
    ```bash
    cp .env.example .env
    # Edit .env if you want to add real Google OAuth2 credentials
    ```

3.  **Build and start all services (`db`, `redis`, `backend`, `frontend`):**
    ```bash
    docker compose up --build -d
    ```

4.  **Apply database migrations:**
    ```bash
    docker compose exec backend python manage.py migrate
    ```

5.  **Access the application:**
    *   **Frontend UI (Nginx + React SPA):** `http://localhost` (port `80`, proxies `/api/` and `/ws/` to backend)
    *   **Backend API & WebSockets (Daphne ASGI):** `http://localhost:8000` (health check at `http://localhost:8000/health/`)

6.  **Run tests and linting:**
    ```bash
    # Django unit tests (in clean container)
    docker compose run --rm backend python manage.py test --noinput

    # Full pytest suite (REST API, Models, and WebSockets via Redis)
    docker compose run --rm backend pytest -v

    # Code style check
    docker compose run --rm --no-deps backend flake8 .

    # Live end-to-end WebSocket smoke test (with stack running)
    python scripts/ws_smoke_test.py
    ```

### 💻 Manual Local Development (Without Docker)

**1. Backend Setup**
```bash
cd server
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt

# Uses SQLite fallback automatically if DATABASE_URL / DB_HOST are unset
python manage.py migrate
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

**2. Frontend Setup**
```bash
cd client
npm install
npm run dev
# Dev server runs on http://localhost:5173
```

---

## 📁 Project Structure

```text
NightChat/
├── .github/workflows/      # GitHub Actions CI/CD (ci-cd.yml)
├── client/                 # React SPA + multi-stage Dockerfile & nginx.conf
├── k8s/                    # Kubernetes manifests (Deployments, Services, HPA, Ingress)
├── scripts/                # Live WebSocket round-trip smoke test
├── server/                 # Django ASGI Application + Dockerfile & .flake8
│   ├── apps/               # Modular Django apps (accounts, chat, contacts)
│   ├── config/             # Root routing, ASGI/WSGI entrypoints
│   └── settings/           # Environment-driven settings (base, dev, prod)
├── docker-compose.yml      # Multi-container orchestration (db, redis, backend, frontend)
├── DEVOPS_LOG.md           # Step-by-step DevOps execution & verification log
└── README.md               # Project documentation & How to Run guide
```

---

## 🤝 Contributing

Contributions are what make the open-source community such an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.

---

<div align="center">
  <p>Built with ❤️ by <a href="https://github.com/J0KEEER">J0KEEER</a> & Contributors</p>
</div>
