import json
import os
import sys

import click
import httpx


def api_base_url() -> str:
    return os.getenv("AI_APP_API_BASE_URL", "http://localhost:8000").rstrip("/")


@click.group()
def cli() -> None:
    """Call the AI text processing backend."""


@cli.command()
@click.option("--text", required=True)
@click.option("--from", "source", required=True, type=click.Choice(["en", "zh"]))
@click.option("--to", "target", required=True, type=click.Choice(["en", "zh"]))
def translate(text: str, source: str, target: str) -> None:
    task_id = create_task("translate", text, {"from": source, "to": target})
    stream_task(task_id)


@cli.command()
@click.option("--text", required=True)
@click.option("--max-points", required=True, type=click.IntRange(1, 10))
def summarize(text: str, max_points: int) -> None:
    task_id = create_task("summarize", text, {"maxPoints": max_points})
    stream_task(task_id)


def create_task(function_type: str, input_text: str, params: dict) -> str:
    response = httpx.post(
        f"{api_base_url()}/api/task",
        json={"functionType": function_type, "inputText": input_text, "params": params},
        timeout=10,
        trust_env=False,
    )
    response.raise_for_status()
    return response.json()["taskId"]


def stream_task(task_id: str) -> None:
    try:
        with httpx.stream(
            "GET",
            f"{api_base_url()}/api/task/{task_id}/stream",
            timeout=None,
            trust_env=False,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line.startswith("data: "):
                    continue
                data = json.loads(line.removeprefix("data: "))
                if "text" in data:
                    click.echo(data["text"], nl=False)
                    sys.stdout.flush()
                if data.get("status") in {"done", "failed", "cancelled"}:
                    click.echo()
                    return
    except KeyboardInterrupt:
        httpx.delete(f"{api_base_url()}/api/task/{task_id}", timeout=5, trust_env=False)
        click.echo("\nCancelled.", err=True)
