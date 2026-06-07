# Asynchronous Production-Grade Meal Planner API

A high-performance, containerized, event-driven backend microservice built with **FastAPI** and **Python** that handles multi-day personalized meal schedule generation.

## 🚀 Architectural Highlights
* **Asynchronous Execution:** Leverages Python's modern `async/await` paradigm across database handlers (`SQLModel` + `aiosqlite`) and outbound network requests (`HTTPX`) to achieve exceptional concurrency.
* **Distributed Background Task Queue:** Offloads heavy data computation and third-party API throttling risks to a distributed background worker network managed by **Celery** and brokered by an in-memory **Redis** cluster.
* **Production Containerization:** Fully containerized using a multi-service architecture orchestration managed via **Docker Compose** for instant, identical cross-environment deployments.
* **Relational Database Normalization:** Avoids arbitrary document structure dumping by utilizing a strict relational database schema layout with cascading cleanups.

## 🛠️ Tech Stack
* **Language/Framework:** Python 3.11, FastAPI
* **Data Layer:** SQLModel (SQLAlchemy ORM + Pydantic Validation), aiosqlite, Alembic
* **Task Management:** Celery, Redis
* **Infrastructure:** Docker, Docker Compose
* **Client Interface:** Self-Documenting Interactive Swagger UI

## ⚙️ Local Infrastructure Execution Setup
To spin up the multi-container cluster system (Web Engine, Task Queue Worker, Redis Instance) simultaneously, ensure Docker Desktop is operational on your machine and run:

```bash
docker compose up --build