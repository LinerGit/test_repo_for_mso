# backspace_mso_mgu

# Запуск проекта

## Требования

Перед запуском убедитесь, что установлены:

* Docker
* Docker Compose

Проверить установку можно командами:

```bash
docker --version
docker compose version
```

---

## Запуск проекта

1. Клонируйте репозиторий:

```bash
git clone https://github.com/LinerGit/backspace_mso_mgu
cd backspace_mso_mgu
```

2. Запустите контейнеры:

```bash
docker compose up --build
```

Для запуска в фоновом режиме:

```bash
docker compose up -d --build
```

После запуска будут доступны:

* Backend — `http://localhost:8000`
* PostgreSQL — `localhost:5432`

---

## Остановка проекта

Остановить контейнеры:

```bash
docker compose down
```

Остановить контейнеры и удалить том с базой данных:

```bash
docker compose down -v
```

---

## Просмотр логов

Все сервисы:

```bash
docker compose logs
```

Только backend:

```bash
docker compose logs backend
```

Только PostgreSQL:

```bash
docker compose logs db
```

Следить за логами в реальном времени:

```bash
docker compose logs -f
```

---

## Перезапуск контейнеров

```bash
docker compose restart
```

---

## Пересборка образов

Если были изменены исходный код или Dockerfile:

```bash
docker compose up --build
```

или

```bash
docker compose build
docker compose up
```

---

## Удаление контейнеров и образов

Удалить контейнеры:

```bash
docker compose down
```

Удалить контейнеры вместе с образами:

```bash
docker compose down --rmi all
```

Удалить все неиспользуемые ресурсы Docker:

```bash
docker system prune -a
```

---

## Структура сервисов

Проект состоит из двух контейнеров:

* **backend** — серверная часть приложения;
* **db** — PostgreSQL 15 с сохранением данных в Docker Volume.

Контейнер backend автоматически ожидает готовности базы данных перед запуском приложения.
