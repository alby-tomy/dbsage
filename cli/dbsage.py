"""DBSage CLI (Typer) — Phase 4.

Usage: dbsage ask "<question>"
recommend, tutor, and sandbox commands arrive in later phases (PROJECT.md
Section 10). Talks to the FastAPI backend; start it from the repo root with:
python -m uvicorn backend.main:app --port 8000
"""

import os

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


if __name__ == "__main__":
    app()
