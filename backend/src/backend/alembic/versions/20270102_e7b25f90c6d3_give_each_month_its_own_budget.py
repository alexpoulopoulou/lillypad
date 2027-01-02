"""give each month its own budget

Revision ID: e7b25f90c6d3
Revises: c41d7e0a95b2
Create Date: 2027-01-02 16:00:00.000000
"""

from datetime import date, timedelta
from itertools import pairwise
from uuid import uuid7

import sqlalchemy as sa
from alembic import op

revision: str = "e7b25f90c6d3"
down_revision: str | None = "c41d7e0a95b2"
branch_labels: str | None = None
depends_on: str | None = None

category = sa.table(
    "category", sa.column("id", sa.Uuid()), sa.column("monthly_budget", sa.BigInteger())
)
month_budget = sa.table(
    "month_budget",
    sa.column("id", sa.Uuid()),
    sa.column("category_id", sa.Uuid()),
    sa.column("month", sa.Date()),
    sa.column("amount", sa.BigInteger()),
)
override = sa.table(
    "budget_override",
    sa.column("category_id", sa.Uuid()),
    sa.column("month", sa.Date()),
    sa.column("amount", sa.BigInteger()),
)
past_budget = sa.table(
    "past_budget",
    sa.column("id", sa.Uuid()),
    sa.column("category_id", sa.Uuid()),
    sa.column("end_month", sa.Date()),
    sa.column("amount", sa.BigInteger()),
)


def upgrade() -> None:
    """Apply the change. Every month keeps the budget it had."""
    op.create_table(
        "month_budget",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount >= 0", name=op.f("ck_month_budget_amount_is_not_negative")
        ),
        sa.CheckConstraint(
            "extract(day from month) = 1",
            name=op.f("ck_month_budget_month_is_a_first_day"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["category.id"], name=op.f("fk_month_budget_category_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_month_budget")),
        sa.UniqueConstraint(
            "category_id", "month", name=op.f("uq_month_budget_category_id_month")
        ),
    )
    _copy_budgets()
    op.drop_table("budget_override")
    op.drop_table("past_budget")
    op.drop_constraint(op.f("ck_category_budget_is_for_expenses"), "category")
    op.drop_constraint(op.f("ck_category_budget_is_not_negative"), "category")
    op.drop_column("category", "monthly_budget")


def _copy_budgets() -> None:
    connection = op.get_bind()
    day = connection.scalar(
        sa.text("select value from setting where key = 'month_start_day'")
    )
    today = date.today()
    running = today.replace(day=1)
    if today.day < (day or 10):
        running = _previous(running)
    for category_id, current in connection.execute(
        sa.select(category.c.id, category.c.monthly_budget).where(
            category.c.monthly_budget.is_not(None)
        )
    ).all():
        single = dict(
            connection.execute(
                sa.select(override.c.month, override.c.amount).where(
                    override.c.category_id == category_id
                )
            ).all()
        )
        past = connection.execute(
            sa.select(past_budget.c.end_month, past_budget.c.amount)
            .where(past_budget.c.category_id == category_id)
            .order_by(past_budget.c.end_month)
        ).all()
        # Every month in which the budget can be another one than before.
        months = {running}
        for month in (*single, *(end for end, _ in past)):
            months |= {_previous(month), month, _next(month)}
        last: int | None = None
        for month in sorted(months):
            usual = next((amount for end, amount in past if month < end), current)
            amount = single.get(month, usual)
            if amount != last or month == running:
                connection.execute(
                    month_budget.insert().values(
                        id=uuid7(), category_id=category_id, month=month, amount=amount
                    )
                )
            last = amount


def _previous(month: date) -> date:
    return (month - timedelta(days=1)).replace(day=1)


def _next(month: date) -> date:
    return (month + timedelta(days=31)).replace(day=1)


def downgrade() -> None:
    """Undo the change. Every month keeps the budget it had."""
    op.create_table(
        "past_budget",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("end_month", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount >= 0", name=op.f("ck_past_budget_amount_is_not_negative")
        ),
        sa.CheckConstraint(
            "extract(day from end_month) = 1",
            name=op.f("ck_past_budget_month_is_a_first_day"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["category.id"], name=op.f("fk_past_budget_category_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_past_budget")),
        sa.UniqueConstraint(
            "category_id",
            "end_month",
            name=op.f("uq_past_budget_category_id_end_month"),
        ),
    )
    op.create_table(
        "budget_override",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount >= 0", name=op.f("ck_budget_override_amount_is_not_negative")
        ),
        sa.CheckConstraint(
            "extract(day from month) = 1",
            name=op.f("ck_budget_override_month_is_a_first_day"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["category.id"],
            name=op.f("fk_budget_override_category_id"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_budget_override")),
        sa.UniqueConstraint(
            "category_id", "month", name=op.f("uq_budget_override_category_id_month")
        ),
    )
    op.add_column("category", sa.Column("monthly_budget", sa.BigInteger()))

    connection = op.get_bind()
    budgets: dict[object, list[tuple[date, int]]] = {}
    for category_id, month, amount in connection.execute(
        sa.select(
            month_budget.c.category_id, month_budget.c.month, month_budget.c.amount
        ).order_by(month_budget.c.month)
    ):
        budgets.setdefault(category_id, []).append((month, amount))
    for category_id, items in budgets.items():
        connection.execute(
            category.update()
            .where(category.c.id == category_id)
            .values(monthly_budget=items[-1][1])
        )
        for (_, amount), (end_month, _) in pairwise(items):
            connection.execute(
                past_budget.insert().values(
                    id=uuid7(),
                    category_id=category_id,
                    end_month=end_month,
                    amount=amount,
                )
            )

    op.create_check_constraint(
        op.f("ck_category_budget_is_for_expenses"),
        "category",
        "(type = 'income') = (monthly_budget IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_category_budget_is_not_negative"), "category", "monthly_budget >= 0"
    )
    op.drop_table("month_budget")
