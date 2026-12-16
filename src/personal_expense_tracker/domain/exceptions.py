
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

class DuplicateUserError(BusinessRuleViolationError):
    """Користувач із такою електронною адресою вже існує."""

class DuplicateImportError(BusinessRuleViolationError):
    """Спроба повторно імпортувати ту саму банківську виписку."""

class AuthenticationError(DomainError):
    """Помилка автентифікації користувача."""