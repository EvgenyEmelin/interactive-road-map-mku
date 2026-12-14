# 🗺 Road Atlas — микросервисная ГИС-система учёта улично-дорожной сети

[![Python](https://shields.io)](https://python.org)
[![FastAPI](https://shields.io)](https://tiangolo.com)
[![PostgreSQL+PostGIS](https://shields.io)](https://postgis.net)
[![Docker](https://shields.io)](https://docker.com)
[![LangGraph+GigaChat](https://shields.io)](https://github.com)
[![Ruff](https://shields.io)](https://github.com)
[![Pytest](https://shields.io)](https://pytest.org)
[![License: MIT](https://shields.io)](LICENSE)

> **Портфолио-проект** для вакансий **Backend Engineer** и **AI / ML Engineer (RAG)**.
> Продемонстрированы навыки: проектирование микросервисов на FastAPI, асинхронная работа с PostgreSQL + PostGIS + pgvector, проектирование RBAC (JWT / Argon2), GIS-пространственные запросы, межсервисное взаимодействие (`httpx`), потоковая передача (SSE), векторный поиск (HNSW, cosine similarity), RAG-пайплайн на LangGraph + GigaChat + FastEmbed, трейсинг в Langfuse, контейнеризация через Docker Compose, работа с `uv workspace`, линтер `ruff`, тесты `pytest`.

---

## 📖 О проекте

**Road Atlas** — корпоративная ГИС для инженера по организации дорожного движения (ОДД). Система позволяет вести инвентаризацию улично-дорожной сети (УДС), фиксировать пешеходные переходы и светофорные объекты, хранить проектную документацию (ПОДД) и получать консультации ИИ-ассистента по нормативной базе (ГОСТ Р 52289-2019, ГОСТ Р 52766-2007).

### Бизнес-задачи, которые решает система

- **Инвентаризация и картографирование УДС:** улицы, переходы, светофоры с привязкой к реальным координатам (WGS84 / SRID 4326).
- **Контроль соответствия объектов требованиям ГОСТ:** автоматическое выявление нарушений (например, нерегулируемый переход ≥ 4 полос без островка безопасности, отсутствие светофора Т.7 у школы, неисправное освещение).
- **Экспорт сводных ведомостей** в Excel (`.xlsx`) для отчётности и планирования работ.
- **Хранение PDF-документации** (ПОДД, паспорта дорог) в S3-совместимом хранилище MinIO с фоновой индексацией текста в векторную БД.
- **ИИ-агент инженера ОДД:** отвечает на вопросы по ГОСТам и документам, считает живую статистику по карте, ищет объекты по названию, ведёт краткосрочную память диалога.

---

## 📸 Скриншоты интерфейса

> 💡 **Инструкция:** сохраните скриншоты в папку `docs/screenshots/` под указанными ниже именами — они автоматически подтянутся в README. Пока файлов нет, отображаются временные заглушки.

### 1. Главная карта и слои УДС

Интерактивная карта со слоями дорог, переходов, светофоров, панелью инструментов и фильтром нарушений ГОСТ.

<<<<<<< HEAD
![Главная карта Road Atlas](https://placehold.co)
=======
![Главная карта Road Atlas](https://placehold.co/1200x650/1e293b/94a3b8?text=01-map.png+%7C+%D0%93%D0%BB%D0%B0%D0%B2%D0%BD%D0%B0%D1%8F+%D0%BA%D0%B0%D1%80%D1%82%D0%B0+Road+Atlas)
>>>>>>> 9220dff (docs(readme): Update README.md)

<!-- После добавления файла замените строку выше на:
![Главная карта Road Atlas](docs/screenshots/01-map.png)
-->

### 2. Создание и редактирование объектов

Формы добавления дороги, пешеходного перехода или светофора с заполнением атрибутов по ГОСТ и рисованием геометрии на карте.

<<<<<<< HEAD
![Панель создания объектов](https://placehold.co)
=======
![Панель создания объектов](https://placehold.co/1200x650/1e293b/94a3b8?text=02-create-panel.png+%7C+%D0%9F%D0%B0%D0%BD%D0%B5%D0%BB%D1%8C+%D1%81%D0%BE%D0%B7%D0%B4%D0%B0%D0%BD%D0%B8%D1%8F+%D0%BE%D0%B1%D1%8A%D0%B5%D0%BA%D1%82%D0%BE%D0%B2)
>>>>>>> 9220dff (docs(readme): Update README.md)

<!-- После добавления файла замените строку выше на:
![Панель создания объектов](docs/screenshots/02-create-panel.png)
-->

### 3. Карточка объекта и прикреплённые PDF (ПОДД)

Детальная информация о выбранном объекте на карте, статус проверки по ГОСТ и управление документацией в MinIO.

<<<<<<< HEAD
![Детальная карточка объекта](https://placehold.co)
=======
![Детальная карточка объекта](https://placehold.co/1200x650/1e293b/94a3b8?text=03-details-panel.png+%7C+%D0%94%D0%B5%D1%82%D0%B0%D0%BB%D1%8C%D0%BD%D0%B0%D1%8F+%D0%BA%D0%B0%D1%80%D1%82%D0%BE%D1%87%D0%BA%D0%B0+%D0%BE%D0%B1%D1%8A%D0%B5%D0%BA%D1%82%D0%B0)
>>>>>>> 9220dff (docs(readme): Update README.md)

<!-- После добавления файла замените строку выше на:
![Детальная карточка объекта](docs/screenshots/03-details-panel.png)
-->

### 4. ИИ-ассистент инженера ОДД (LangGraph + GigaChat)

Модальное окно чата с потоковой передачей ответа (SSE), индикацией вызова инструментов и ссылками на страницы ГОСТ / ПОДД.

<<<<<<< HEAD
![ИИ-ассистент инженера ОДД](https://placehold.co)
=======
![ИИ-ассистент инженера ОДД](https://placehold.co/1200x650/1e293b/94a3b8?text=04-assistant.png+%7C+%D0%98%D0%98-%D0%B0%D1%81%D1%81%D0%B8%D1%81%D1%82%D0%B5%D0%BD%D1%82+%D0%B8%D0%BD%D0%B6%D0%B5%D0%BD%D0%B5%D1%80%D0%B0+%D0%9E%D0%94%D0%94)
>>>>>>> 9220dff (docs(readme): Update README.md)

<!-- После добавления файла замените строку выше на:
![ИИ-ассистент инженера ОДД](docs/screenshots/04-assistant.png)
-->

### 5. Экспорт ведомостей в Excel и авторизация (RBAC)

| Экспорт ведомостей (`.xlsx`) | Экран входа и ролевая модель |
| :---: | :---: |
<<<<<<< HEAD
| ![Экспорт Excel](https://placehold.co) | ![Авторизация](https://placehold.co) |
=======
| ![Экспорт Excel](https://placehold.co/600x400/1e293b/94a3b8?text=05-export.png+%7C+%D0%AD%D0%BA%D1%81%D0%BF%D0%BE%D1%80%D1%82+Excel) | ![Авторизация](https://placehold.co/600x400/1e293b/94a3b8?text=06-auth.png+%7C+%D0%90%D0%B2%D1%82%D0%BE%D1%80%D0%B8%D0%B7%D0%B0%D1%86%D0%B8%D1%8F) |
>>>>>>> 9220dff (docs(readme): Update README.md)

<!-- После добавления файлов замените строку с таблицей выше на:

| ![Экспорт Excel](docs/screenshots/05-export.png) | ![Авторизация](docs/screenshots/06-auth.png) |
-->

---

## 🏗 Архитектура

Система построена по микросервисному принципу. Фронтенд общается с бэкендом через единую точку входа — **Nginx reverse-proxy**, который маршрутизирует запросы к пяти FastAPI-сервисам. Сервисы `roads`, `infrastructure`, `documents` и `assistant` работают с общей БД `road_atlas` (кластер PostgreSQL) с разделением на схемы; сервис `auth` хранит пользователей в отдельной БД `auth_db` в том же кластере.

### Схема взаимодействия

```mermaid
graph TD
    Browser(["Браузер / SPA React"]) -->|"localhost:5173"| Nginx["Nginx reverse-proxy<br/>порт 80 → SPA + /api/*"]

    Nginx -->|"/api/roads"| Roads["roads · FastAPI<br/>контейнер 8000 / внешний 8001"]
    Nginx -->|"/api/crosswalks<br/>/api/traffic-lights<br/>/api/export"| Infra["infrastructure · FastAPI<br/>контейнер 8000 / внешний 8002"]
    Nginx -->|"/api/documents"| Documents["documents · FastAPI<br/>контейнер 8000 / внешний 8003"]
    Nginx -->|"/api/auth"| Auth["auth · FastAPI<br/>контейнер 8000 / внешний 8004"]
    Nginx -->|"/api/assistant<br/>SSE streaming"| Assistant["assistant · FastAPI<br/>контейнер 8000 / внешний 8005"]

    Roads --> PG[("PostgreSQL 16 + PostGIS 3.4<br/>БД road_atlas: схемы roads,<br/>infrastructure, documents,<br/>vector")]
    Infra --> PG
    Documents --> PG
    Assistant --> PG
    Auth --> AuthDB[("PostgreSQL 16<br/>БД auth_db")]

    Documents --> MinIO[("MinIO S3<br/>хранение PDF / консоль 9001")]
    Assistant -->|"RAG поиск"| GigaChat["GigaChat API<br/>LLM генерация ответов"]
    Assistant -->|"трейсинг"| Langfuse["Langfuse<br/>мониторинг LLM-трассировок"]
    Assistant -->|"FastEmbed + pgvector"| PG
```

### Таблица микросервисов

| Сервис | Контейнер | Порт (внутр. → внешн.) | База / схема | Ответственность | Ключевые технологии |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `auth` | `ra-auth` | 8000 → 8004 | `auth_db` | Регистрация, вход, JWT access/refresh, хеширование паролей Argon2, RBAC (`viewer` / `editor` / `admin`), управление пользователями | FastAPI, SQLAlchemy async, `pwdlib[argon2]`, `pyjwt`, Alembic |
| `roads` | `ra-roads` | 8000 → 8001 | `road_atlas`, схема `roads` | Улично-дорожная сеть (`LineString`), расчёт длины через PostGIS, поиск ближайшей дороги (KNN), межсервисное уведомление инфраструктуры | FastAPI, GeoAlchemy2, PostGIS, `httpx`, `geojson-pydantic`, Alembic |
| `infrastructure` | `ra-infrastructure` | 8000 → 8002 | `road_atlas`, схема `infrastructure` | Пешеходные переходы и светофоры (`Point`) с ~40 атрибутами по ГОСТ, автопривязка к ближайшей дороге, генерация сводных ведомостей `.xlsx` | FastAPI, PostGIS, `openpyxl`, `httpx`, Alembic |
| `documents` | `ra-documents` | 8000 → 8003 | `road_atlas`, схема `documents` | Загрузка / скачивание / удаление PDF в MinIO S3, потоковая отдача файлов, фоновая отправка на индексацию в `assistant` | FastAPI, MinIO Python SDK, `pypdf`, `httpx`, Alembic |
| `assistant` | `ra-assistant` | 8000 → 8005 | `road_atlas` + расширение `vector` | RAG-агент на LangGraph + GigaChat: векторный поиск по чанкам (HNSW, cosine), 3 инструмента (`@tool`), Structured Output (Pydantic), SSE-поток ответа, краткосрочная память диалога, Langfuse | FastAPI, `langgraph`, `langchain-gigachat`, `fastembed`, `pgvector`, `pypdf`, Langfuse, Alembic |
| `shared` | общая библиотека | — | — | Общие настройки (`pydantic-settings`), SQLAlchemy движок и сессии, базовый `Base`, JWT-утилиты (`TokenUser`, `require_roles`), кастомные ошибки, middleware `Request-ID` | `pydantic-settings`, SQLAlchemy, `pyjwt`, `starlette` |

---

## 🛠 Технологический стек

**Backend (Python 3.12)**

- FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic, `asyncpg`
- `geoalchemy2`, `shapely`, `geojson-pydantic` — работа с GIS-геометрией
- `pwdlib[argon2]`, `pyjwt` — аутентификация и авторизация
- `httpx` — асинхронные межсервисные вызовы
- `openpyxl` — генерация Excel-ведомостей
- `minio` — клиент S3-хранилища

**AI / RAG**

- `langgraph` — оркестрация агента (`StateGraph`, conditional edges, `ToolNode`, `InMemorySaver`)
- `langchain-gigachat` — интеграция с LLM GigaChat (Sber)
- `fastembed` (`intfloat/multilingual-e5-large`, 1024 dim) — эмбеддинги для векторного поиска
- `pgvector` + индекс HNSW (`vector_cosine_ops`) — векторное хранилище чанков документов
- `pypdf` — извлечение текста из PDF с постраничной нарезкой чанков
- `langfuse` — трейсинг LLM-вызовов и сессий агента

**Database / GIS / Storage**

- PostgreSQL 16 + PostGIS 3.4 (GiST-индексы на геометрии)
- `pgvector` (HNSW, cosine similarity)
- MinIO (S3-совместимое файловое хранилище для PDF)

**Frontend**

- React 18, TypeScript, Vite
- MapLibre GL JS + `terra-draw` (рисование линий и точек на карте)
- Zustand (глобальное состояние)
- Nginx (reverse-proxy, SPA fallback, маршрутизация `/api/*` к микросервисам)

**DevOps**

- Docker, Docker Compose, `uv workspace` (управление зависимостями Python)
- `ruff` (линтер и форматтер), `pytest` + `pytest-asyncio` (юнит и E2E-тесты)
- `Makefile` (шорткаты для подъёма/остановки сервисов, миграций, логов)

---

## 🗺 Ключевые возможности

### 1. Интерактивная карта (фронтенд + GIS-бэкенд)

- Слои: улицы (линии), пешеходные переходы (точки), светофоры (точки) с индивидуальной стилистикой и подсветкой выбранного объекта.
- Рисование и редактирование геометрии через `terra-draw`: полилинии дорог (`LineString`) и точки объектов (`Point`).
- Перелёт карты на найденный объект (`flyTo`).
- Фильтр «⚠️ Проблемы ГОСТ» — отображение только объектов с выявленными нарушениями норм.
- Переключение видимости слоёв дорог, переходов и светофоров.

### 2. Ролевая модель доступа (RBAC)

Три роли на JWT (access + refresh tokens, пароли хешируются Argon2):

- `viewer` — просмотр карты, скачивание PDF.
- `editor` — создание и редактирование дорог, переходов, светофоров, загрузка PDF.
- `admin` — полный доступ, управление пользователями и ролями, удаление объектов.

### 3. Аналитика УДС и экспорт ведомостей в Excel (`.xlsx`)

- Сводные таблицы пешеходных переходов и светофорных объектов с декодированием справочников на русский язык.
- Столбец «Замечания ГОСТ» с автоматическими флагами нарушений и цветовой подсветкой в Excel.
- Подгрузка названий улиц через межсервисный вызов к `roads-service`.

### 4. Файловое хранилище PDF (ПОДД) + индексация

- Загрузка PDF к объекту дороги в MinIO S3 с проверкой расширения и контрольной суммой SHA-256.
- Потоковая отдача файла на скачивание.
- Фоновая индексация: текст извлекается через `pypdf`, режется на чанки с перекрытием, векторизуется `FastEmbed` и сохраняется в `pgvector` с индексом HNSW для быстрого семантического поиска.

### 5. ИИ-ассистент инженера ОДД (LangGraph + GigaChat)

- **RAG-поиск** по ГОСТам (Р 52289, Р 52766 и др.) и проектной документации (ПОДД) с указанием источника и страницы в ответе.
- **Инструменты агента (`@tool`)**:
  - `search_gost_and_docs` — семантический поиск по проиндексированным документам.
  - `get_uds_summary` — живая статистика по дорогам, переходам и светофорам на карте.
  - `search_map_objects` — нечёткий поиск улиц, переходов и светофоров по названию или адресу.
- **Краткосрочная память диалога** через `InMemorySaver` (`thread_id = session_id`).
- **Structured Output** — ответ агента валидируется по схеме Pydantic (`AgentStructuredOutput` с полями `answer`, `norm_references`, `findings`, `recommendations`).
- **SSE-поток** (`text/event-stream`) для потоковой подачи ответа в UI с индикаторами статуса инструментов.
- **Трейсинг в Langfuse** — каждый шаг графа и вызов LLM фиксируются для отладки и мониторинга.

---

## 🚀 Быстрый старт (Docker Compose)

### Требования

- **Docker** ≥ 20.10
- **Docker Compose** ≥ v2
- Ключ доступа к **GigaChat API** (обязателен для работы сервиса `assistant`)
- Опционально: ключи **Langfuse** для трейсинга LLM (работает и без них)

### 1. Подготовка переменных окружения

```bash
cp .env.example .env
```

### 2. Шаблон `.env` (все переменные со значениями по умолчанию)

```env
# ================================================================
# PostgreSQL / PostGIS
# ================================================================
POSTGRES_USER=road
POSTGRES_PASSWORD=CHANGE_ME_GENERATE_RANDOM_32_CHARS_HEX
POSTGRES_DB=road_atlas

# ================================================================
# MinIO S3 (хранение PDF)
# ================================================================
MINIO_ROOT_USER=minio
MINIO_ROOT_PASSWORD=CHANGE_ME_GENERATE_RANDOM_32_CHARS_HEX

# ================================================================
# JWT (аутентификация всех сервисов)
# ================================================================
JWT_SECRET=CHANGE_ME_GENERATE_RANDOM_32_CHARS_HEX

# ================================================================
# Первый суперпользователь (создаётся автоматически при старте auth)
# ================================================================
FIRST_ADMIN_EMAIL=admin@roadatlas.local
FIRST_ADMIN_PASSWORD=CHANGE_ME_GENERATE_RANDOM_32_CHARS_HEX

# ================================================================
# GigaChat (обязателен для assistant-service)
# ================================================================
GIGACHAT_CREDENTIALS=ваш_ключ_авторизации_в_base64
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_MODEL=GigaChat-2
GIGACHAT_VERIFY_SSL_CERTS=false

# ================================================================
# Langfuse (опционально — трейсинг ИИ-агента)
# ================================================================
LANGFUSE_SECRET_KEY=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_BASE_URL=https://langfuse.com
```

> ⚠️ Перед любым деплоем, кроме локальной разработки, обязательно замените `JWT_SECRET`, пароли БД/MinIO и учётные данные администратора.

### 3. Запуск стека

```bash
# Собрать и поднять все сервисы в фоне
docker compose up -d --build

# Посмотреть статус контейнеров
docker compose ps

# Логи всех сервисов
docker compose logs -f --tail=200
```

### 4. Учётные данные администратора (по умолчанию)

| Email | Пароль | Роль |
| :--- | :--- | :--- |
| `admin@roadatlas.local` | `admin12345` | `admin` |

> ⚠️ Только для локальной разработки. Смените пароль после первого входа.

### 5. Ссылки после запуска

| Ресурс | URL |
| :--- | :--- |
| Веб-приложение (SPA) | `http://localhost:5173` |
| Swagger — Auth | `http://localhost:8004/docs` |
| Swagger — Roads | `http://localhost:8001/docs` |
| Swagger — Infrastructure | `http://localhost:8002/docs` |
| Swagger — Documents | `http://localhost:8003/docs` |
| Swagger — Assistant | `http://localhost:8005/docs` |
| MinIO Console | `http://localhost:9001` |

Все бэкенд-сервисы предоставляют интерактивную документацию API по пути `/docs` (Swagger UI) и `/openapi.json`.

---

## 💻 Локальная разработка и тестирование

### Backend (Python + `uv`)

Проект использует **uv workspace**. Все сервисы и общая библиотека `shared` объявлены в корневом `pyproject.toml`.

```bash
# 1. Синхронизировать зависимости всех членов workspace
uv sync --all-packages

# 2. Применить миграции (через Makefile или docker compose)
make migrate-all

# 3. Проверить код линтером
ruff check shared services tests
ruff format --check shared services tests

# 4. Запустить тесты (юнит + E2E)
pytest
```

> E2E-тест `tests/test_e2e_smoke.py` проверяет полный сценарий: создание дороги → автопривязка перехода и светофора → загрузка и скачивание PDF → удаление объектов. Для его прохождения нужно поднять стек через `docker compose up`.

### Frontend

```bash
cd frontend
npm install        # или npm ci
npm run dev        # Vite dev-сервер на http://localhost:5173
npm run build      # production-сборка
npm run preview    # предпросмотр production-сборки
```

Фронтенд собирается Nginx-контейнером в продакшене; в режиме разработки `VITE_API_BASE=/api` направляет запросы через локальный Nginx.

### Полезные команды из `Makefile`

```bash
make up            # поднять всё (с override для hot-reload)
make down          # остановить
make logs          # логи всех сервисов
make migrate-all   # применить Alembic-миграции для roads, infrastructure, documents
make ps            # статус контейнеров
```

---

## 📁 Структура репозитория

```text
interactive-road-map-mku/
├── docker-compose.yml              # базовый стек: 5 FastAPI-сервисов + Postgres + MinIO
├── docker-compose.override.yml     # dev-override: hot-reload, контейнер ruff
├── .env.example                    # шаблон переменных окружения
├── .env                            # локальные секреты (не коммитится)
├── Makefile                        # шорткаты: up/down/logs/migrate/ps
├── pyproject.toml                  # uv workspace, dev-зависимости (pytest, ruff)
├── pytest.ini                      # настройки pytest
├── README.md
│
├── docs/
│   └── screenshots/                # скриншоты интерфейса для README
│
├── shared/                         # общая библиотека (db, settings, auth/JWT, errors, middleware)
│
├── services/
│   ├── auth/                       # авторизация + RBAC (JWT, Argon2, viewer/editor/admin)
│   ├── roads/                      # улично-дорожная сеть (PostGIS LineString, длина, KNN-поиск)
│   ├── infrastructure/             # переходы, светофоры (~40 атрибутов ГОСТ), экспорт xlsx
│   ├── documents/                  # PDF в MinIO, индексация в assistant
│   └── assistant/                  # ИИ-агент: LangGraph, GigaChat, RAG, pgvector HNSW
│
├── frontend/                       # React 18 + TypeScript + Vite + MapLibre GL JS + terra-draw
│   ├── src/
│   │   ├── api/                    # API-клиент + TS-модели
│   │   ├── components/             # AuthScreen, Toolbar, MapView, CreatePanel, AssistantModal…
│   │   ├── store.ts                # Zustand-состояние
│   │   └── App.tsx
│   ├── nginx.conf                  # reverse-proxy: /api/* → микросервисы
│   └── package.json
│
└── tests/                          # юнит-тесты и E2E (pytest, conftest, test_e2e_smoke)
```

---

## 🗺 Roadmap

### 🔥 В работе

- [ ] CI-пайплайн на GitHub Actions (`ruff check` + `pytest` при каждом push)
- [ ] Docker-образы с pinned-версиями и многоэтапной сборкой

### 📌 Бэклог

- [ ] Слой образовательных организаций в PostGIS с автоопределением радиуса 100–200 м (для проверки близости переходов к школам по ГОСТ)
- [ ] Слой подсветки проблемных участков на карте и сводный дашборд статистики УДС
- [ ] Панель администратора: управление ролями пользователей, журнал аудита действий
- [ ] Загрузка и индексация нескольких ГОСТов пакетом через админку ассистента
- [ ] Кэширование эмбеддингов и ответов агента (Redis)

---

## 👨‍💻 Для рекрутеров: что реализовано в этом проекте

| Компетенция | Где применено в Road Atlas |
| :--- | :--- |
| **Проектирование микросервисов** | 5 независимых FastAPI-сервисов с разделением по бизнес-доменам, общая библиотека `shared`, Docker Compose оркестрация |
| **Асинхронный backend (Python)** | SQLAlchemy 2.0 async, `asyncpg`, `httpx` для межсервисных вызовов, SSE-потоки, `asyncio.gather` для параллельных запросов |
| **PostgreSQL + PostGIS + pgvector** | Схемы БД, GiST-индексы на геометрии, расчёт длины `LineString`, KNN-поиск ближайшей дороги, векторный поиск HNSW с cosine similarity |
| **Безопасность и RBAC** | JWT access/refresh, Argon2-хеширование, role-based зависимости (`RequireEditor`, `RequireAdmin`), защита эндпоинтов |
| **AI / RAG (инженер по ИИ)** | LangGraph `StateGraph` с conditional edges, `ToolNode`, 3 кастомных `@tool`, RAG через `FastEmbed` + `pgvector`, Structured Output (Pydantic), краткосрочная память диалога (`InMemorySaver`), трейсинг `Langfuse`, интеграция с `GigaChat` |
| **Генерация отчётов** | `openpyxl` — сводные ведомости в `.xlsx` с декодированием справочников и подсветкой нарушений ГОСТ |
| **CI/CD и качество кода** | `uv workspace`, `ruff` (линтер + форматтер), `pytest` + `pytest-asyncio`, Alembic-миграции, `Makefile` |

---

## 📄 Лицензия

Проект распространяется под лицензией **MIT**. См. файл [LICENSE](LICENSE).

---

<div align="center">

⭐ **Если проект полезен — поставьте звезду!**

Сделано с ❤️ для городов России

</div>
