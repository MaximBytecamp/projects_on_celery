class TemporaryExternalError(Exception):
    pass


class BusinessRuleError(Exception):
    pass


class IdempotencyConflictError(Exception):
    pass
