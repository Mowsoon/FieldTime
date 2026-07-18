class DomainException(Exception):
    """Base exception for all domain-related errors."""

    pass


class ValidatedEventMutationError(DomainException):
    """Raised when a validated event is mutated."""

    pass
