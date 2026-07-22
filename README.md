# MSO Backend

FastAPI backend MVP для CMS МСО.

## Запуск

```bash
python -m uvicorn app.main:app --reload
```

После запуска:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs

## Локальный администратор

- email: `admin@mso.local`
- password: `admin12345`

В Swagger UI нажми `Authorize` и введи:

- username: `admin@mso.local`
- password: `admin12345`

## Что уже есть

- JWT-логин
- роли CMS
- назначение ролей на конкретный отряд
- пользователи CMS
- новости
- мероприятия
- отряды
- участники отрядов
- загрузка изображений для превью
- логи действий
- публичные эндпоинты для сайта
- CORS для локального сайта или другого клиента API
- SQLite-база `mso.db`

## Как работают права

- `headquarters` видит и редактирует все разделы CMS.
- `squad_commander` и `squad_staff` видят только те отряды, на которые им назначена роль.

Роль на отряд назначается через Swagger:

1. `POST /api/users` - создать пользователя.
2. `GET /api/roles` - найти id роли.
3. `POST /api/roles/assign` - назначить роль. Для ролей отряда нужно передать `squad_id`.

## Публичные эндпоинты для сайта

Эти URL работают без логина и отдают только опубликованный или активный контент:

- `GET /api/public/news`
- `GET /api/public/news/{slug}`
- `GET /api/public/events`
- `GET /api/public/events/{slug}`
- `GET /api/public/squads`
- `GET /api/public/squads/{squad_id}`
- `GET /api/public/squads/{squad_id}/members`

## Загрузка изображений

Для новостей и мероприятий можно загрузить preview-картинку:

- `POST /api/uploads/images`
- `POST /api/uploads/images/import`
- `GET /api/uploads/images/{media_id}`

Загрузка требует роль `headquarters`.
В ответе будет `url`, например `/api/uploads/images/1`.
Этот URL можно поставить в поле `preview_image` у новости или мероприятия.

Картинка сохраняется в таблицу `media_files`, не в папку.
Для ВК сначала нужна прямая ссылка на сам файл изображения, потом ее можно передать в `source_url` endpoint'а `/api/uploads/images/import`.

## Импорт картинок из ВК

Backend умеет брать картинки из постов группы ВК через VK API:

- `POST /api/vk/import-images`

Пример тела запроса:

```json
{
  "domain": "mso_msu",
  "count": 10,
  "offset": 0
}
```

Endpoint читает посты группы, находит фото во вложениях, берет самый большой размер картинки, скачивает файл и сохраняет его в таблицу `media_files`.

Для работы нужно добавить VK API token в `.env`:

```env
VK_ACCESS_TOKEN=твой_токен
VK_API_VERSION=5.199
```

Если такую же картинку уже импортировали, повторная запись не создается.

## Миграции базы

Alembic уже настроен. Для новой базы можно выполнить:

```bash
alembic upgrade head
```

Пока для удобства разработки приложение также само создает таблицы при запуске.

Перед реальным использованием нужно заменить `SECRET_KEY` и пароль администратора в `.env`.
