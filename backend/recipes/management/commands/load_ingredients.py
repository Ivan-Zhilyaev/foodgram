import json

from django.core.management.base import BaseCommand

from recipes.models import Ingredient


class Command(BaseCommand):
    """Загружает ингредиенты из JSON-файла в базу данных."""

    help = 'Загрузка ингредиентов из data/ingredients.json'

    def handle(self, *args, **options):
        with open(
            'data/ingredients.json', encoding='utf-8'
        ) as file:
            ingredients_data = json.load(file)
        ingredients_objects = []
        for item in ingredients_data:
            ingredients_objects.append(
                Ingredient(
                    name=item['name'],
                    measurement_unit=item['measurement_unit']
                )
            )
        Ingredient.objects.bulk_create(
            ingredients_objects,
            ignore_conflicts=True
        )
        self.stdout.write(
            self.style.SUCCESS(
                f'Загружено {len(ingredients_objects)} ингредиентов.'
            )
        )
