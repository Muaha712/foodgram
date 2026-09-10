from django.core.validators import FileExtensionValidator


IMAGE_EXTENSION_VALIDATOR = FileExtensionValidator(
    allowed_extensions=['jpg', 'jpeg', 'png', 'gif']
)


def validate_image(value):
    """Валидация загружаемого изображения.

    Проверяет формат (только jpg, jpeg, png, gif).
    """
    IMAGE_EXTENSION_VALIDATOR(value)
