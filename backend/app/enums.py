import enum


class RoleType(str, enum.Enum):
    ADMIN = "ADMIN"
    ECM = "ECM"
    BUYER_REP = "BUYER_REP"
    PROPOSER = "PROPOSER"
    IO = "IO"  # Independent Observer
    IE = "IE"  # Independent Engineer


# Roles that sit on the HECO / buyer side of the sealed wall.
BUYER_SIDE_ROLES = {RoleType.ADMIN, RoleType.ECM, RoleType.BUYER_REP, RoleType.IO, RoleType.IE}


class UserStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    PENDING = "PENDING"
    SUSPENDED = "SUSPENDED"


class CompanyType(str, enum.Enum):
    BUYER = "BUYER"
    PROPOSER = "PROPOSER"
    OBSERVER = "OBSERVER"
    ENGINEER = "ENGINEER"


class BidFormat(str, enum.Enum):
    SEALED_BID = "SEALED_BID"


class EventStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PENDING = "PENDING"
    PRE_BID = "PRE_BID"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    POST_BID = "POST_BID"
    BAFO = "BAFO"
    COMPLETED = "COMPLETED"
    CANCELED = "CANCELED"


class Island(str, enum.Enum):
    OAHU = "OAHU"
    MAUI = "MAUI"
    MOLOKAI = "MOLOKAI"
    LANAI = "LANAI"
    HAWAII_ISLAND = "HAWAII_ISLAND"


class ParticipantRole(str, enum.Enum):
    ECM_LEAD = "ECM_LEAD"
    ECM_SUPPORT = "ECM_SUPPORT"
    BUYER_REP = "BUYER_REP"
    PROPOSER_PRIMARY = "PROPOSER_PRIMARY"
    PROPOSER_MEMBER = "PROPOSER_MEMBER"
    INDEPENDENT_OBSERVER = "INDEPENDENT_OBSERVER"
    INDEPENDENT_ENGINEER = "INDEPENDENT_ENGINEER"


class ApprovalStatus(str, enum.Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    NOT_APPROVED = "NOT_APPROVED"


class BidIntention(str, enum.Enum):
    BIDDING = "BIDDING"
    TENTATIVE = "TENTATIVE"
    DECLINED = "DECLINED"


class DocumentCategory(str, enum.Enum):
    RFP_PACKAGE = "RFP_PACKAGE"
    PRE_BID = "PRE_BID"
    BID_SUBMITTAL = "BID_SUBMITTAL"
    POST_BID = "POST_BID"
    BAFO_SUBMITTAL = "BAFO_SUBMITTAL"
    BUYER_COLLABORATION = "BUYER_COLLABORATION"


class Phase(str, enum.Enum):
    PRE_BID = "PRE_BID"
    BID = "BID"
    POST_BID = "POST_BID"
    BAFO = "BAFO"


class ActivityAction(str, enum.Enum):
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    EVENT_CREATED = "EVENT_CREATED"
    EVENT_OPENED = "EVENT_OPENED"
    EVENT_CLOSED = "EVENT_CLOSED"
    DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED"
    DOCUMENT_DOWNLOADED = "DOCUMENT_DOWNLOADED"
    DOCUMENT_DELETED = "DOCUMENT_DELETED"
    SUPPLIER_APPROVED = "SUPPLIER_APPROVED"
    SUPPLIER_INVITED = "SUPPLIER_INVITED"
    MESSAGE_SENT = "MESSAGE_SENT"
    BAFO_CREATED = "BAFO_CREATED"
    SETTINGS_CHANGED = "SETTINGS_CHANGED"
    USER_CREATED = "USER_CREATED"
    ACCESS_GRANTED = "ACCESS_GRANTED"
    ACCESS_REVOKED = "ACCESS_REVOKED"
    # Sealed-bid integrity signal — emitted when a buyer-side role attempts to
    # reach BID_SUBMITTAL content before the close deadline.
    ACCESS_DENIED_SEALED_BID = "ACCESS_DENIED_SEALED_BID"


class MessageRecipientType(str, enum.Enum):
    ALL_PROPOSERS = "ALL_PROPOSERS"
    SPECIFIC_TEAM = "SPECIFIC_TEAM"
    BUYER_TEAM = "BUYER_TEAM"
    INDIVIDUAL = "INDIVIDUAL"


class ScheduledActivityStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELED = "CANCELED"
