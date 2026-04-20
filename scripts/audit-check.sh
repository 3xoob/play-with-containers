#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

pass_count=0
fail_count=0

pass() {
  pass_count=$((pass_count + 1))
  printf '[PASS] %s\n' "$1"
}

fail() {
  fail_count=$((fail_count + 1))
  printf '[FAIL] %s\n' "$1"
}

check_compose_running() {
  local status_output
  if ! status_output="$(docker compose ps --format json 2>/dev/null)"; then
    fail "docker compose ps failed"
    return
  fi

  if [ -z "${status_output}" ]; then
    fail "no compose services found"
    return
  fi

  local services=(
    "inventory-db"
    "billing-db"
    "inventory-app"
    "billing-app"
    "rabbit-queue"
    "api-gateway-app"
  )

  local missing=0
  local svc
  for svc in "${services[@]}"; do
    if ! docker compose ps --services --status running | grep -q "^${svc}$"; then
      missing=1
      fail "service not running: ${svc}"
    fi
  done

  if [ "${missing}" -eq 0 ]; then
    pass "all required services are running"
  fi
}

check_gateway_only_exposed() {
  local ports_output
  ports_output="$(docker ps --format '{{.Names}} {{.Ports}}' | grep '^play-with-containers-')"

  if printf '%s\n' "${ports_output}" | grep -E 'play-with-containers-(inventory-db|billing-db|inventory-app|billing-app|rabbit-queue)-1 ' | grep -qE '0\.0\.0\.0|:::'; then
    fail "non-gateway service has host-published ports"
    return
  fi

  if printf '%s\n' "${ports_output}" | grep -qE '^play-with-containers-api-gateway-app-1 .*3000->3000'; then
    pass "only api-gateway-app is externally exposed on port 3000"
  else
    fail "api-gateway-app is not exposed on host port 3000"
  fi
}

check_movies_api() {
  local list_response
  if ! list_response="$(curl -fsS "http://localhost:3000/api/movies")"; then
    fail "GET /api/movies failed"
    return
  fi

  if [[ "${list_response}" == \[*\] ]]; then
    pass "GET /api/movies returns JSON array"
  else
    fail "GET /api/movies did not return JSON array"
    return
  fi

  local create_response
  if ! create_response="$(curl -fsS -X POST "http://localhost:3000/api/movies" -H "Content-Type: application/json" -d '{"title":"Audit Movie","description":"Audit check"}')"; then
    fail "POST /api/movies failed"
    return
  fi

  if printf '%s' "${create_response}" | grep -q '"title":"Audit Movie"'; then
    pass "POST /api/movies creates a movie"
  else
    fail "POST /api/movies response did not contain expected movie title"
  fi
}

check_billing_flow() {
  if ! curl -fsS -X POST "http://localhost:3000/api/billing" \
    -H "Content-Type: application/json" \
    -d '{"user_id":"99","number_of_items":"2","total_amount":"55"}' >/dev/null; then
    fail "POST /api/billing failed"
    return
  fi

  sleep 2

  local query_result
  if ! query_result="$(docker compose exec -T billing-db psql -U billing_user -d billing_db -t -A -c "SELECT COUNT(*) FROM orders WHERE user_id='99' AND number_of_items=2 AND total_amount=55.00;")"; then
    fail "billing database query failed"
    return
  fi

  if [ "${query_result}" -ge 1 ]; then
    pass "billing message consumed and persisted"
  else
    fail "billing message was not persisted in billing-db"
  fi
}

check_gateway_logs_volume() {
  if docker compose exec -T api-gateway-app sh -c "test -f /var/log/api-gateway/gateway.log"; then
    pass "gateway log file exists on mounted volume"
  else
    fail "gateway log file missing"
  fi
}

printf 'Running play-with-containers audit checks...\n\n'

check_compose_running
check_gateway_only_exposed
check_movies_api
check_billing_flow
check_gateway_logs_volume

printf '\nTotal: %d passed, %d failed\n' "${pass_count}" "${fail_count}"

if [ "${fail_count}" -gt 0 ]; then
  exit 1
fi
