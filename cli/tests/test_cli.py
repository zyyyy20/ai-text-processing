from click.testing import CliRunner

from ai_app_cli import main
from ai_app_cli.main import cli


def test_translate_requires_text():
    result = CliRunner().invoke(cli, ["translate"])

    assert result.exit_code != 0
    assert "Missing option" in result.output


def test_help_lists_commands():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "translate" in result.output
    assert "summarize" in result.output


class FakeCreateResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, str]:
        return {"taskId": "task-1"}


class FakeStreamResponse:
    def __enter__(self) -> "FakeStreamResponse":
        return self

    def __exit__(self, *_args) -> None:
        return None

    def raise_for_status(self) -> None:
        return None

    def iter_lines(self):
        yield 'event: token'
        yield 'data: {"text":"你"}'
        yield 'data: {"text":"好"}'
        yield 'event: task_done'
        yield 'data: {"status":"done"}'


def test_translate_streams_tokens(monkeypatch):
    posted: list[dict] = []

    def fake_post(url, json, timeout, trust_env):
        posted.append({"url": url, "json": json, "timeout": timeout, "trust_env": trust_env})
        return FakeCreateResponse()

    def fake_stream(method, url, timeout, trust_env):
        assert method == "GET"
        assert url == "http://localhost:8000/api/task/task-1/stream"
        assert timeout is None
        assert trust_env is False
        return FakeStreamResponse()

    monkeypatch.setattr(main.httpx, "post", fake_post)
    monkeypatch.setattr(main.httpx, "stream", fake_stream)

    result = CliRunner().invoke(
        cli,
        ["translate", "--text", "Hello", "--from", "en", "--to", "zh"],
    )

    assert result.exit_code == 0
    assert result.output == "你好\n"
    assert posted == [
        {
            "url": "http://localhost:8000/api/task",
            "json": {
                "functionType": "translate",
                "inputText": "Hello",
                "params": {"from": "en", "to": "zh"},
            },
            "timeout": 10,
            "trust_env": False,
        }
    ]
