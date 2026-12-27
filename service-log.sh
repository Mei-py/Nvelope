#!/usr/bin/env bash
# Run before the image command, including on Engine restarts without Compose.
set -eu
service=$1
shift
log=/var/log/nvelope/events.log

# Only fixed event names reach the volume. Never store raw SQL, URLs or tracebacks.
record() (
    umask 077
    if [[ -f $log ]] && (( $(stat -c %s "$log") >= 1048500 )); then
        for i in 2 1; do
            if [[ -f $log.$i ]]; then mv -f "$log.$i" "$log.$((i+1))"; fi
        done
        mv -f "$log" "$log.1"
    fi
    TZ=UTC printf '%(%FT%TZ)T %s %s\n' -1 "$service" "$1" >> "$log"
)

event() {
    printf '%s %s\n' "$service" "$1"
    record "$1" || echo "Cannot write diagnostic event" >&2
}

monitor() {
    local healthy=false
    while IFS= read -r line || [[ -n $line ]]; do
        case "$line" in
            *"database system was interrupted"*) event recovery ;;
            *"database system is ready to accept connections"*) event ready ;;
            *"database system is shut down"*) event shutdown ;;
            *"password authentication failed"*) event authentication_failed ;;
            *"PANIC:"*) event panic ;;
            *"FATAL:"*) event fatal ;;
            *"ERROR:"*) event database_error ;;
            *"Running migrations:"*) event migrations ;;
            *"Starting development server"*) event server_starting ;;
            *'GET /health/ HTTP/'*' 200 '*)
                if [[ $healthy == false ]]; then event ready; healthy=true; fi ;;
            *'GET /health/ HTTP/'*' 503 '*)
                if [[ $healthy == true ]]; then event unhealthy; healthy=false; fi ;;
            *"ModuleNotFoundError:"*) event missing_module ;;
            *"ImproperlyConfigured:"*) event configuration_error ;;
            *"SystemCheckError:"*) event system_check_error ;;
            *"Migration"*"Error:"*) event migration_error ;;
            *"Error: That port is already in use"*) event port_in_use ;;
            *"OperationalError:"*) event connection_error ;;
            *"Traceback (most recent call last)"*) event exception ;;
            *"Internal Server Error:"*) event server_error ;;
        esac
    done
}

event starting
if [[ $service == web ]]; then
    # Docker Engine can start both containers simultaneously after a reboot.
    if ! python - <<'PY'
import os
import time
import psycopg

for attempt in range(30):
    try:
        with psycopg.connect(
            host=os.environ["POSTGRES_HOST"], port=os.environ["POSTGRES_PORT"],
            dbname=os.environ["POSTGRES_DB"], user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"], connect_timeout=2,
        ):
            break
    except psycopg.OperationalError:
        time.sleep(2)
else:
    raise SystemExit("PostgreSQL unavailable after 30 attempts")
PY
    then
        event database_unavailable
        exit 1
    fi
    event database_connected
fi

# Keep the original application as PID 1. Only emit sanitized events to Docker.
exec "$@" > >(monitor) 2>&1
