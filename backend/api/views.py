from django.db.models import Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django_filters.rest_framework import DjangoFilterBackend
from djoser.views import UserViewSet as DjoserUserViewSet
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
import shortuuid

from api.filters import RecipeFilter
from api.paginations import UserPagination
from api.permissions import IsAuthorOrReadOnly
from api.serializers import (
    IngredientSerializer,
    RecipeMinifiedSerializer,
    RecipeSerializer,
    SetAvatarSerializer,
    SubscribeSerializer,
    TagSerializer,
    UserWithRecipesSerializer,
)
from recipes.models import Ingredient, Recipe, RecipeIngredient, Tag
from users.models import User


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет для тегов (только чтение)."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет для ингредиентов (только чтение) с поиском."""

    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        """Фильтрует ингредиенты по началу названия."""
        queryset = Ingredient.objects.all()
        name = self.request.query_params.get('name')
        if name:
            queryset = queryset.filter(name__istartswith=name)
        return queryset


class RecipeViewSet(viewsets.ModelViewSet):
    """Вьюсет для рецептов с фильтрацией."""

    queryset = Recipe.objects.all()
    serializer_class = RecipeSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    pagination_class = UserPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = RecipeFilter

    def perform_create(self, serializer):
        """При создании рецепта подставляет автора."""
        serializer.save(author=self.request.user)

    @action(
        detail=True,
        methods=['get'],
        url_path='get-link',
    )
    def get_link(self, request, pk=None):
        """Возвращает короткую ссылку на рецепт."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if not recipe.short_link:
            recipe.short_link = shortuuid.uuid()[:7]
            recipe.save(update_fields=['short_link'])
        short_link = request.build_absolute_uri(
            reverse('short-link', args=[recipe.short_link])
        )
        return Response({'short-link': short_link})

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated],
    )
    def favorite(self, request, pk=None):
        """Добавляет или удаляет рецепт из избранного."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.method == 'DELETE':
            return self._delete_relation(
                recipe.favorites_relations,
                request.user,
                'Рецепт не в избранном.',
            )
        return self._create_relation(
            recipe.favorites_relations,
            request.user,
            recipe,
            request,
            'Рецепт уже в избранном.',
        )

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated],
    )
    def shopping_cart(self, request, pk=None):
        """Добавляет или удаляет рецепт из списка покупок."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.method == 'DELETE':
            return self._delete_relation(
                recipe.shoppingcarts_relations,
                request.user,
                'Рецепт не в списке покупок.',
            )
        return self._create_relation(
            recipe.shoppingcarts_relations,
            request.user,
            recipe,
            request,
            'Рецепт уже в списке покупок.',
        )

    def _delete_relation(self, related_manager, user, error_message):
        """Удаляет связь пользователя с рецептом."""
        deleted_count, _ = related_manager.filter(user=user).delete()
        if deleted_count == 0:
            return Response(
                {'detail': error_message},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _create_relation(
        self, related_manager, user, recipe, request, error_message
    ):
        """Создает связь пользователя с рецептом."""
        if related_manager.filter(user=user).exists():
            return Response(
                {'detail': error_message},
                status=status.HTTP_400_BAD_REQUEST,
            )
        related_manager.create(user=user)
        serializer = RecipeMinifiedSerializer(
            recipe,
            context={'request': request},
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated],
    )
    def download_shopping_cart(self, request):
        """Скачивает список покупок в текстовом файле."""
        ingredients_summary = self._get_ingredients_summary(request.user)
        content = self._format_shopping_list(ingredients_summary)
        return self._create_file_response(content)

    def _get_ingredients_summary(self, user):
        """Получает суммарный список ингредиентов."""
        ingredients = (
            RecipeIngredient.objects.filter(
                recipe__shoppingcarts_relations__user=user
            )
            .values(
                'ingredient__name',
                'ingredient__measurement_unit',
            )
            .annotate(total_amount=Sum('amount'))
            .order_by('ingredient__name')
        )
        return ingredients

    def _format_shopping_list(self, ingredients):
        """Форматирует список покупок в текст."""
        content_lines = []
        for item in ingredients:
            name = item['ingredient__name']
            unit = item['ingredient__measurement_unit']
            amount = item['total_amount']
            content_lines.append(f'{name} ({unit}) — {amount}')
        return '\n'.join(content_lines)

    def _create_file_response(self, content):
        """Создает файл для скачивания."""
        response = FileResponse(
            content,
            content_type='text/plain',
        )
        response['Content-Disposition'] = (
            'attachment; filename="shopping_list.txt"'
        )
        return response


class UserViewSet(DjoserUserViewSet):
    """Вьюсет пользователей: профиль, аватар, подписки."""

    queryset = User.objects.all()
    pagination_class = UserPagination
    permission_classes = [AllowAny]

    def get_permissions(self):
        """Определяет права доступа в зависимости от action."""
        if self.action == 'me':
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
                context={'request': request},
            )
            return self.get_paginated_response(serializer.data)
        serializer = UserWithRecipesSerializer(
            authors,
            many=True,
            context={'request': request},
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
            if user.avatar:
                user.avatar.delete(save=True)
            return Response(status=status.HTTP_204_NO_CONTENT)
        user = request.user
        serializer = SetAvatarSerializer(
            user,
            data=request.data,
            partial=True,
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
            deleted_count, _ = request.user.subscriptions.filter(
                author=author
            ).delete()
            if deleted_count == 0:
                return Response(
                    {'detail': 'Вы не подписаны на этого пользователя.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = SubscribeSerializer(
            data={
                'user': request.user.id,
                'author': author.id,
            },
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        serializer_response = UserWithRecipesSerializer(
            author,
            context={'request': request},
        )
        return Response(
            serializer_response.data,
            status=status.HTTP_201_CREATED,
        )


def redirect_short_link(request, short_link):
    """Редиректит с короткой ссылки на страницу рецепта."""
    recipe = get_object_or_404(Recipe, short_link=short_link)
    return redirect(f'/recipes/{recipe.id}')
