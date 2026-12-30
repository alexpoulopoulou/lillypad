from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.commands.seed_categories import read_categories
from backend.models import CategoryData, CategoryType, IncomeSource, Scope

BACKEND = Path(__file__).parent.parent.parent


def test_example_file_is_valid() -> None:
    categories = {
        data.name: data for data in read_categories(BACKEND / "categories.example.toml")
    }

    assert categories["Example food"].monthly_budget == 123_45
    assert categories["Example tools"] == CategoryData(
        "Example tools",
        CategoryType.VARIABLE,
        default_scope=Scope.BUSINESS,
        monthly_budget=10_00,
    )
    assert categories["Example salary"] == CategoryData(
        "Example salary",
        CategoryType.INCOME,
        is_taxable=True,
        income_source=IncomeSource.EMPLOYER,
    )


@pytest.mark.parametrize(
    "line", ["budget = 1.234", "budget = -1", 'type = "other"', "bugdet = 1"]
)
def test_mistake_in_the_file_is_refused(tmp_path: Path, line: str) -> None:
    path = tmp_path / "categories.toml"
    kind = "" if line.startswith("type") else 'type = "fixed"\n'
    path.write_text(f'[[category]]\nname = "Test"\n{kind}{line}\n')

    with pytest.raises(ValidationError):
        read_categories(path)
