from rest_framework.pagination import PageNumberPagination

from core.constants import PAGE_SIZE, PAGE_SIZE_QUERY_PARAM


class UserPagination(PageNumberPagination):
    """Пагинация для пользователей с параметром limit."""

    page_size = PAGE_SIZE
    page_size_query_param = PAGE_SIZE_QUERY_PARAM
