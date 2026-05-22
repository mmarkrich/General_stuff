"""Role-based access control — the permission matrix from the spec.

Capabilities are checked by name. Routers call `require(user, "capability")`
or the FastAPI dependency `requires("capability")`.
"""

from fastapi import Depends, HTTPException, status

from .enums import RoleType
from .models import User
from .security import get_current_user

R = RoleType

# capability -> set of roles allowed
PERMISSIONS: dict[str, set[RoleType]] = {
    "events.create": {R.ADMIN, R.ECM},
    "events.edit": {R.ADMIN, R.ECM},
    "users.manage": {R.ADMIN},
    "documents.upload_rfp": {R.ADMIN, R.ECM},
    "documents.download_rfp": {R.ADMIN, R.ECM, R.BUYER_REP, R.PROPOSER, R.IO, R.IE},
    "documents.upload_bid": {R.PROPOSER},
    # Viewing bid submittals is *also* time-gated by sealed_bid.py; this is the
    # role layer only.
    "documents.view_bids": {R.ADMIN, R.ECM, R.BUYER_REP, R.PROPOSER, R.IO, R.IE},
    "proposers.approve": {R.ADMIN, R.ECM},
    "messages.send": {R.ADMIN, R.ECM, R.BUYER_REP, R.PROPOSER, R.IO, R.IE},
    "messages.view_all": {R.ADMIN, R.ECM, R.BUYER_REP, R.IO, R.IE},
    "audit.view": {R.ADMIN, R.ECM, R.IO},
    "audit.export": {R.ADMIN, R.IO},
    "bafo.create": {R.ADMIN, R.ECM},
    "schedule.view": {R.ADMIN, R.ECM, R.BUYER_REP, R.PROPOSER, R.IO, R.IE},
    "schedule.manage": {R.ADMIN, R.ECM},
}


def can(user: User, capability: str) -> bool:
    allowed = PERMISSIONS.get(capability)
    if allowed is None:
        raise KeyError(f"Unknown capability: {capability}")
    return user.role_type in allowed


def require(user: User, capability: str) -> None:
    if not can(user, capability):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Role {user.role_type.value} lacks permission: {capability}",
        )


def requires(capability: str):
    def _dep(user: User = Depends(get_current_user)) -> User:
        require(user, capability)
        return user

    return _dep
