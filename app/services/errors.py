"""Exceções de domínio/serviço."""


class DomainError(Exception):
    pass


class DuplicateMembershipError(DomainError):
    pass


class ScanError(Exception):
    """Falha ao clonar/inspecionar um repositório."""
