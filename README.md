# Base CRUD

Тестовое API на FastAPI для работы с оргструктурой: подразделения образуют дерево, сотрудники привязаны к подразделениям.

## Что внутри

- FastAPI
- SQLAlchemy 2.x
- Alembic
- PostgreSQL 16
- Docker Compose
- pytest

## Что умеет API

- создать подразделение
- создать сотрудника в подразделении
- получить подразделение вместе с сотрудниками и частью дерева
- переименовать подразделение или перенести его в другое место дерева
- удалить подразделение каскадно или удалить его с переносом сотрудников

Подробности по эндпоинтам лежат в [DOC/api.md](DOC/api.md).

## Быстрый старт

Нужен только Docker Desktop / Docker Engine с compose-plugin.

```bash
docker compose up --build
```

После старта будет доступно:

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI: `http://localhost:8000/openapi.json`

Что делает контейнер при старте:

1. ждет PostgreSQL
2. выполняет `alembic upgrade head`
3. поднимает Uvicorn

По умолчанию PostgreSQL наружу не публикуется. Достаточно порта `8000`.

## Остановить проект

```bash
docker compose down
```

Если нужно удалить еще и volume с базой:

```bash
docker compose down -v
```

## Запуск тестов

Основной путь проверки такой же, как и запуск сервиса, через Docker:

```bash
docker compose run --rm app pytest
```

Если нужна локальная dev-среда:

```bash
uv sync --extra dev
uv run ruff check .
uv run pytest
uv run pyright
```

## Структура проекта

- `app/api/` - роуты FastAPI
- `app/services/` - бизнес-логика
- `app/repositories/` - запросы к БД
- `app/models/` - SQLAlchemy модели
- `app/schemas/` - pydantic-схемы запросов и ответов
- `alembic/` - миграции
- `tests/` - API и migration tests
- `DOC/` - нормальная проектная документация

## Документация

- [DOC/overview.md](DOC/overview.md) - как устроен проект
- [DOC/api.md](DOC/api.md) - эндпоинты, правила и примеры
- [DOC/dev-notes.md](DOC/dev-notes.md) - миграции, compose и заметки по разработке
