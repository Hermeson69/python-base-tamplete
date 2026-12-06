### Black Amber Python version

#### Base infra fro this project

![Arquitetura da aplicação](doc/image%20copy.png)

##### It is a basic back-end architecture capable of supporting dozens of users simultaneously.

#### Client - base web or mobile application
#### S3/S2 - Storage of images and videos
#### CDN/Middleware - Content delivery network and middleware for caching and load balancing
#### Nginx - Web server and reverse proxy for handling requests
#### API - Application programming interface for communication between the client and server
#### REDIS - In-memory data structure store for caching and session management
#### PostgreSQL - Relational database management system for storing structured data
#### POSTGRESQL - Relational database management system for storing structured data only from read
#### RabbitMQ - Message broker for asynchronous communication between services
#### Worker - Background worker for processing tasks asynchronously
#### Mail service - Service for sending emails and notifications

---

### Tests

Tests are organized per module inside a `__test__/` folder (`pytest` automatically discovers any `test_*.py` under `src/` with `asyncio_mode = "auto"` configured in `pyproject.toml`).

```text
src/modules/<module>/
└── __test__/
    ├── test_<module>_service.py   # Unit tests (service logic with mocks)
    └── test_<module>_routes.py    # HTTP / route tests (FastAPI TestClient)
```

Reference implementation: `src/modules/health/__test__/`.

Run the test suite:

```bash
make test
# or
uv run pytest -v
```
