"""Tables, and the request and response schemas.

Import every table here, so migrations can find it.
"""

from backend.models.account import Account, Scope
from backend.models.balance_snapshot import BalanceSnapshot
from backend.models.bank_link import BankLink
from backend.models.bank_session import BankSession, BankSessionStatus
from backend.models.base import Base
from backend.models.category import Category, CategoryData, CategoryType, IncomeSource
from backend.models.category_group import CategoryGroup
from backend.models.invoice_vat import InvoiceVat
from backend.models.month_budget import MonthBudget
from backend.models.rule import Rule, RuleField
from backend.models.setting import AppSettings, Setting
from backend.models.transaction import Transaction

__all__ = [
    "Account",
    "AppSettings",
    "BalanceSnapshot",
    "BankLink",
    "BankSession",
    "BankSessionStatus",
    "Base",
    "Category",
    "CategoryData",
    "CategoryGroup",
    "CategoryType",
    "IncomeSource",
    "InvoiceVat",
    "MonthBudget",
    "Rule",
    "RuleField",
    "Scope",
    "Setting",
    "Transaction",
]
