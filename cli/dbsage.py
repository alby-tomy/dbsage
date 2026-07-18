"""DBSage CLI (Typer) — Phases 4 and 7.

Usage:
  dbsage ask "<question>"
  dbsage recommend [--repo <path>] [--data-shape ... --access ... --scale ...
                    --consistency ... --stack ...]
tutor and sandbox commands arrive in later phases (PROJECT.md Section 10).
Talks to the FastAPI backend; start it from the repo root with:
python -m uvicorn backend.main:app --port 8000
"""

import os
import sys

import requests
import typer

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


if __name__ == "__main__":
    app()
