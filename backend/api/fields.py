import base64
from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    """
    Поле для приёма картинки в формате base64.
    Декодирует строку вида 'data:image/png;base64,...' в файл.
    """

    def to_internal_value(self, data):
        if isinstance(data, str):
            if data.startswith('data:image'):
                format, imgstr = data.split(';base64,')
                ext = format.split('/')[-1]
                data = ContentFile(
                    base64.b64decode(imgstr),
                    name=f'temp.{ext}',
                )
            else:
                data = ContentFile(
                    base64.b64decode(data),
                    name='temp.png',
                )
        return super().to_internal_value(data)
