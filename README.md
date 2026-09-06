# Foodgram

## Запуск проекта локально

1. Перейти в корень проекта и скопировать `.env.example` в `.env` (заполнить переменные).
2. Выполнить команду:
   ```bash
   docker compose up
   ```
3. Фронтенд доступен по адресу `http://localhost`, API-документация — `http://localhost/api/docs/`.

## Запуск в продакшене

1. Скопировать `.env.example` в `.env` на сервере.
2. Выполнить:
   ```bash
   sudo docker compose -f docker-compose.production.yml up -d
   ```

Проект развернут по адресу: **https://krabfoodgram.myftp.org**

IP-адрес сервера: **158.160.154.160**
