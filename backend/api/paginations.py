from rest_framework.pagination import PageNumberPagination


class UserPagination(PageNumberPagination):
    """Пагинация для пользователей с параметром limit."""

    page_size = 6
    page_size_query_param = 'limit'
