"""Erros de billing."""


class BillingError(Exception):
    pass


class InsufficientCredits(BillingError):
    pass
