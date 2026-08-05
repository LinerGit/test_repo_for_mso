# Описание реализованного backend-функционала

Этот файл описывает, что было реализовано в backend-проекте, какие сущности появились, за что они отвечают и как всё работает вместе.

## Общая архитектура

Проект работает как backend API для CMS.

Основные части:

- FastAPI принимает HTTP-запросы и отдаёт JSON-ответы.
- Pydantic-схемы в `app/schemas.py` проверяют входные данные и описывают ответы API.
- SQLAlchemy-модели в `app/models.py` описывают таблицы PostgreSQL.
- PostgreSQL хранит основные данные: задачи, участников, уведомления, статьи, аналитику и т.д.
- MinIO хранит файлы: фотографии галерей и вложения к задачам.
- В PostgreSQL для файлов хранится не сам файл, а его метаданные: `media_id`, имя объекта в MinIO, исходное имя файла, MIME-тип, размер и связь с задачей или галереей.

В проекте пока нет отдельных таблиц `users`, `units`, `events`, поэтому пользователь, отряд и мероприятие хранятся как UUID-поля:

- `user_id`
- `unit_id`
- `event_id`

Это позволяет уже сейчас связывать данные между модулями, а позже подключить полноценные таблицы пользователей, отрядов и мероприятий.

## Основные файлы

### `app/models.py`

Файл с SQLAlchemy-моделями. Здесь описаны таблицы базы данных, enum-статусы, связи, индексы и уникальные ограничения.

Например:

- `Task` описывает таблицу `tasks`
- `TaskAssignee` описывает таблицу `task_assignees`
- `EventParticipant` описывает таблицу `event_participants`
- `Notification` описывает таблицу `notifications`

### `app/schemas.py`

Файл с Pydantic-схемами. Эти схемы используются FastAPI для:

- проверки тела запроса;
- формирования ответа;
- генерации Swagger-документации на `/docs`.

Обычно для сущности есть несколько схем:

- `Create` - данные для создания;
- `Update` - данные для обновления;
- `Response` - формат ответа;
- `ListResponse` - формат списка.

### `app/main.py`

Файл с FastAPI-приложением и API-ручками.

Здесь описано:

- создание сущностей;
- получение списков;
- фильтрация;
- обновление статусов;
- загрузка файлов в MinIO;
- сборка вложенных ответов, например задача со списком исполнителей, чек-листом и комментариями.

## Членство пользователей в отрядах

Реализовано через таблицу `unit_memberships`.

Она хранит связь пользователя с отрядом:

- `unit_id` - ID отряда;
- `user_id` - ID пользователя;
- `status` - статус членства;
- `created_at`, `updated_at` - даты создания и обновления.

Статусы:

- `pending` - заявка или ожидание;
- `active` - активное членство;
- `rejected` - отклонено;
- `left` - пользователь вышел;
- `removed` - пользователя удалили.

Есть уникальное ограничение `unit_id + user_id`, чтобы один пользователь не мог иметь две записи членства в одном и том же отряде.

Основные API:

- `POST /api/v1/units/{unit_id}/memberships` - добавить пользователя в отряд;
- `GET /api/v1/units/{unit_id}/memberships` - получить участников отряда;
- `GET /api/v1/users/{user_id}/memberships` - получить членства пользователя;
- `GET /api/v1/unit-memberships/{membership_id}` - получить одну запись;
- `PATCH /api/v1/unit-memberships/{membership_id}` - изменить статус.

## Мероприятия: участники и ответы

Для мероприятий добавлены две отдельные сущности.

### Участники мероприятий

Таблица `event_participants` хранит пользователей, которые участвуют в мероприятии.

Поля:

- `event_id` - ID мероприятия;
- `user_id` - ID пользователя;
- `status` - статус участника;
- `registered_by_user_id` - кто добавил участника;
- `note` - заметка;
- `created_at`, `updated_at`.

Статусы:

- `registered` - зарегистрирован;
- `confirmed` - подтверждён;
- `attended` - пришёл;
- `canceled` - отменил участие;
- `no_show` - не пришёл.

API:

- `POST /api/v1/events/{event_id}/participants`
- `GET /api/v1/events/{event_id}/participants`
- `GET /api/v1/users/{user_id}/event-participations`
- `GET /api/v1/event-participants/{participant_id}`
- `PATCH /api/v1/event-participants/{participant_id}`

### Ответы на мероприятия

Таблица `event_responses` хранит ответ пользователя на мероприятие.

Поля:

- `event_id`;
- `user_id`;
- `response`;
- `comment`;
- `responded_at`;
- `updated_at`.

Ответы:

- `going` - пойдёт;
- `maybe` - возможно пойдёт;
- `not_going` - не пойдёт.

API:

- `POST /api/v1/events/{event_id}/responses`
- `GET /api/v1/events/{event_id}/responses`
- `GET /api/v1/users/{user_id}/event-responses`
- `GET /api/v1/event-responses/{response_id}`
- `PATCH /api/v1/event-responses/{response_id}`

Для участников и ответов есть уникальность `event_id + user_id`, чтобы пользователь не дублировался в одном мероприятии.

## Задачи

Задачи реализованы как центральная рабочая сущность.

Основная таблица: `tasks`.

Поля:

- `title` - название;
- `description` - описание;
- `unit_id` - отряд;
- `direction_id` - направление;
- `event_id` - мероприятие;
- `status` - статус;
- `priority` - приоритет;
- `created_by_user_id` - автор;
- `due_at` - дедлайн;
- `created_at`, `updated_at`.

Статусы задач:

- `todo`;
- `in_progress`;
- `review`;
- `done`;
- `canceled`.

Приоритеты:

- `low`;
- `normal`;
- `high`;
- `urgent`.

API:

- `POST /api/v1/tasks` - создать задачу;
- `GET /api/v1/tasks` - список задач с фильтрами;
- `GET /api/v1/tasks/{task_id}` - получить задачу со связанными данными;
- `PATCH /api/v1/tasks/{task_id}` - обновить задачу.

При создании задачи автоматически создаётся первая запись в истории статусов.

Если при обновлении меняется `status`, backend автоматически добавляет новую запись в `task_status_history`.

## Исполнители задач

Таблица: `task_assignees`.

Она хранит пользователей, назначенных исполнителями задачи.

Поля:

- `task_id`;
- `user_id`;
- `assigned_by_user_id`;
- `created_at`.

Есть уникальность `task_id + user_id`, чтобы один исполнитель не назначался на одну задачу дважды.

API:

- `POST /api/v1/tasks/{task_id}/assignees`
- `GET /api/v1/tasks/{task_id}/assignees`
- `DELETE /api/v1/task-assignees/{assignee_id}`

## Наблюдатели задач

Таблица: `task_watchers`.

Она хранит пользователей, которые наблюдают за задачей.

Поля:

- `task_id`;
- `user_id`;
- `created_at`.

Есть уникальность `task_id + user_id`.

API:

- `POST /api/v1/tasks/{task_id}/watchers`
- `GET /api/v1/tasks/{task_id}/watchers`
- `DELETE /api/v1/task-watchers/{watcher_id}`

## Зависимости между задачами

Таблица: `task_dependencies`.

Она хранит связь между задачами, когда одна задача зависит от другой.

Поля:

- `task_id` - текущая задача;
- `depends_on_task_id` - задача, от которой зависит текущая;
- `dependency_type`;
- `created_at`.

Типы зависимости:

- `blocks`;
- `relates_to`.

Backend запрещает задаче зависеть от самой себя.

API:

- `POST /api/v1/tasks/{task_id}/dependencies`
- `GET /api/v1/tasks/{task_id}/dependencies`
- `DELETE /api/v1/task-dependencies/{dependency_id}`

## Чек-листы задач

Таблица: `task_checklist_items`.

Она хранит пункты чек-листа внутри задачи.

Поля:

- `task_id`;
- `title`;
- `is_completed`;
- `sort_order`;
- `created_by_user_id`;
- `completed_by_user_id`;
- `completed_at`;
- `created_at`, `updated_at`.

Когда пункт отмечают выполненным, backend проставляет `completed_at`.

Если пункт снова снимают с выполнения, `completed_at` и `completed_by_user_id` очищаются.

API:

- `POST /api/v1/tasks/{task_id}/checklist-items`
- `GET /api/v1/tasks/{task_id}/checklist-items`
- `PATCH /api/v1/task-checklist-items/{item_id}`
- `DELETE /api/v1/task-checklist-items/{item_id}`

## Комментарии к задачам

Таблица: `task_comments`.

Поля:

- `task_id`;
- `author_user_id`;
- `text`;
- `created_at`;
- `updated_at`.

API:

- `POST /api/v1/tasks/{task_id}/comments`
- `GET /api/v1/tasks/{task_id}/comments`

## Вложения к задачам

Таблица: `task_attachments`.

Файл физически загружается в MinIO, а PostgreSQL хранит метаданные.

Поля:

- `task_id`;
- `media_id`;
- `object_name`;
- `original_filename`;
- `content_type`;
- `file_size`;
- `uploaded_by_user_id`;
- `uploaded_at`.

Объекты в MinIO кладутся по пути:

```text
tasks/{task_id}/{media_id}.{extension}
```

API:

- `POST /api/v1/tasks/{task_id}/attachments`
- `GET /api/v1/tasks/{task_id}/attachments`

## История статусов задач

Таблица: `task_status_history`.

Она хранит все изменения статуса задачи.

Поля:

- `task_id`;
- `old_status`;
- `new_status`;
- `changed_by_user_id`;
- `changed_at`.

API:

- `GET /api/v1/tasks/{task_id}/status-history`

История создаётся автоматически:

- при создании задачи;
- при смене статуса через `PATCH /api/v1/tasks/{task_id}`.

## Уведомления

Таблица: `notifications`.

Она хранит уведомления для пользователя.

Поля:

- `user_id`;
- `notification_type`;
- `channel`;
- `title`;
- `message`;
- `related_entity_type`;
- `related_entity_id`;
- `data`;
- `read_at`;
- `created_at`.

Типы уведомлений:

- `system`;
- `task`;
- `event`;
- `membership`;
- `content`.

Каналы:

- `in_app`;
- `email`;
- `push`.

API:

- `POST /api/v1/users/{user_id}/notifications`
- `GET /api/v1/users/{user_id}/notifications`
- `GET /api/v1/notifications/{notification_id}`
- `PATCH /api/v1/notifications/{notification_id}`

Через `PATCH` можно отметить уведомление прочитанным или снова непрочитанным.

## Настройки уведомлений

Таблица: `notification_settings`.

Она хранит настройки пользователя по типу уведомления и каналу.

Поля:

- `user_id`;
- `notification_type`;
- `channel`;
- `is_enabled`;
- `created_at`;
- `updated_at`.

Есть уникальность:

```text
user_id + notification_type + channel
```

API:

- `PUT /api/v1/users/{user_id}/notification-settings`
- `GET /api/v1/users/{user_id}/notification-settings`
- `PATCH /api/v1/notification-settings/{setting_id}`

`PUT` работает как upsert: если настройка уже есть, она обновляется; если нет - создаётся.

## База знаний

Таблица: `knowledge_base_articles`.

Она хранит статьи базы знаний.

Поля:

- `title`;
- `slug`;
- `summary`;
- `content`;
- `category`;
- `status`;
- `created_by_user_id`;
- `published_at`;
- `created_at`, `updated_at`.

Статусы:

- `draft`;
- `published`;
- `archived`.

При создании статьи backend генерирует `slug` из заголовка.

Если такой `slug` уже есть, к нему добавляется короткий случайный суффикс.

Если статья публикуется, backend ставит `published_at`.

API:

- `POST /api/v1/knowledge-base/articles`
- `GET /api/v1/knowledge-base/articles`
- `GET /api/v1/knowledge-base/articles/by-slug/{slug}`
- `GET /api/v1/knowledge-base/articles/{article_id}`
- `PATCH /api/v1/knowledge-base/articles/{article_id}`

## Экспорт данных

Таблица: `data_exports`.

Экспорт сейчас реализован как заявка на экспорт, то есть export job.

Поля:

- `entity_type`;
- `export_format`;
- `status`;
- `requested_by_user_id`;
- `filters`;
- `file_object_name`;
- `error_message`;
- `requested_at`;
- `completed_at`;
- `updated_at`.

Типы данных для экспорта:

- `tasks`;
- `unit_memberships`;
- `event_participants`;
- `event_responses`;
- `galleries`.

Форматы:

- `json`;
- `csv`;
- `xlsx`.

Статусы:

- `pending`;
- `running`;
- `completed`;
- `failed`.

API:

- `POST /api/v1/exports`
- `GET /api/v1/exports`
- `GET /api/v1/exports/{export_id}`
- `PATCH /api/v1/exports/{export_id}`

Сейчас backend создаёт и обновляет export job.

Отдельный воркер для реального формирования файлов можно добавить позже. Он будет брать запись со статусом `pending`, собирать файл, загружать его в MinIO и обновлять `file_object_name`.

## Аналитические срезы

Таблица: `analytics_slices`.

Она хранит результат подсчёта аналитики.

Поля:

- `name`;
- `metric`;
- `filters`;
- `result`;
- `generated_by_user_id`;
- `generated_at`.

Метрики:

- `tasks_by_status`;
- `unit_memberships_by_status`;
- `event_participants_by_status`;
- `event_responses_by_value`.

При создании аналитического среза backend сразу считает результат по базе и сохраняет его в JSON-поле `result`.

Пример результата:

```json
{
  "counts": {
    "todo": 3,
    "in_progress": 1,
    "review": 0,
    "done": 5,
    "canceled": 0
  }
}
```

API:

- `POST /api/v1/analytics/slices`
- `GET /api/v1/analytics/slices`
- `GET /api/v1/analytics/slices/{slice_id}`

Фильтры аналитики принимаются в JSON.

Например:

```json
{
  "unit_id": "00000000-0000-0000-0000-000000000001"
}
```

UUID-фильтры нормализуются backend-ом. Если передан некорректный UUID, API отдаёт `400`.

## Галереи и файлы

В проекте уже была база для галерей.

Она использует:

- `galleries`;
- `gallery_items`;
- MinIO для хранения фотографий.

При загрузке фотографии файл кладётся в MinIO, а в PostgreSQL сохраняются:

- `media_id`;
- `object_name`;
- `original_filename`;
- `content_type`;
- `file_size`;
- `caption`;
- `sort_order`.

API галерей:

- `POST /api/v1/galleries`
- `POST /api/v1/units/{unit_id}/gallery`
- `POST /api/v1/galleries/{gallery_id}/items`
- `GET /api/v1/galleries`
- `GET /api/v1/galleries/{gallery_id}/items`
- `GET /api/v1/gallery-items/{item_id}`
- `GET /api/v1/galleries/{slug}`
- `GET /api/v1/units/{unit_id}/gallery`

## Docker

Проект запускается через Docker Compose.

Сервисы:

- `api` - FastAPI backend;
- `postgres` - PostgreSQL 15;
- `minio` - S3-совместимое файловое хранилище.

API доступен на:

```text
http://localhost:8000
```

Swagger-документация:

```text
http://localhost:8000/docs
```

MinIO API:

```text
http://localhost:9000
```

MinIO console:

```text
http://localhost:9001
```

Healthcheck MinIO был исправлен на:

```yaml
test: ["CMD", "mc", "ready", "local"]
```

Это нужно потому, что в используемом MinIO-образе не было рабочего `curl`, а старый healthcheck из-за этого помечал контейнер как `unhealthy`.

## Как смотреть и проверять API

Самый простой способ - открыть Swagger:

```text
http://localhost:8000/docs
```

Там можно:

- открыть нужный раздел;
- нажать `Try it out`;
- вставить JSON;
- выполнить запрос;
- увидеть ответ API.

## Что было проверено

Проверки проводились двумя способами.

### Локальные smoke-тесты

Через `FastAPI TestClient` и временную SQLite-базу были проверены:

- создание и обновление сущностей;
- фильтры;
- уникальные ограничения;
- история статусов;
- аналитика;
- загрузка вложений с замоканным MinIO.

### Docker-тесты

Проект был собран и поднят через Docker:

```bash
docker compose up -d --build
```

После этого HTTP smoke-suite был прогнан против реального API:

```text
http://localhost:8000
```

В Docker-тесте проверено:

- backend-образ собирается;
- `api`, `postgres`, `minio` запускаются;
- PostgreSQL создаёт таблицы;
- API отвечает на `/openapi.json`;
- данные реально пишутся в PostgreSQL;
- вложение реально загружается в MinIO;
- основные endpoint-ы возвращают ожидаемые статусы `200`, `201`, `400`, `409`.

В PostgreSQL после запуска было создано 19 таблиц.

В MinIO была проверена загрузка файла вложения по пути:

```text
press-gallery/tasks/{task_id}/{media_id}.txt
```

## Что можно делать дальше

Следующий логичный слой - frontend CMS.

Можно сделать страницы:

- список задач;
- карточка задачи;
- исполнители и наблюдатели;
- чек-лист задачи;
- комментарии;
- вложения;
- мероприятия;
- уведомления;
- база знаний;
- экспорт;
- аналитика.

Также можно добавить полноценные таблицы:

- `users`;
- `units`;
- `events`;
- `directions`;
- роли и права доступа.

После этого UUID-поля можно будет заменить на настоящие внешние ключи.
