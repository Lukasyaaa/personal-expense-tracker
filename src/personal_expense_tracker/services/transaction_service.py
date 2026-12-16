
from collections.abc import Iterable

from personal_expense_tracker.domain.exceptions import (
    BusinessRuleViolationError,
    DuplicateTransactionError,
)
from personal_expense_tracker.domain.models import Category, Transaction


def validate_transaction_category(
    transaction: Transaction,
    category: Category,
) -> None:
    """Перевіряє сумісність категорії з фінансовою операцією."""
    if transaction.wallet_id != category.wallet_id:
        raise BusinessRuleViolationError(
            "Категорія та операція мають належати одному гаманцю."
        )

    if transaction.type != category.type:
        raise BusinessRuleViolationError(
            "Тип категорії має відповідати типу фінансової операції."
        )


def is_duplicate_transaction(
    transaction: Transaction,
    existing_transactions: Iterable[Transaction],
) -> bool:
    """Перевіряє наявність дубліката фінансової операції."""
    for existing in existing_transactions:
        if existing.wallet_id != transaction.wallet_id:
            continue

        if (
            transaction.deduplication_key
            and existing.deduplication_key
            and transaction.deduplication_key == existing.deduplication_key
        ):
            return True

        if (
            transaction.external_id
            and existing.external_id
            and transaction.external_id == existing.external_id
        ):
            return True

    return False


def ensure_transaction_is_unique(
    transaction: Transaction,
    existing_transactions: Iterable[Transaction],
) -> None:
    """Забороняє створення повторної фінансової операції."""
    if is_duplicate_transaction(transaction, existing_transactions):
        raise DuplicateTransactionError(
            "Фінансова операція з такими ідентифікаторами вже існує."
        )
