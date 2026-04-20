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

### Environment Variables

| Variable | Description | Example |
|---|---|---|
| `GATEWAY_HOST` | API gateway bind host | `0.0.0.0` |
| `GATEWAY_PORT` | API gateway bind port | `3000` |
| `INVENTORY_HOST` | Inventory app bind host | `0.0.0.0` |
| `INVENTORY_PORT` | Inventory app bind port | `8080` |
| `INVENTORY_DB_HOST` | Inventory DB service hostname | `inventory-db` |
| `INVENTORY_DB_PORT` | Inventory DB port | `5432` |
| `INVENTORY_DB_NAME` | Inventory database name | `movies_db` |
| `INVENTORY_DB_USER` | Inventory DB user | `inventory_user` |
| `INVENTORY_DB_PASSWORD` | Inventory DB password | `change_me_inventory` |
| `INVENTORY_API_URL` | Gateway target for inventory app | `http://inventory-app:8080` |
| `BILLING_DB_HOST` | Billing DB service hostname | `billing-db` |
| `BILLING_DB_PORT` | Billing DB port | `5432` |
| `BILLING_DB_NAME` | Billing database name | `billing_db` |
| `BILLING_DB_USER` | Billing DB user | `billing_user` |
| `BILLING_DB_PASSWORD` | Billing DB password | `change_me_billing` |
| `RABBITMQ_HOST` | RabbitMQ service hostname | `rabbit-queue` |
| `RABBITMQ_PORT` | RabbitMQ service port | `5672` |
| `RABBITMQ_USER` | RabbitMQ username | `guest` |
| `RABBITMQ_PASSWORD` | RabbitMQ password | `guest` |
| `RABBITMQ_QUEUE` | Billing queue name | `billing_queue` |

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

## Manual Audit Verification

Use these commands during audit to quickly prove expected behavior:

```bash
# Start all services
docker compose up --build -d

# Check service state and published ports
docker compose ps

# Confirm restart policy for each container
docker ps --format "{{.Names}}" | while read -r c; do
  printf "%s -> " "$c"
  docker inspect -f "{{ .HostConfig.RestartPolicy.Name }} {{ .HostConfig.RestartPolicy.MaximumRetryCount }}" "$c"
done

# Check required volumes
docker volume ls | grep "play-with-containers_"

# Inventory API through gateway
curl -i http://localhost:3000/api/movies
curl -i -X POST http://localhost:3000/api/movies \
  -H "Content-Type: application/json" \
  -d '{"title":"A new movie","description":"Very short description"}'

# Billing API through gateway
curl -i -X POST http://localhost:3000/api/billing \
  -H "Content-Type: application/json" \
  -d '{"user_id":"20","number_of_items":"99","total_amount":"250"}'
```

Queue behavior validation when consumer is down:

```bash
# Stop consumer
docker compose stop billing-app

# Publish billing message (should still return 200)
curl -i -X POST http://localhost:3000/api/billing \
  -H "Content-Type: application/json" \
  -d '{"user_id":"22","number_of_items":"10","total_amount":"50"}'

# Start consumer again and let it process queued messages
docker compose start billing-app
```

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

## Compliance Checklist

- Infrastructure lifecycle is fully managed by `docker compose`.
- There is one Dockerfile per service/container.
- All images are custom-built with service-matching names.
- Only `api-gateway-app` is exposed to the host (`3000`).
- Required named volumes are configured for both databases and gateway logs.
- Secrets are externalized to `.env`, and `.env` is ignored by git.
