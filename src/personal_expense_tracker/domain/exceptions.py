
class DomainError(Exception):
    """Базовий виняток доменного шару."""


class EntityNotFoundError(DomainError):
    """Запитану доменну сутність не знайдено."""


class BusinessRuleViolationError(DomainError):
    """Порушено бізнес-правило предметної області."""


class DomainValidationError(BusinessRuleViolationError):
    """Дані доменної сутності не пройшли перевірку."""


class AccessDeniedError(DomainError):
    """Користувач не має необхідних прав доступу."""


class DuplicateTransactionError(BusinessRuleViolationError):
    """Фінансова операція вже існує."""
