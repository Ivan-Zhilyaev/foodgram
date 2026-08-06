from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from djoser.views import UserViewSet as DjoserUserViewSet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response

from users.models import User
from users.serializers import (
    SetAvatarSerializer,
    SubscribeSerializer,
    UserWithRecipesSerializer,
)


class UserPagination(PageNumberPagination):
    """Пагинация для пользователей с параметром limit."""

    page_size = 6
    page_size_query_param = 'limit'
    max_page_size = 100


class UserViewSet(DjoserUserViewSet):
    """Вьюсет пользователей: профиль, аватар, подписки."""

    queryset = User.objects.all()
    pagination_class = UserPagination
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        """Определяет права доступа в зависимости от action."""
        if self.action in ('list', 'retrieve', 'create'):
            return [AllowAny()]
        if self.action in ('subscriptions', 'me'):
            return [IsAuthenticated()]
        return super().get_permissions()

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated],
    )
    def subscriptions(self, request):
        """Возвращает подписки текущего пользователя."""
        user = request.user
        authors = User.objects.filter(subscribers__user=user)
        page = self.paginate_queryset(authors)
        if page is not None:
            serializer = UserWithRecipesSerializer(
                page,
                many=True,
                context={'request': request}
            )
            return self.get_paginated_response(serializer.data)
        serializer = UserWithRecipesSerializer(
            authors,
            many=True,
            context={'request': request}
        )
        return Response(serializer.data)

    @action(
        detail=False,
        methods=['put', 'delete'],
        url_path='me/avatar',
        permission_classes=[IsAuthenticated],
    )
    def avatar(self, request):
        """Добавляет или удаляет аватар текущего пользователя."""
        if request.method == 'DELETE':
            user = request.user
            user.avatar.delete(save=True)
            return Response(status=status.HTTP_204_NO_CONTENT)
        user = request.user
        serializer = SetAvatarSerializer(
            user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'avatar': request.build_absolute_uri(user.avatar.url)}
        )

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated],
    )
    def subscribe(self, request, id=None):
        """Подписывает или отписывает от автора."""
        author = get_object_or_404(User, pk=id)
        if request.method == 'DELETE':
            subscription = request.user.subscriptions.filter(
                author=author
            )
            if not subscription.exists():
                return Response(
                    {'detail': 'Вы не подписаны на этого пользователя.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            subscription.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        serializer = SubscribeSerializer(
            data={},
            context={'request': request, 'author': author}
        )
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except IntegrityError:
            return Response(
                {'detail': 'Вы уже подписаны на этого пользователя.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer_response = UserWithRecipesSerializer(
            author,
            context={'request': request}
        )
        return Response(
            serializer_response.data,
            status=status.HTTP_201_CREATED
        )
