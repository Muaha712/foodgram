# Foodgram

Социальная сеть для обмена рецептами. Пользователи могут создавать рецепты, делиться ими с другими пользователями, добавлять рецепты в избранное, подписываться на авторов и создавать списки покупок для быстрого приготовления выбранных блюд.

## Описание проекта

Foodgram — это полнофункциональное веб-приложение для обмена кулинарными рецептами. Платформа позволяет:

- Публиковать рецепты блюд с ингредиентами и инструкциями
- Просматривать рецепты других пользователей
- Добавлять рецепты в избранное
- Подписываться на авторов рецептов
- Создавать список покупок на основе выбранных рецептов
- Фильтровать рецепты по тегам

## Стек технологий

### Backend
- **Python 3.9+** — язык программирования
- **Django 5.2** — веб-фреймворк
- **Django REST Framework 3.18** — для создания REST API
- **PostgreSQL 13** — база данных
- **psycopg2** — адаптер PostgreSQL для Python
- **Pillow** — обработка изображений
- **python-dotenv** — управление переменными окружения
- **djoser & djangorestframework-simplejwt** — аутентификация и авторизация

### Frontend
- **React 17** — библиотека для построения пользовательского интерфейса
- **React Router** — маршрутизация
- **React Meta Tags** — управление метатегами

### Инфраструктура
- **Docker & Docker Compose** — контейнеризация
- **Nginx** — веб-сервер и reverse proxy
- **Gunicorn** — WSGI сервер для Django

## Запуск проекта локально

1. Перейти в корень проекта и заполнить переменные в `.env`:

POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_DB=
DB_HOST=
DB_PORT=
SECRET_KEY=
DEBUG=
ALLOWED_HOSTS=

2. Выполнить команду:
   ```bash
   docker compose up
   ```
3. Фронтенд доступен по адресу `http://localhost`, API-документация — `http://localhost/api/docs/`.

## Запуск в продакшене

1. Скопировать `.env` на сервер.
2. Выполнить:
   ```bash
   sudo docker compose -f docker-compose.production.yml up -d
   ```

Проект развернут по адресу: **https://krabfoodgram.myftp.org**

IP-адрес сервера: **158.160.154.160**

## Как наполнить БД данными

После запуска проекта база данных автоматически инициализируется при выполнении команды `docker compose up`. Миграции применяются автоматически.

### Загрузка тестовых данных

Вы можете загрузить тестовые данные (рецепты, ингредиенты, теги) одним из способов:

1. **Через Django shell** (локально):
   ```bash
   docker compose exec backend python manage.py shell
   ```
   Затем выполнить команды для создания объектов в БД.

2. **Через fixtures** (если доступны):
   ```bash
   docker compose exec backend python manage.py loaddata fixtures/initial_data.json
   ```

3. **Через административную панель Django**:
   - Перейдите на `http://localhost/admin/`
   - Войдите с учётными данными администратора
   - Добавьте теги, ингредиенты и рецепты вручную

### Создание суперпользователя (администратора)

```bash
docker compose exec backend python manage.py createsuperuser
```

## Как открыть документацию API

После запуска проекта интерактивная документация доступна по адресам:

- **Swagger UI**: `http://localhost/api/docs/` (или https://krabfoodgram.myftp.org/api/docs/ в продакшене)
- **ReDoc**: `http://localhost/api/schema/redoc/` 
- **OpenAPI JSON schema**: `http://localhost/api/schema/openapi.json`

Также в проекте доступна **Postman Collection** в папке `postman_collection/` для тестирования API через Postman.

## Пример запросов и ответов

### Получить список рецептов

**GET** `/api/recipes/`

Ответ:
```json
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "Борщ",
      "author": {
        "id": 1,
        "email": "user@example.com",
        "username": "username"
      },
      "image": "http://localhost/media/recipes/image.jpg",
      "text": "Традиционный украинский борщ",
      "ingredients": [
        {
          "id": 1,
          "name": "Свёкла",
          "measurement_unit": "шт"
        }
      ],
      "tags": [
        {
          "id": 1,
          "name": "Обед",
          "slug": "lunch"
        }
      ],
      "cooking_time": 30
    }
  ]
}
```

### Создать рецепт

**POST** `/api/recipes/`

Запрос:
```json
{
  "name": "Паста Карбонара",
  "text": "Итальянская паста",
  "image": "base64 или multipart/form-data",
  "ingredients": [
    {
      "id": 1,
      "amount": 400
    }
  ],
  "tags": [1, 2],
  "cooking_time": 20
}
```

### Добавить рецепт в избранное

**POST** `/api/recipes/{id}/favorite/`

Ответ:
```json
{
  "id": 1,
  "name": "Борщ",
  "image": "http://localhost/media/recipes/image.jpg",
  "cooking_time": 30
}
```

### Получить список ингредиентов

**GET** `/api/ingredients/`

Ответ:
```json
[
  {
    "id": 1,
    "name": "Свёкла",
    "measurement_unit": "шт"
  }
]
```

Полная документация доступна в интерактивной Swagger документации: `/api/docs/`

## Авторство

Проект разработан как учебный проект для демонстрации навыков разработки полнофункциональных веб-приложений на стеке Django + React + Docker.

**Автор**: Muaha712
