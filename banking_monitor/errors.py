"""Typed errors for the Banking Transaction Monitor."""
class BankingError(Exception):
    code = "banking_error"
    status = 400
class ValidationError(BankingError):
    code = "validation_error"; status = 422
class NotFoundError(BankingError):
    code = "not_found"; status = 404
class ConflictError(BankingError):
    code = "conflict"; status = 409
class InsufficientFundsError(BankingError):
    code = "insufficient_funds"; status = 409
class AccountFrozenError(BankingError):
    code = "account_frozen"; status = 409
class LimitExceededError(BankingError):
    code = "limit_exceeded"; status = 409
class PermissionDeniedError(BankingError):
    code = "permission_denied"; status = 403
