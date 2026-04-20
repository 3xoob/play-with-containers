# Play With Containers

Docker-based microservices architecture for the `play-with-containers` project, built from the `crud-master` services.

## Architecture

The stack includes six containers managed only by Docker Compose:

- `inventory-db`: PostgreSQL database for inventory data (`5432`, internal)
- `billing-db`: PostgreSQL database for billing data (`5432`, internal)
- `inventory-app`: Flask API for movie CRUD (`8080`, internal)
- `billing-app`: RabbitMQ consumer that stores billing orders
- `rabbit-queue`: RabbitMQ broker (`5672`, internal)
- `api-gateway-app`: Flask gateway exposed to the host on `3000`

Only `api-gateway-app` is reachable from outside the Docker network.

## Requirements

- Linux VM
- Docker Engine
- Docker Compose plugin (`docker compose`)

## Project Structure

```text
.
├── api-gateway-app/
├── billing-app/
├── billing-db/
├── inventory-app/
├── inventory-db/
├── rabbit-queue/
├── docker-compose.yml
├── .env.example
└── README.md
```

## Configuration

Create your local environment file:

```bash
cp .env.example .env
```

Update credentials in `.env` before launching.

Sensitive values are not committed. `.env` is ignored in `.gitignore`.

## Build and Run

From repository root:

```bash
docker compose up --build -d
```

Check running services:

```bash
docker compose ps
```

Follow logs:

```bash
docker compose logs -f
```

Stop without deleting volumes:

```bash
docker compose stop
```

Stop and remove containers/network:

```bash
docker compose down
```

Stop and remove everything including named volumes:

```bash
docker compose down -v
```

## One-Command Audit

Run the audit helper script from repository root:

```bash
bash scripts/audit-check.sh
```

The script checks:

- all required services are running
- only `api-gateway-app` is exposed to host port `3000`
- movie endpoints through gateway
- billing publish/consume persistence to `billing-db.orders`
- gateway log file existence in mounted volume

## Volumes

Named volumes defined in Compose:

- `inventory-db`: persists inventory PostgreSQL data
- `billing-db`: persists billing PostgreSQL data
- `api-gateway-app`: persists gateway logs (`/var/log/api-gateway/gateway.log`)

## Network

- Single bridge network: `microservices-net`
- All services communicate internally on this network
- Only host port mapping: `3000:3000` on `api-gateway-app`

## Restart Policy

All services use:

- `restart: on-failure`

Containers restart automatically when they fail.

## API Usage

Gateway base URL:

```text
http://localhost:3000
```

### Inventory via Gateway

- `GET /api/movies`
- `GET /api/movies?title=<name>`
- `POST /api/movies`
- `DELETE /api/movies`
- `GET /api/movies/<id>`
- `PUT /api/movies/<id>`
- `DELETE /api/movies/<id>`

Create a movie:

```bash
curl -X POST http://localhost:3000/api/movies \
  -H "Content-Type: application/json" \
  -d '{"title":"Inception","description":"Sci-fi thriller"}'
```

### Billing via Gateway

- `POST /api/billing`

Post billing payload:

```bash
curl -X POST http://localhost:3000/api/billing \
  -H "Content-Type: application/json" \
  -d '{"user_id":"3","number_of_items":"5","total_amount":"180"}'
```

Expected response:

```json
{"message":"Message posted"}
```

## Validation Checklist

- Verify only gateway is reachable from host: `http://localhost:3000`
- Verify movie endpoints work through gateway
- Verify billing messages are consumed and inserted into `billing-db.orders`
- Verify data persistence after restart using named volumes

## Notes

- All service images are built locally from custom Dockerfiles.
- No pre-built app/DB/RabbitMQ images are used.
- Base image for containers: `debian:12-slim`.
