"""FastAPI dependency resolvers for ReviewService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.reviews.service import ReviewService


def get_review_service(request: Request) -> ReviewService:
    service: ReviewService | None = getattr(request.app.state, "review_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
