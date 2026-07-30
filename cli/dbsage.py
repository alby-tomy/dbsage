"""DBSage CLI (Typer) — Phases 4, 7, and 8.

Usage:
  dbsage ask "<question>"
  dbsage recommend [--repo <path>] [--data-shape ... --access ... --scale ...
                    --consistency ... --stack ...]
  dbsage tutor --db postgres --level beginner
  dbsage tutor --session <id> [--advance] [--message "..."] [--level ...]
The sandbox command arrives in Phase 9 (PROJECT.md Section 10).
Talks to the FastAPI backend; start it from the repo root with:
python -m uvicorn backend.main:app --port 8000
"""

import os
import sys
from pathlib import Path

import requests
import typer
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # for backend.*

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

API_URL = os.environ.get("DBSAGE_API_URL", "http://localhost:8000")
REQUEST_TIMEOUT_SECONDS = 600  # CPU-only inference can take minutes

app = typer.Typer(help="DBSage — a specialist assistant for databases.")


@app.callback()
def main() -> None:
    """DBSage — ask database questions grounded in ingested documentation."""


@app.command()
def ask(question: str) -> None:
    """Ask a database question and print the grounded answer."""
    try:
        response = requests.post(
            f"{API_URL}/ask",
            json={"question": question},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.ConnectionError:
        typer.secho(
            f"Cannot reach the DBSage backend at {API_URL}.\n"
            "Start it from the repo root with: "
            "python -m uvicorn backend.main:app --port 8000",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    except requests.HTTPError as exc:
        typer.secho(f"Backend error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    data = response.json()
    if not data["context_used"]:
        typer.secho(
            "[unverified — no matching documentation found]",
            fg=typer.colors.YELLOW,
            bold=True,
        )
        typer.echo()
    typer.echo(data["answer"])
    if data["sources"]:
        typer.echo()
        typer.secho("Sources:", fg=typer.colors.CYAN, bold=True)
        for source in data["sources"]:
            note = (
                f"distance {source['distance']}"
                if source["distance"] is not None
                else "from cache"
            )
            typer.secho(
                f"  {source['source']} :: {source['heading']} ({note})",
                fg=typer.colors.CYAN,
            )


def _post(endpoint: str, payload: dict) -> dict:
    try:
        response = requests.post(
            f"{API_URL}{endpoint}", json=payload, timeout=REQUEST_TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.ConnectionError:
        typer.secho(
            f"Cannot reach the DBSage backend at {API_URL}.\n"
            "Start it from the repo root with: "
            "python -m uvicorn backend.main:app --port 8000",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    except requests.HTTPError as exc:
        detail = ""
        try:
            detail = f" — {exc.response.json().get('detail', '')}"
        except Exception:
            pass
        typer.secho(f"Backend error: {exc}{detail}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    return response.json()


@app.command()
def recommend(
    repo: str = typer.Option(None, "--repo", help="Scan a local repo to pre-fill stack/data-shape signals."),
    data_shape: str = typer.Option(None, "--data-shape"),
    access_patterns: str = typer.Option(None, "--access"),
    scale: str = typer.Option(None, "--scale"),
    consistency: str = typer.Option(None, "--consistency"),
    stack_constraints: str = typer.Option(None, "--stack"),
    notes: str = typer.Option(None, "--notes"),
    no_input: bool = typer.Option(
        False, "--no-input", help="Never prompt; list missing fields and exit 2."
    ),
) -> None:
    """Get a ranked database recommendation with explicit tradeoffs."""
    requirements = {
        key: value
        for key, value in {
            "data_shape": data_shape,
            "access_patterns": access_patterns,
            "scale": scale,
            "consistency": consistency,
            "stack_constraints": stack_constraints,
        }.items()
        if value
    }
    payload = {"requirements": requirements, "notes": notes, "repo_path": repo}
    data = _post("/recommend", payload)

    if data.get("known_signals"):
        typer.secho("Repo scan signals:", fg=typer.colors.CYAN, bold=True)
        for key, value in data["known_signals"].items():
            typer.secho(f"  {key}: {value}", fg=typer.colors.CYAN)
        typer.echo()

    while data["status"] == "need_input":
        if data.get("prefilled"):
            typer.secho("Pre-filled from repo scan:", fg=typer.colors.GREEN)
            for key, value in data["prefilled"].items():
                typer.secho(f"  {key}: {value}", fg=typer.colors.GREEN)
            typer.echo()
        typer.secho("I still need the following:", bold=True)
        for field, question in data["questions"].items():
            typer.echo(f"  - {field}: {question}")
        if no_input or not sys.stdin.isatty():
            typer.secho(
                "\n(non-interactive: pass the missing fields as options, e.g. "
                "--scale \"...\" --consistency \"...\")",
                fg=typer.colors.YELLOW,
            )
            raise typer.Exit(code=2)
        typer.echo()
        for field, question in data["questions"].items():
            requirements[field] = typer.prompt(question)
        payload["requirements"] = requirements
        data = _post("/recommend", payload)

    if not data["context_used"]:
        typer.secho(
            "[unverified — no matching documentation found]",
            fg=typer.colors.YELLOW,
            bold=True,
        )
        typer.echo()
    enforcement = data.get("score_enforcement") or {}
    if enforcement.get("overridden"):
        typer.secho(
            "[score totals recomputed in code — model arithmetic corrected]",
            fg=typer.colors.YELLOW,
        )
        typer.echo()
    elif enforcement.get("status") == "non_numeric":
        typer.secho(
            "[warning: score table contains non-numeric cells the backend "
            "could not verify]",
            fg=typer.colors.YELLOW,
        )
        typer.echo()
    typer.echo(data["answer"])
    if data.get("sources"):
        typer.echo()
        typer.secho("Sources:", fg=typer.colors.CYAN, bold=True)
        for source in data["sources"]:
            note = (
                f"distance {source['distance']}"
                if source["distance"] is not None
                else "from cache"
            )
            typer.secho(
                f"  {source['source']} :: {source['heading']} ({note})",
                fg=typer.colors.CYAN,
            )


@app.command()
def tutor(
    db: str = typer.Option(None, "--db", help="postgres | mongo (start a new session)"),
    level: str = typer.Option(None, "--level", help="Skill level (e.g. beginner, intermediate, advanced)"),
    session: str = typer.Option(None, "--session", help="Continue an existing session by id"),
    message: str = typer.Option(None, "--message", help="Your reply/question for this turn"),
    advance: bool = typer.Option(False, "--advance", help="Mark current topic done and move on"),
) -> None:
    """Adaptive tutoring with per-learner progress tracking."""
    payload = {
        "session_id": session,
        "db": db,
        "skill_level": level,
        "message": message,
        "advance": advance,
    }
    data = _post("/tutor/session", payload)
    info = data["session"]
    position = (
        f"topic {info['topic_index'] + 1}/{info['curriculum_length']}: "
        f"{info['current_topic']}"
        if info["current_topic"]
        else "curriculum complete"
    )
    typer.secho(
        f"Session {info['session_id']} — {info['db']} ({info['skill_level']}) — {position}",
        fg=typer.colors.CYAN,
        bold=True,
    )
    if info["topics_completed"]:
        typer.secho(
            "Completed: " + ", ".join(info["topics_completed"]), fg=typer.colors.CYAN
        )
    typer.echo()
    if data["status"] == "ok" and not data["context_used"]:
        typer.secho(
            "[unverified — no matching documentation found]",
            fg=typer.colors.YELLOW,
            bold=True,
        )
        typer.echo()
    typer.echo(data["answer"])
    if data.get("sources"):
        typer.echo()
        typer.secho("Sources:", fg=typer.colors.CYAN, bold=True)
        for source in data["sources"]:
            typer.secho(
                f"  {source['source']} :: {source['heading']} "
                f"(distance {source['distance']})",
                fg=typer.colors.CYAN,
            )


@app.command()
def practice(
    db: str = typer.Argument(..., help="postgres | mongo"),
    query: str = typer.Option(None, "--query", help="Query to run (default: a demo query over the seeded data)"),
    no_explain: bool = typer.Option(False, "--no-explain", help="Skip the LLM commentary on the result"),
) -> None:
    """Run a query against a disposable sandboxed database container."""
    from backend.sandbox.docker_manager import SandboxError, run_practice_session

    typer.secho(f"Spinning up a disposable {db} sandbox...", fg=typer.colors.CYAN)
    try:
        session = run_practice_session(db, query)
    except (SandboxError, ValueError) as exc:
        typer.secho(f"Sandbox error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    if session["swept_leaks"]:
        typer.secho(
            f"(cleaned up {len(session['swept_leaks'])} leaked container(s) "
            "from a previous interrupted run)",
            fg=typer.colors.YELLOW,
        )
    typer.secho(
        f"Container {session['container']} ({session['image']}) — seeded, "
        "queried, torn down.",
        fg=typer.colors.CYAN,
    )
    typer.echo()
    typer.secho("Query:", bold=True)
    typer.echo(f"  {session['query']}")
    typer.secho("Result:", bold=True)
    typer.echo(session["result"] or "(no output)")
    if session["error"]:
        typer.secho(f"stderr: {session['error']}", fg=typer.colors.RED)

    if no_explain or session["exit_code"] != 0:
        return
    typer.echo()
    typer.secho("Explanation (via /ask):", fg=typer.colors.CYAN, bold=True)
    question = (
        f"I ran this query against a fresh {db} sandbox seeded with a small "
        f"'products' table/collection (Bread 1.99, Milk 2.99, Cheese 9.99):\n"
        f"{session['query']}\n"
        f"It returned:\n{session['result']}\n"
        f"Explain what the query did and why this output was returned."
    )
    try:
        data = _post("/ask", {"question": question})
    except typer.Exit:
        typer.secho(
            "(backend not reachable — sandbox ran fine, skipping explanation)",
            fg=typer.colors.YELLOW,
        )
        return
    if not data["context_used"]:
        typer.secho(
            "[unverified — no matching documentation found]",
            fg=typer.colors.YELLOW,
            bold=True,
        )
    typer.echo(data["answer"])


if __name__ == "__main__":
    app()
