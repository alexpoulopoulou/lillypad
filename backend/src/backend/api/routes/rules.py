"""Routes of the categorisation rules."""

from uuid import UUID

from fastapi import APIRouter

from backend.api.deps import RuleServiceDep
from backend.api.errors import ErrorStatuses
from backend.exceptions import RuleNotFoundError
from backend.models.rule_schemas import (
    RuleInput,
    RuleItem,
    RuleOrder,
    RuleResult,
    RuleSuggestion,
)

router = APIRouter(prefix="/rules", tags=["rules"])

error_statuses: ErrorStatuses = {RuleNotFoundError: 404}


@router.get("")
def list_rules(service: RuleServiceDep) -> list[RuleItem]:
    """Return every rule, in the order to try them."""
    return service.list_all()


@router.get("/suggestion")
def suggest_rule(
    service: RuleServiceDep, transaction_id: UUID
) -> RuleSuggestion | None:
    """Suggest a rule for transactions like this one, or nothing."""
    return service.suggest(transaction_id)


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


@router.post("/{rule_id}/apply")
def apply_rule(service: RuleServiceDep, rule_id: UUID) -> RuleResult:
    """Give the category of a rule to the uncategorised transactions it matches."""
    return RuleResult(changed=service.apply_one(rule_id))
