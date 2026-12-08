"""Exceções de domínio/serviço."""


class DomainError(Exception):
    pass


class DuplicateMembershipError(DomainError):
    pass