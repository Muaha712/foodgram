from rest_framework.pagination import (
    LimitOffsetPagination as BaseLimitOffsetPagination,
)

from .constants import PAGINATION_LIMIT


class LimitOffsetPagination(BaseLimitOffsetPagination):
    default_limit = PAGINATION_LIMIT
    limit_query_param = 'limit'
