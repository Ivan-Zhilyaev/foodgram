from django.contrib import admin

from recipes.models import (
    Favorite,
    Ingredient,
    Recipe,
    RecipeIngredient,
    RecipeTag,
    ShoppingCart,
    Subscription,
    Tag,
)


class RecipeIngredientInline(admin.TabularInline):
    """Вложенные ингредиенты на странице рецепта."""

    model = RecipeIngredient
    extra = 1
    min_num = 1


class RecipeTagInline(admin.TabularInline):
    """Вложенные теги на странице рецепта."""

    model = RecipeTag
    extra = 1
    min_num = 1


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Админ-зона тегов."""

    list_display = ('id', 'name', 'slug')
    search_fields = ('name',)


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    """Админ-зона ингредиентов."""

    list_display = ('id', 'name', 'measurement_unit')
    search_fields = ('name',)


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    """Админ-зона рецептов."""

    list_display = (
        'id',
        'name',
        'author',
        'cooking_time',
        'pub_date',
        'favorites_count',
    )
    list_filter = ('tags',)
    search_fields = ('name', 'author__username', 'author__email')
    inlines = (RecipeIngredientInline, RecipeTagInline)
    readonly_fields = ('favorites_count',)

    @admin.display(description='В избранном')
    def favorites_count(self, obj):
        """Количество добавлений рецепта в избранное."""
        return obj.favorites_relations.count()


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    """Админ-зона избранного."""

    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
    list_filter = ('user', 'recipe')


@admin.register(ShoppingCart)
class ShoppingCartAdmin(admin.ModelAdmin):
    """Админ-зона списка покупок."""

    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
    list_filter = ('user', 'recipe')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Админ-зона подписок."""

    list_display = ('id', 'user', 'author')
    search_fields = ('user__username', 'author__username')
    list_filter = ('user', 'author')
