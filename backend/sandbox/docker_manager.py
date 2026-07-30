"""Disposable DB sandbox via local Docker (Phase 9, PROJECT.md Section 10).

Full cycle per session: spin up a container -> wait ready -> seed minimal
sample data -> execute one query -> tear down. Isolation per NFR4:
- every session gets a fresh, uniquely-named container; nothing is reused;
- no host ports are published — all interaction happens via `docker exec`;
- teardown runs in a `finally` block (covers errors mid-session), and every
  session starts by sweeping leaked containers from any previous hard-killed
  run, identified by the `dbsage-sandbox=1` label. Between the finally and
  the sweep, a leak can survive at most until the next invocation.
"""

import subprocess
import uuid

SANDBOX_LABEL = "dbsage-sandbox=1"
PG_PASSWORD = "dbsage-sandbox"  # throwaway, container-local, never published

CONFIGS = {
    "postgres": {
        "image": "postgres:17",
        "env": [f"POSTGRES_PASSWORD={PG_PASSWORD}"],
        "ready_cmd": ["pg_isready", "-U", "postgres"],
        "seed": (
            "CREATE TABLE products (id serial PRIMARY KEY, name text, "
            "price numeric); "
            "INSERT INTO products (name, price) VALUES "
            "('Bread', 1.99), ('Milk', 2.99), ('Cheese', 9.99);"
        ),
        "default_query": (
            "SELECT name, price FROM products WHERE price > 2 "
            "ORDER BY price DESC;"
        ),
    },
    "mongo": {
        "image": "mongo:8",
        "env": [],
        "ready_cmd": ["mongosh", "--quiet", "--eval", "db.runCommand({ping: 1}).ok"],
        "seed": (
            "db.products.insertMany(["
            "{name: 'Bread', price: 1.99}, {name: 'Milk', price: 2.99}, "
            "{name: 'Cheese', price: 9.99}])"
        ),
        "default_query": (
            "db.products.find({price: {$gt: 2}}, {_id: 0}).sort({price: -1})"
        ),
    },
}

READY_ATTEMPTS = 45  # x2s polling = up to 90s for slow starts
RUN_TIMEOUT = 600  # first run may pull the image


class SandboxError(RuntimeError):
    pass


def _docker(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=timeout
    )


def list_active_sessions() -> dict:
    """Currently-running sandbox containers (Phase 12 dashboard signal).

    Sandbox sessions are deliberately not persisted anywhere (NFR4: no state
    leakage between runs) — a "session list" the way tutor sessions have one
    would contradict that design. What genuinely exists and is safe to report
    is live Docker state: containers with the sandbox label that are up
    *right now*, mid dbsage-practice-command. Degrades gracefully (empty,
    `docker_available: false`) if the Docker daemon isn't reachable — the
    dashboard shouldn't break just because Docker Desktop is off.
    """
    try:
        listing = _docker(
            "ps", "--filter", f"label={SANDBOX_LABEL}",
            "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}",
            timeout=10,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {"docker_available": False, "active_count": 0, "sessions": []}
    if listing.returncode != 0:
        return {"docker_available": False, "active_count": 0, "sessions": []}
    sessions = []
    for line in listing.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            sessions.append({"name": parts[0], "image": parts[1], "status": parts[2]})
    return {
        "docker_available": True,
        "active_count": len(sessions),
        "sessions": sessions,
    }


def cleanup_leaked() -> list[str]:
    """Remove any sandbox containers left over from a hard-killed session."""
    listing = _docker(
        "ps", "-aq", "--filter", f"label={SANDBOX_LABEL}"
    )
    leaked = listing.stdout.split()
    for container_id in leaked:
        _docker("rm", "-f", container_id)
    return leaked


def _exec_in(container: str, db: str, command: str, *, db_tool_args=None):
    if db == "postgres":
        argv = ["exec", container, "psql", "-U", "postgres", "-c", command]
    else:
        argv = ["exec", container, "mongosh", "--quiet", "--eval", command]
    if db_tool_args:
        argv = argv[:2] + db_tool_args + argv[2:]
    return _docker(*argv, timeout=120)


def _wait_ready(container: str, db: str) -> None:
    import time

    for _ in range(READY_ATTEMPTS):
        probe = _docker("exec", container, *CONFIGS[db]["ready_cmd"], timeout=30)
        if probe.returncode == 0:
            return
        time.sleep(2)
    raise SandboxError(f"{db} container did not become ready in time")


def run_practice_session(db: str, query: str | None = None) -> dict:
    """Spin up -> seed -> run one query -> tear down. Returns the transcript."""
    if db not in CONFIGS:
        raise ValueError(f"Unknown db {db!r} — expected one of: {', '.join(CONFIGS)}")
    swept = cleanup_leaked()
    config = CONFIGS[db]
    query = query or config["default_query"]
    container = f"dbsage-sandbox-{uuid.uuid4().hex[:8]}"

    run_args = ["run", "-d", "--rm", "--name", container, "--label", SANDBOX_LABEL]
    for env in config["env"]:
        run_args += ["-e", env]
    run_args.append(config["image"])

    started = _docker(*run_args, timeout=RUN_TIMEOUT)
    if started.returncode != 0:
        raise SandboxError(f"docker run failed: {started.stderr.strip()}")

    try:
        _wait_ready(container, db)
        seeded = _exec_in(container, db, config["seed"])
        if seeded.returncode != 0:
            raise SandboxError(f"seeding failed: {seeded.stderr.strip()}")
        result = _exec_in(container, db, query)
        return {
            "db": db,
            "image": config["image"],
            "container": container,
            "swept_leaks": swept,
            "seed": config["seed"],
            "query": query,
            "exit_code": result.returncode,
            "result": result.stdout.strip(),
            "error": result.stderr.strip() or None,
        }
    finally:
        _docker("rm", "-f", container)


if __name__ == "__main__":
    import json
    import sys

    session = run_practice_session(
        sys.argv[1] if len(sys.argv) > 1 else "postgres",
        sys.argv[2] if len(sys.argv) > 2 else None,
    )
    print(json.dumps(session, indent=2))
