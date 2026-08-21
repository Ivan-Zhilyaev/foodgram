from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from djoser.views import UserViewSet as DjoserUserViewSet
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
import shortuuid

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
from recipes.models import Ingredient, Recipe, Tag
from users.models import User


class UserPagination(PageNumberPagination):
    """Пагинация для пользователей с параметром limit."""

    page_size = 6
    page_size_query_param = 'limit'
    max_page_size = 100


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет для тегов (только чтение)."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет для ингредиентов (только чтение) с поиском."""

    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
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
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = UserPagination

    def get_permissions(self):
        """Создавать может авторизованный, редактировать — автор."""
        if self.action == 'create':
            self.permission_classes = [IsAuthenticated]
        elif self.action in ('update', 'partial_update', 'destroy'):
            self.permission_classes = [
                IsAuthenticated,
                IsAuthorOrReadOnly,
            ]
        return super().get_permissions()

    def get_queryset(self):
        """Фильтрует рецепты по тегам, автору, избранному, покупкам."""
        queryset = Recipe.objects.all()
        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__slug__in=tags).distinct()
        author = self.request.query_params.get('author')
        if author:
            queryset = queryset.filter(author__id=author)
        is_favorited = self.request.query_params.get('is_favorited')
        if is_favorited == '1' and self.request.user.is_authenticated:
            queryset = queryset.filter(favorites__user=self.request.user)
        is_in_shopping_cart = self.request.query_params.get(
            'is_in_shopping_cart'
        )
        if (is_in_shopping_cart == '1'
                and self.request.user.is_authenticated):
            queryset = queryset.filter(
                shopping_cart__user=self.request.user
            )
        return queryset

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
            f'/s/{recipe.short_link}'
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
            favorite = recipe.favorites.filter(user=request.user)
            if not favorite.exists():
                return Response(
                    {'detail': 'Рецепт не в избранном.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            favorite.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        if recipe.favorites.filter(user=request.user).exists():
            return Response(
                {'detail': 'Рецепт уже в избранном.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        recipe.favorites.create(user=request.user)
        serializer = RecipeMinifiedSerializer(
            recipe,
            context={'request': request}
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated],
    )
    def shopping_cart(self, request, pk=None):
        """Добавляет или удаляет рецепт из списка покупок."""
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.method == 'DELETE':
            cart_item = recipe.shopping_cart.filter(user=request.user)
            if not cart_item.exists():
                return Response(
                    {'detail': 'Рецепт не в списке покупок.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            cart_item.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        if recipe.shopping_cart.filter(user=request.user).exists():
            return Response(
                {'detail': 'Рецепт уже в списке покупок.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        recipe.shopping_cart.create(user=request.user)
        serializer = RecipeMinifiedSerializer(
            recipe,
            context={'request': request}
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated],
    )
    def download_shopping_cart(self, request):
        """Скачивает список покупок в текстовом файле."""
        shopping_cart = request.user.shopping_cart.all()
        recipes = Recipe.objects.filter(shopping_cart__in=shopping_cart)
        ingredients_summary = {}
        for recipe in recipes:
            for recipe_ingredient in recipe.recipe_ingredients.all():
                name = recipe_ingredient.ingredient.name
                unit = recipe_ingredient.ingredient.measurement_unit
                amount = recipe_ingredient.amount
                key = (name, unit)
                if key in ingredients_summary:
                    ingredients_summary[key] += amount
                else:
                    ingredients_summary[key] = amount
        content_lines = []
        for (name, unit), total_amount in ingredients_summary.items():
            content_lines.append(f'{name} ({unit}) — {total_amount}')
        content = '\n'.join(content_lines)
        response = Response(content, content_type='text/plain')
        filename = 'shopping_list.txt'
        response['Content-Disposition'] = (
            f'attachment; filename={filename}'
        )
        return response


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


def redirect_short_link(request, short_link):
    """Редиректит с короткой ссылки на страницу рецепта."""
    recipe = get_object_or_404(Recipe, short_link=short_link)
    return redirect(f'/recipes/{recipe.id}')
