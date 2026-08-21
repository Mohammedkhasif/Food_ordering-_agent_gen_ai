# Deployment & Containerization Guide

## 1. Production Topology

```
                  ┌──────────────────────────────┐
                  │          INTERNET            │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │    NGINX / Cloud Load Bal.   │
                  └──────────────┬───────────────┘
                                 │
           ┌─────────────────────┼─────────────────────┐
           ▼                     ▼                     ▼
    ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
    │  Web Pod 1   │      │  Web Pod 2   │      │  Web Pod 3   │
    │ (Gunicorn)   │      │ (Gunicorn)   │      │ (Gunicorn)   │
    └──────┬───────┘      └──────┬───────┘      └──────┬───────┘
           │                     │                     │
           └─────────────────────┼─────────────────────┘
                                 │
           ┌─────────────────────┴─────────────────────┐
           ▼                                           ▼
    ┌──────────────┐                            ┌──────────────┐
    │  PostgreSQL  │                            │ Redis Cache  │
    │   Database   │                            │  and Queue   │
    └──────────────┘                            └──────┬───────┘
                                                       │
                                                       ▼
                                                ┌──────────────┐
                                                │ Worker Pods  │
                                                │ (Jobs/Queue) │
                                                └──────────────┘
```

---

## 2. Running with Gunicorn WSGI

Production deployments should never run the raw Flask development server. Run with Gunicorn using gevent or sync workers:

```bash
gunicorn --workers=4 --bind=0.0.0.0:5000 --timeout=120 --access-logfile - app:app
```

**Worker Sizing Formula**:
`Workers = (2 × $NUM_CORES) + 1` (e.g., 4 CPU cores &rarr; 9 workers).

---

## 3. Docker & Docker Compose Deployment

### Start complete stack (App + PostgreSQL + Redis):
```bash
docker-compose up --build -d
```

### Environment Configuration Matrix

| Variable | Development Default | Staging / Production |
| :--- | :--- | :--- |
| `FLASK_ENV` | `development` | `production` |
| `DATABASE_TYPE` | `sqlite` | `postgres` |
| `DATABASE_URL` | `data/food_ordering.db` | `postgresql://user:pass@postgres:5432/food_db` |
| `REDIS_URL` | None (In-memory fallback) | `redis://redis:6379/0` |
| `LOG_LEVEL` | `DEBUG` | `INFO` |
