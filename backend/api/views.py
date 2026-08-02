from django.shortcuts import get_object_or_404, redirect

from recipes.models import Recipe


def redirect_short_link(request, short_link):
    """Редиректит с короткой ссылки на страницу рецепта."""
    recipe = get_object_or_404(Recipe, short_link=short_link)
    return redirect(f'/recipes/{recipe.id}')
