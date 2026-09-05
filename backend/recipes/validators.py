from django.core.validators import FileExtensionValidator, RegexValidator


IMAGE_EXTENSION_VALIDATOR = FileExtensionValidator(
    allowed_extensions=['jpg', 'jpeg', 'png', 'gif']
)

TAG_SLUG_VALIDATOR = RegexValidator(
    regex=r'^[-a-zA-Z0-9_]+$',
    message=(
        'Slug должен содержать только буквы, цифры, дефис и подчёркивание.'
    ),
)


def validate_image(value):
    """Валидация загружаемого изображения.

    Проверяет формат (только jpg, jpeg, png, gif).
    """
    IMAGE_EXTENSION_VALIDATOR(value)
