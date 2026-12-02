from core.errors import DomainError
from domain import recheck
from domain.diagnosis import assess


def run(conn, kind, payload):
    if kind == "inspect-columns":
        return assess(conn, payload["code"])
    if kind == "recheck-columns":
        return recheck.rejudge(conn, payload["code"], payload["training_version"])
    raise DomainError(400, "Unsupported questionnaire job")
