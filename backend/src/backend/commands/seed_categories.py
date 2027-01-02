"""Loads the categories from a file: `python -m backend.commands.seed_categories`."""

import argparse
import tomllib
from decimal import Decimal
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from backend.core.config import ConfigurationError, load_job_settings
from backend.core.db import create_db_engine
from backend.exceptions import ServiceError
from backend.models import CategoryData, CategoryType, IncomeSource, Scope
from backend.repositories.budget_override import BudgetOverrideRepository
from backend.repositories.category import CategoryRepository
from backend.repositories.past_budget import PastBudgetRepository
from backend.repositories.rule import RuleRepository
from backend.repositories.setting import SettingRepository
from backend.repositories.transaction import TransactionRepository
from backend.services.category import CategoryService
from backend.services.metrics.months import get_today
from backend.services.settings import SettingsService


class CategoryEntry(BaseModel):
    """One category in the file."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    type: CategoryType
    budget: Annotated[Decimal, Field(ge=0, decimal_places=2)] | None = None
    source: IncomeSource | None = None
    taxable: bool = False
    default_scope: Scope | None = None

    def to_data(self) -> CategoryData:
        """Return the category with its budget in cents."""
        return CategoryData(
            name=self.name,
            type=self.type,
            default_scope=self.default_scope,
            monthly_budget=None if self.budget is None else int(self.budget * 100),
            is_taxable=self.taxable,
            income_source=self.source,
        )


class CategoryFile(BaseModel):
    """The whole file."""

    model_config = ConfigDict(extra="forbid")

    category: list[CategoryEntry]


def read_categories(path: Path) -> list[CategoryData]:
    """Read the categories from a TOML file."""
    with path.open("rb") as file:
        content = tomllib.load(file, parse_float=Decimal)
    return [entry.to_data() for entry in CategoryFile.model_validate(content).category]


def main() -> None:
    """Load the file and save its categories."""
    parser = argparse.ArgumentParser(description="Load the categories from a file.")
    parser.add_argument("path", type=Path, nargs="?", default="categories.toml")
    path: Path = parser.parse_args().path
    try:
        categories = read_categories(path)
        engine = create_db_engine(load_job_settings())
        with Session(engine) as session:
            service = CategoryService(
                session,
                CategoryRepository(session),
                TransactionRepository(session),
                RuleRepository(session),
                BudgetOverrideRepository(session),
                PastBudgetRepository(session),
                SettingsService(session, SettingRepository(session)),
            )
            result = service.import_categories(categories, get_today())
    except FileNotFoundError:
        raise SystemExit(f"{path} not found.") from None
    except (
        ConfigurationError,
        ServiceError,
        ValidationError,
        tomllib.TOMLDecodeError,
    ) as error:
        raise SystemExit(str(error)) from None
    print(f"Added {result.added} and updated {result.updated} categories.")


if __name__ == "__main__":
    main()
