from django.core.management.base import BaseCommand

from recipes.models import Tag


TAGS_DATA = [
    {'name': 'Завтрак', 'slug': 'breakfast'},
    {'name': 'Обед', 'slug': 'lunch'},
    {'name': 'Ужин', 'slug': 'dinner'},
]


class Command(BaseCommand):
    help = 'Создаёт стандартные теги'

    def handle(self, *args, **options):
        created = 0
        for tag_data in TAGS_DATA:
            tag, is_created = Tag.objects.get_or_create(
                name=tag_data['name'],
                defaults={'slug': tag_data['slug']},
            )
            if is_created:
                created += 1

        self.stdout.write(
            self.style.SUCCESS(f'Создано {created} тегов')
        )
