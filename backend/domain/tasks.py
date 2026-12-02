from core.errors import DomainError
from domain.diagnosis import assess


def run(conn,kind,payload):
    if kind!="inspect-columns":
        raise DomainError(400,"Unsupported questionnaire job")
    return assess(conn,payload["code"])
