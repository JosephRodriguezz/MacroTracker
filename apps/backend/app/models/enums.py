from enum import StrEnum


class SourceType(StrEnum):
    VERIFIED_OFFICIAL = "verified_official"
    SCRAPED_OFFICIAL = "scraped_official"
    ESTIMATED = "estimated"
    USER_SUBMITTED = "user_submitted"
    UNKNOWN = "unknown"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_CHANGES = "needs_changes"


class ScrapeJobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class UserReportStatus(StrEnum):
    OPEN = "open"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class AdminActionType(StrEnum):
    EDIT = "edit"
    APPROVE = "approve"
    REJECT = "reject"
