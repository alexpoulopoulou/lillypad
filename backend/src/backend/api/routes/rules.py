"""Routes of the categorisation rules."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import RuleServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import RuleNotFoundError
from backend.models.rule_schemas import (
    RuleInput,
    RuleItem,
    RuleMemory,
    RuleOrder,
    RuleUndo,
    TransactionToRemember,
)

router = APIRouter(prefix="/rules", tags=["rules"])

error_statuses: ErrorStatuses = {RuleNotFoundError: 404}


@router.get("")
def list_rules(service: RuleServiceDep) -> list[RuleItem]:
    """Return every rule, in the order to try them."""
    return service.list_all()


@router.post("", status_code=201)
def add_rule(service: RuleServiceDep, rule: RuleInput) -> RuleItem:
    """Add a rule, which is tried last."""
    return service.add(rule)


# This must come before the route with an ID, which would match it too.
@router.put("/order")
def reorder_rules(service: RuleServiceDep, order: RuleOrder) -> list[RuleItem]:
    """Set the order of the rules."""
    return service.reorder(order.rule_ids)


@router.put("/{rule_id}")
def change_rule(service: RuleServiceDep, rule_id: UUID, rule: RuleInput) -> RuleItem:
    """Replace all the values of a rule. It keeps its place in the order."""
    return service.change(rule_id, rule)


@router.delete("/{rule_id}", status_code=204)
def delete_rule(service: RuleServiceDep, rule_id: UUID) -> None:
    """Delete a rule. Transactions keep the category it gave them."""
    service.delete(rule_id)


@router.post("/remember")
def remember_category(
    service: RuleServiceDep, transaction: TransactionToRemember
) -> RuleMemory:
    """Give similar transactions the category of this one from now on."""
    return service.remember(transaction.transaction_id)


@router.post("/forget", status_code=204)
def forget_category(service: RuleServiceDep, undo: RuleUndo) -> None:
    """Undo what was remembered, with the answer that said so."""
    service.forget(undo)
