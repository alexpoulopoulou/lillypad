import json
from pathlib import Path

import pytest
from fastapi import FastAPI

from backend.commands.write_openapi import FILE, main, make_openapi_text

BACKEND = Path(__file__).parents[2]


def test_file_is_up_to_date() -> None:
    text = (BACKEND / FILE).read_text(encoding="utf-8")

    assert text == make_openapi_text(), (
        "Run `uv run python -m backend.commands.write_openapi`, "
        "and then `pnpm types` in the frontend."
    )


def test_settings_do_not_change_the_schema(app: FastAPI) -> None:
    assert json.loads(make_openapi_text()) == app.openapi()


def test_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)

    main()

    assert (tmp_path / FILE).read_text(encoding="utf-8") == make_openapi_text()
