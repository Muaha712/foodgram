from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils.deconstruct import deconstructible


@deconstructible
class ReservedUsernameValidator:
    """Запрещает использовать зарезервированные имена пользователей.

    Это полезно для случаев вроде username='me', когда этот никнейм нужен для
    специальных маршрутов API и не должен быть доступен обычным пользователям.
    """

    def __call__(self, value):
        if value in settings.RESERVED_USERNAMES:
            raise ValidationError(
                'Данное имя нельзя зарегистрировать.'
            )

    def __eq__(self, other):
        return isinstance(other, self.__class__)
