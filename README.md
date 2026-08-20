# Foodgram

[![Foodgram CI/CD](https://github.com/Ivan-Zhilyaev/foodgram/actions/workflows/main.yml/badge.svg)](https://github.com/Ivan-Zhilyaev/foodgram/actions/workflows/main.yml)

## Описание проекта

Foodgram — это веб-приложение для публикации рецептов.

Пользователи могут создавать рецепты, добавлять чужие рецепты в избранное,
подписываться на авторов и формировать список покупок.

Проект состоит из:

- Backend — Django REST Framework API
- Frontend — React.js SPA приложение
- Gateway — Nginx для маршрутизации и раздачи статики
- База данных — PostgreSQL

## Стек технологий

### Backend

- Python 3.12
- Django 5.0.6
- Django REST Framework 3.15.1
- Djoser (аутентификация)
- PostgreSQL 13.10
- Gunicorn

### Frontend

- React
- Node.js 21.7.1

### Инфраструктура

- Docker / Docker Compose
- Nginx
- GitHub Actions (CI/CD)
- Docker Hub

## Как развернуть проект локально

### 1. Клонировать репозиторий

    git clone https://github.com/Ivan-Zhilyaev/foodgram.git
    cd foodgram

### 2. Создать виртуальное окружение

    python3 -m venv venv
    source venv/bin/activate

Для Windows:

    venv\Scripts\activate

### 3. Установить зависимости

    pip install -r backend/requirements.txt

### 4. Создать .env файл

Создайте файл .env в корне проекта со следующими переменными:

    POSTGRES_DB=foodgram
    POSTGRES_USER=foodgram_user
    POSTGRES_PASSWORD=your_password
    DB_NAME=foodgram
    DB_USER=foodgram_user
    DB_PASSWORD=your_password
    DB_HOST=db
    DB_PORT=5432
    SECRET_KEY=your_secret_key
    DEBUG=False
    DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
    DOCKERHUB_USERNAME=your_dockerhub_username

### 5. Запустить через Docker Compose

    docker compose up -d

### 6. Выполнить миграции, загрузить данные и собрать статику

    docker compose exec backend python manage.py migrate
    docker compose exec backend python manage.py load_ingredients
    docker compose exec backend python manage.py collectstatic --noinput
    docker compose exec backend cp -r /app/collected_static/. /backend_static/static/

### 7. Открыть приложение

- Frontend: http://localhost:7000
- Admin: http://localhost:7000/admin
- API: http://localhost:7000/api

## Как заполнить .env

Создайте файл .env в корне проекта со следующими переменными:

| Переменная | Описание | Пример |
|------------|----------|--------|
| POSTGRES_DB | Имя базы данных | foodgram |
| POSTGRES_USER | Пользователь PostgreSQL | foodgram_user |
| POSTGRES_PASSWORD | Пароль пользователя | your_password |
| DB_NAME | Имя базы для Django | foodgram |
| DB_USER | Пользователь БД для Django | foodgram_user |
| DB_PASSWORD | Пароль БД для Django | your_password |
| DB_HOST | Хост базы данных | db |
| DB_PORT | Порт базы данных | 5432 |
| SECRET_KEY | Секретный ключ Django | your_secret_key_here |
| DEBUG | Режим отладки | True или False |
| DJANGO_ALLOWED_HOSTS | Разрешенные хосты | localhost,127.0.0.1 |

## Деплой на сервер

Проект автоматически деплоится на сервер при пуше в ветку main с помощью
GitHub Actions.

### Требования к серверу

- Установленный Docker и Docker Compose
- Настроенный Nginx (с SSL)
- Папка ~/foodgram с .env файлом

### Процесс деплоя

1. Запуск тестов (backend + frontend)
2. Сборка и пуш образов на Docker Hub
3. Обновление контейнеров на сервере
4. Применение миграций
5. Загрузка ингредиентов
6. Сбор статики
7. Отправка уведомления в Telegram

### Ссылки

Проект доступен по адресу: [Foodgram](https://food-gram.ru)
Документация API: [API Docs](https://food-gram.ru/api/docs/) 

## Автор

**Иван Жиляев**

- GitHub: [@Ivan-Zhilyaev](https://github.com/Ivan-Zhilyaev)

## Лицензия

MIT License