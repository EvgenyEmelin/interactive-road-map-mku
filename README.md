## 🏗 Архитектура и стек

Микросервисная архитектура с разделением схем в **PostgreSQL** и единым входом через **Nginx reverse-proxy**.

```text
                 ┌──────────────┐
                 │   Browser    │
                 └──────┬───────┘
                        │
                        ▼
┌────────────────────────────────────────────────┐
│  Nginx · frontend :5173, proxy /api/*          │
└────┬────────────┬────────────┬────────────┬────┘
     │            │            │            │
     ▼            ▼            ▼            ▼
┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐
│  auth   │  │  roads  │  │  infra  │  │  docs   │
│  :8004  │  │  :8001  │  │  :8002  │  │  :8003  │
└────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘
     │            │            │            │
     ▼            ▼            ▼            ▼
┌────┴────────────┴────────────┴────┐  ┌────┴────┐
│  PostgreSQL 16 + PostGIS 3.4      │  │MinIO S3 │
└───────────────────────────────────┘  └─────────┘
```

**Frontend:** React 18 · TypeScript · Vite · Zustand · MapLibre GL JS · Nginx

**Backend (Python 3.12, FastAPI, SQLAlchemy 2 Async, Pydantic v2):**

| Сервис | Ответственность |
|--------|-----------------|
| `auth` | Регистрация, аутентификация (Argon2 + JWT access/refresh), RBAC |
| `roads` | CRUD улично-дорожной сети, расчёт длины в PostGIS |
| `infrastructure` | Переходы и светофорные объекты с пространственной привязкой к дорогам |
| `documents` | Загрузка, хранение и потоковая отдача PDF через MinIO |

**Хранилища:** PostgreSQL 16 + PostGIS 3.4, MinIO (S3)

**Инфраструктура и качество:** Docker, Docker Compose, Ruff, Pytest (E2E)

### 📁 Структура репозитория

```text
interactive-road-map/
├── frontend/                     # React + TypeScript + MapLibre GL JS + Nginx
│   ├── src/
│   │   ├── api/                  # HTTP-клиент и TypeScript-типы моделей
│   │   ├── components/           # Панели создания/просмотра, вкладки ТСОДД, AuthScreen
│   │   ├── hooks/                # Вспомогательные React-хуки
│   │   ├── map/                  # Карта MapLibre GL JS и слои объектов
│   │   └── store.ts              # Глобальное состояние (Zustand)
│   └── nginx.conf                # Reverse-proxy (/api/* → микросервисы)
├── services/
│   ├── auth/                     # Микросервис авторизации (Argon2 + JWT) и RBAC
│   ├── roads/                    # Микросервис дорог (PostGIS LineString + Alembic)
│   ├── infrastructure/           # Пешеходные переходы и светофоры (PostGIS Point + Alembic)
│   └── documents/                # Загрузка и отдача PDF-документации (MinIO S3 + Alembic)
├── shared/                       # Общие модули БД, настроек, ошибок и проверки JWT
├── tests/                        # Сквозные E2E-тесты (pytest)
├── docker-compose.yml            # Базовый стек всех сервисов
├── docker-compose.override.yml   # Dev-окружение (линтер Ruff и автотесты)
├── Makefile                      # Шорткаты для сборки, миграций и тестов
└── README.md
```

---

## 🚀 Быстрый старт

### Требования
* **Docker** ≥ 20.10
* **Docker Compose** ≥ v2

### 1. Переменные окружения
```bash
cp .env.example .env
```
> ⚠️ Перед деплоем на прод обязательно замените `JWT_SECRET_KEY`, пароли БД, MinIO и учётную запись администратора по умолчанию.

### 2. Сборка и запуск
```bash
docker compose up -d --build
```

### 3. Адреса сервисов

| Сервис | URL |
|--------|-----|
| 🖥 Веб-приложение | http://localhost:5173 |
| 🗄 MinIO Console | http://localhost:9001 |
| 🔐 Auth — Swagger | http://localhost:8004/docs |
| 🛣 Roads — Swagger | http://localhost:8001/docs |
| 🚦 Infrastructure — Swagger | http://localhost:8002/docs |
| 📄 Documents — Swagger | http://localhost:8003/docs |

### 4. Учётные данные (dev)
> ⚠️ Только для локальной разработки. При первом старте `auth` создаёт администратора:

| Email | Пароль |
|-------|--------|
| `admin@roadatlas.local` | `admin12345` |

Для проверки интерфейса в режиме `viewer` нажмите **«Создать аккаунт»** на экране входа.

---

## 🧪 Разработка и тестирование

### Проверка качества кода (Ruff)
```bash
docker compose run --rm tests ruff check shared services tests
docker compose run --rm tests ruff format --check shared services tests
```

### Сквозные автотесты (Pytest)
```bash
docker compose run --rm tests pytest
```

---

## 🗺 Roadmap

### 🔥 Сейчас в работе
- [ ] Выгрузка сводных реестров переходов и светофоров в Excel (`.xlsx`) с подсветкой нарушений ГОСТ.
- [ ] CI-пайплайн на GitHub Actions (автопрогон `ruff` и `pytest` при каждом пуше).

### 📌 Далее
- [ ] Слой образовательных организаций в PostGIS для автоматического определения радиуса 100–200 м.
- [ ] Слой подсветки проблемных участков ГОСТ на карте и сводный дашборд статистики.
- [ ] Панель администратора для управления ролями и журналом аудита.

---

## 📄 Лицензия

Проект распространяется под лицензией **MIT**. См. файл [LICENSE](LICENSE).

---

## 🙏 Благодарности

Проект полностью спроектирован и реализован с активным использованием ИИ-ассистента

<div align="center">

⭐ **Если проект полезен — поставьте звезду!**

Сделано с ❤️ для городов России

</div>
