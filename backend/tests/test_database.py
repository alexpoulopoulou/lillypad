"""Tests of the migrations, and of the isolation between tests."""

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, inspect, text
from sqlalchemy.orm import Session

from backend.api.deps import SessionDep


def test_migrations_can_be_undone_and_applied(
    connection: Connection, alembic_config: Config
) -> None:
    alembic_config.attributes["connection"] = connection

    command.downgrade(alembic_config, "base")
    assert inspect(connection).get_table_names() == ["alembic_version"]

    command.upgrade(alembic_config, "head")


def test_migrations_match_the_tables(
    connection: Connection, alembic_config: Config
) -> None:
    alembic_config.attributes["connection"] = connection

    command.check(alembic_config)


@pytest.mark.parametrize("run", [1, 2])
def test_commit_stays_inside_the_test(
    run: int, app: FastAPI, client: TestClient, session: Session
) -> None:
    @app.post("/commit")
    def commit(session: SessionDep) -> None:
        session.execute(text("create table committed (id int)"))
        session.commit()

    @app.post("/forget")
    def forget(session: SessionDep) -> None:
        session.execute(text("create table forgotten (id int)"))

    client.post("/commit").raise_for_status()
    client.post("/forget").raise_for_status()

    # The second run fails at "create table" if the first one leaves its table.
    assert inspect(session.connection()).has_table("committed")
    assert not inspect(session.connection()).has_table("forgotten")


def test_budgets_survive_the_new_table(
    connection: Connection, alembic_config: Config
) -> None:
    """Every month has the same budget before, after, and after undoing it."""
    alembic_config.attributes["connection"] = connection
    command.downgrade(alembic_config, "c41d7e0a95b2")
    connection.execute(
        text("""
        insert into category (id, name, type, monthly_budget, is_taxable)
        values (gen_random_uuid(), 'Food', 'variable', 500, false);
        insert into past_budget (id, category_id, end_month, amount)
        select gen_random_uuid(), id, '2020-06-01', 100 from category;
        insert into budget_override (id, category_id, month, amount)
        select gen_random_uuid(), id, month::date, amount from category,
        (values ('2020-03-01', 7), ('2020-06-01', 8)) as single (month, amount);
        """)
    )

    command.upgrade(alembic_config, "head")

    budgets = text("select month::text, amount from month_budget order by month")
    *old, (_, current) = connection.execute(budgets).all()
    assert old == [
        ("2020-02-01", 100),
        ("2020-03-01", 7),
        ("2020-04-01", 100),
        ("2020-06-01", 8),
        ("2020-07-01", 500),
    ]
    # The running month always has its own.
    assert current == 500

    command.downgrade(alembic_config, "c41d7e0a95b2")
    past = text("""
        select end_month::text, amount from past_budget order by end_month limit 4
        """)
    assert connection.execute(past).all() == [
        ("2020-03-01", 100),
        ("2020-04-01", 7),
        ("2020-06-01", 100),
        ("2020-07-01", 8),
    ]
    assert connection.scalar(text("select monthly_budget from category")) == 500
    command.upgrade(alembic_config, "head")
