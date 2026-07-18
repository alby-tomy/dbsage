"""Local repo scanner for /recommend (Phase 7, PROJECT.md Section 10).

Extracts *structured signals only* from a local folder:
- dependency manifests (requirements.txt, pyproject.toml, package.json,
  go.mod) -> existing DB drivers/ORMs and languages
- ORM schemas / SQL migration files (schema.prisma, *.sql, SQLAlchemy
  models) -> entity count and relationship hints
- docker-compose*.yml -> existing DB infrastructure

Safety rules (spec-mandated):
- .env files and anything matching credential/secret filename patterns are
  never opened;
- only the files the extraction needs are opened, size-capped;
- raw file contents never leave this module — callers receive the
  known_signals dict of extracted facts only.

Out of scope by design: read/write ratio, scale, consistency, growth —
not visible in static code; the conversational flow always asks for them.
"""

import json
import os
import re
from pathlib import Path

SKIP_DIRS = {
    "node_modules", ".git", ".venv", "venv", "env", "__pycache__", "dist",
    "build", ".idea", ".vscode", "chroma_db", ".mypy_cache", ".pytest_cache",
    "site-packages", "vendor", "target",
}
SECRET_NAME_PATTERNS = (
    ".env", "secret", "credential", "id_rsa", "id_ed25519", ".pem", ".key",
    ".pfx", ".p12", ".keystore", "htpasswd", ".netrc", ".pgpass",
)
MAX_FILE_BYTES = 262_144
MAX_SCHEMA_FILES = 60

# dependency-name substring -> canonical signal name
DB_DEP_MARKERS = {
    "psycopg": "psycopg (PostgreSQL)", "asyncpg": "asyncpg (PostgreSQL)",
    "pg8000": "pg8000 (PostgreSQL)", "sqlalchemy": "SQLAlchemy",
    "alembic": "Alembic", "django": "Django", "pymongo": "pymongo (MongoDB)",
    "motor": "motor (MongoDB)", "mongoengine": "MongoEngine",
    "redis": "redis client", "cassandra": "Cassandra driver",
    "neo4j": "Neo4j driver", "pymysql": "PyMySQL", "mysqlclient": "MySQL client",
    "mariadb": "MariaDB client", "chromadb": "Chroma (vector DB)",
    "pinecone": "Pinecone client", "weaviate": "Weaviate client",
    "pymilvus": "Milvus client", "elasticsearch": "Elasticsearch client",
    "duckdb": "DuckDB", "mongoose": "Mongoose (MongoDB)",
    "mongodb": "MongoDB driver", "ioredis": "ioredis",
    "prisma": "Prisma", "typeorm": "TypeORM", "sequelize": "Sequelize",
    "knex": "Knex", "drizzle-orm": "Drizzle", "better-sqlite3": "SQLite",
    "sqlite3": "SQLite", "mysql2": "MySQL client", "gorm": "GORM",
    "go-redis": "go-redis", "mongo-driver": "MongoDB driver (Go)",
    "pgx": "pgx (PostgreSQL, Go)", "lib/pq": "pq (PostgreSQL, Go)",
}
# names too short/ambiguous for substring matching — exact match only
EXACT_DB_DEPS = {"pg": "pg (PostgreSQL, Node)", "mysql": "MySQL client"}
ORM_BY_DEP = {
    "sqlalchemy": "SQLAlchemy", "django": "Django ORM", "prisma": "Prisma",
    "typeorm": "TypeORM", "sequelize": "Sequelize", "mongoose": "Mongoose",
    "mongoengine": "MongoEngine", "gorm": "GORM", "drizzle-orm": "Drizzle",
}
DB_IMAGE_MARKERS = (
    "postgres", "mysql", "mariadb", "mongo", "redis", "cassandra", "neo4j",
    "elasticsearch", "opensearch", "cockroach", "dynamodb", "milvus",
    "weaviate", "chroma", "clickhouse", "sqlserver", "mssql",
)


def _is_secret_name(name: str) -> bool:
    lowered = name.lower()
    return any(pattern in lowered for pattern in SECRET_NAME_PATTERNS)


def _read(path: Path) -> str:
    """Open a file only if it's safe and small; contents stay in-module."""
    if _is_secret_name(path.name):
        return ""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if not _is_secret_name(filename):
                yield Path(dirpath) / filename


def _dep_names(root: Path, files: list[Path]) -> tuple[list[str], list[str]]:
    """Collect declared dependency names and detected languages."""
    deps, languages = set(), set()
    for path in files:
        name = path.name.lower()
        if name == "requirements.txt":
            languages.add("Python")
            for line in _read(path).splitlines():
                line = line.split("#")[0].strip()
                if line:
                    deps.add(re.split(r"[<>=!\[~;\s]", line)[0].lower())
        elif name == "pyproject.toml":
            languages.add("Python")
            for match in re.findall(r'"([A-Za-z0-9_.\-]+)[^"]*"', _read(path)):
                deps.add(match.lower())
        elif name == "package.json":
            languages.add("JavaScript/TypeScript")
            try:
                data = json.loads(_read(path) or "{}")
            except json.JSONDecodeError:
                continue
            for section in ("dependencies", "devDependencies"):
                deps.update(k.lower() for k in data.get(section, {}))
        elif name == "go.mod":
            languages.add("Go")
            deps.update(
                m.lower() for m in re.findall(r"^\s*([\w./\-]+)\s+v", _read(path), re.M)
            )
    return sorted(deps), sorted(languages)


def _match_db_deps(deps: list[str]) -> tuple[list[str], str | None]:
    found, orm = [], None
    for marker, label in DB_DEP_MARKERS.items():
        if any(marker in dep for dep in deps) and label not in found:
            found.append(label)
    for dep, label in EXACT_DB_DEPS.items():
        if dep in deps and label not in found:
            found.append(label)
    for marker, label in ORM_BY_DEP.items():
        if any(marker in dep for dep in deps):
            orm = label
            break
    return found, orm


def _scan_sql(files: list[Path]) -> tuple[set[str], list[str]]:
    entities, hints = set(), []
    for path in [f for f in files if f.suffix.lower() == ".sql"][:MAX_SCHEMA_FILES]:
        for statement in _read(path).split(";"):
            match = re.search(
                r"create\s+table\s+(?:if\s+not\s+exists\s+)?[\"'`]?(\w+)",
                statement, re.I,
            )
            if not match:
                continue
            table = match.group(1).lower()
            entities.add(table)
            for ref in re.findall(r"references\s+[\"'`]?(\w+)", statement, re.I):
                hint = f"{table} -> {ref.lower()} (FK)"
                if hint not in hints:
                    hints.append(hint)
    return entities, hints


def _scan_prisma(files: list[Path]) -> tuple[set[str], list[str], bool]:
    entities, hints, found = set(), [], False
    for path in [f for f in files if f.name == "schema.prisma"]:
        found = True
        text = _read(path)
        models = re.findall(r"^model\s+(\w+)", text, re.M)
        entities.update(m.lower() for m in models)
        for model, body in re.findall(r"model\s+(\w+)\s*\{(.*?)\}", text, re.S):
            for target in re.findall(r"^\s*\w+\s+(\w+)(\[\])?.*@relation", body, re.M):
                hints.append(f"{model} -> {target[0]}{' (1:many)' if target[1] else ''}")
    return entities, hints, found


def _scan_sqlalchemy(files: list[Path]) -> tuple[set[str], list[str]]:
    entities, hints = set(), []
    scanned = 0
    for path in [f for f in files if f.suffix == ".py"]:
        if scanned >= MAX_SCHEMA_FILES:
            break
        text = _read(path)
        if "__tablename__" not in text:
            continue
        scanned += 1
        entities.update(
            t.lower() for t in re.findall(r"__tablename__\s*=\s*[\"'](\w+)[\"']", text)
        )
        for target in re.findall(r"ForeignKey\(\s*[\"'](\w+)\.\w+[\"']", text):
            hint = f"FK -> {target}"
            if hint not in hints:
                hints.append(hint)
    return entities, hints


def _scan_compose(files: list[Path]) -> list[str]:
    infra = []
    for path in files:
        if not re.fullmatch(r"docker-compose[\w.\-]*\.ya?ml", path.name.lower()):
            continue
        images = [
            img.strip("\"'")
            for img in re.findall(r"image:\s*([^\s#]+)", _read(path))
            if any(marker in img.lower() for marker in DB_IMAGE_MARKERS)
        ]
        if images:
            infra.append(f"{path.name}: " + ", ".join(sorted(set(images))))
    return infra


def scan_repo(path: str) -> dict:
    """Scan a local folder; return the known_signals dict (structured facts
    only — see module docstring)."""
    root = Path(path).expanduser()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {path}")

    files = list(_walk(root))
    deps, languages = _dep_names(root, files)
    db_deps, orm = _match_db_deps(deps)

    sql_entities, sql_hints = _scan_sql(files)
    prisma_entities, prisma_hints, prisma_found = _scan_prisma(files)
    sa_entities, sa_hints = _scan_sqlalchemy(files)
    if prisma_found and orm is None:
        orm = "Prisma"

    entities = sql_entities | prisma_entities | sa_entities
    hints = (sql_hints + prisma_hints + sa_hints)[:12]

    return {
        "languages": languages,
        "existing_db_deps": db_deps,
        "orm_detected": orm,
        "entity_count": len(entities),
        "relationship_hints": hints,
        "existing_infra": _scan_compose(files),
    }


if __name__ == "__main__":
    import sys

    print(json.dumps(scan_repo(sys.argv[1] if len(sys.argv) > 1 else "."), indent=2))
