import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.conf import settings

from recipes.models import Ingredient


class Command(BaseCommand):
    help = 'Загружает ингредиенты из CSV-файла'

    def handle(self, *args, **options):
        csv_path = Path(settings.BASE_DIR).parent / 'data' / 'ingredients.csv'

        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            ingredients = []
            for row in reader:
                if len(row) != 2:
                    continue
                name, measurement_unit = row
                ingredients.append(Ingredient(
                    name=name.strip(),
                    measurement_unit=measurement_unit.strip(),
                ))

            created = Ingredient.objects.bulk_create(
                ingredients, ignore_conflicts=True
            )
            self.stdout.write(
                self.style.SUCCESS(f'Создано {len(created)} ингредиентов')
            )
