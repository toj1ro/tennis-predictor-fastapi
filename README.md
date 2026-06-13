# Tennis Match Predictor API

FastAPI сервис для предсказания результатов теннисных матчей с использованием логистической регрессии.

## Запуск с Docker

Одна команда поднимает всё — базу, бэкенд и веб-интерфейс. Перед первым запуском
создайте `.env.docker` из шаблона и впишите свои секреты:

```bash
cp .env.docker.example .env.docker
# при желании сгенерируйте secret_key:  openssl rand -hex 32
docker-compose up --build
```

- Веб-интерфейс (drag-to-court): http://localhost:5173
- API + Swagger: http://localhost:8000 / http://localhost:8000/docs
- PostgreSQL: localhost:5432

Сервисы (`docker-compose.yml`): `db` (Postgres) → `app` (FastAPI, миграции alembic при
старте) → `frontend` (React-сборка, отдаётся через nginx). Адрес API зашивается в сборку
фронтенда через build-arg `VITE_API_URL` (по умолчанию `http://localhost:8000`).

> Перед первым запуском сгенерируйте данные игроков (`players.json`/`h2h.json`) — см.
> раздел ниже «UI: Wimbledon 2026». Они попадают в образ `app`. Фото игроков (если есть)
> кладите в `app/modules/prediction/data/photos/` до сборки.

## Пример запроса /forward

### Bash / Linux / Mac
```bash
curl -X POST http://localhost:8000/forward \
  -H "Content-Type: application/json" \
  -d '{
    "atp_point_diff": 1090.0,
    "atp_rank_diff": -6.0,
    "age_diff": 12.0,
    "height_diff": 3.0,
    "best_of": 3,
    "draw_size": 32,
    "h2h_diff": 0.0,
    "h2h_surface_diff": 0.0,
    "diff_n_games": 0.0,
    "elo_diff": 150.0,
    "elo_surface_diff": 120.0,
    "elo_grad_5_diff": 10.0,
    "elo_grad_10_diff": 8.0,
    "elo_grad_20_diff": 5.0,
    "elo_grad_35_diff": 3.0,
    "elo_grad_50_diff": 2.0,
    "elo_grad_100_diff": 1.0,
    "elo_grad_250_diff": 0.5,
    "p_1stin_last_2000_diff": 2.0,
    "p_1stwon_last_2000_diff": 3.0,
    "p_2ndwon_last_2000_diff": 1.5,
    "p_ace_last_2000_diff": 2.0,
    "p_bpsaved_last_2000_diff": 1.0,
    "p_df_last_2000_diff": -0.5,
    "p_svgms_last_2000_diff": 1.0,
    "p_win_last_2000_diff": 5.0
  }'
```

### PowerShell / Windows
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/forward" -Method POST -ContentType "application/json" -Body '{"atp_point_diff":1090.0,"atp_rank_diff":-6.0,"age_diff":12.0,"height_diff":3.0,"best_of":3,"draw_size":32,"h2h_diff":0.0,"h2h_surface_diff":0.0,"diff_n_games":0.0,"elo_diff":150.0,"elo_surface_diff":120.0,"elo_grad_5_diff":10.0,"elo_grad_10_diff":8.0,"elo_grad_20_diff":5.0,"elo_grad_35_diff":3.0,"elo_grad_50_diff":2.0,"elo_grad_100_diff":1.0,"elo_grad_250_diff":0.5,"p_1stin_last_2000_diff":2.0,"p_1stwon_last_2000_diff":3.0,"p_2ndwon_last_2000_diff":1.5,"p_ace_last_2000_diff":2.0,"p_bpsaved_last_2000_diff":1.0,"p_df_last_2000_diff":-0.5,"p_svgms_last_2000_diff":1.0,"p_win_last_2000_diff":5.0}'
```

## Документация

- Swagger UI: http://localhost:8000/docs

## UI: Wimbledon 2026 «Drag-to-Court»

Веб-интерфейс (React + Vite, в папке `frontend/`): пользователь видит портреты игроков
предстоящего турнира, перетаскивает двух на травяной корт — и приложение показывает
предполагаемый исход матча.

### Как игрок превращается в 26 признаков модели

Модель (`/forward`) принимает 26 **разниц** признаков (Игрок1 − Игрок2). Чтобы перейти от
«игрок A против игрока B» к этим разницам, нужны абсолютные значения признаков по каждому
игроку. Они извлекаются из реального пайплайна (репозиторий `TennisPredictor`,
`EDA.ipynb`): пред-матчевый ELO, ELO на траве, градиенты ELO, средние подачи/победы за
карьеру (rolling «last 2000»), число игр и личные встречи (h2h).

```bash
# 1. Сгенерировать данные игроков (один раз). Читает ATP CSV из TennisPredictor/DATASETS
#    и пишет app/modules/prediction/data/{players.json,h2h.json}
venv/Scripts/python.exe scripts/build_players_json.py
```

Список участников и пути к данным настраиваются в начале `scripts/build_players_json.py`
(`ROSTER`, `ATP_GLOB`). Модель — только ATP (мужчины); статистика по матчам ATP вплоть до
сезона 2026 (данные Jeff Sackmann; чтобы обновить — докиньте свежие `atp_matches_*.csv` и
перезапустите скрипт).

### Новые эндпоинты

- `GET /players` — ростер для галереи (id, имя, страна, ранг, фото).
- `POST /predict/match` — тело `{"player1_id": int, "player2_id": int}`; собирает 26 разниц
  (с теми же знаками, что при обучении — в т.ч. инвертированный `ATP_RANK_DIFF`), вызывает
  ту же модель и логирует запрос в историю.

### Портреты игроков

Реальные фото кладутся в `app/modules/prediction/data/photos/<slug>.jpg`
(slug см. в `players.json`) и отдаются по `/static/players/<slug>.jpg`. Если файла нет, UI
показывает заглушку с инициалами и кодом страны.

Портреты можно автоматически скачать с Wikipedia (портреты из Wikimedia Commons, в основном
CC BY-SA / public domain — учитывайте атрибуцию вне учебного демо):

```bash
venv/Scripts/python.exe scripts/fetch_photos.py   # тянет фото для всех игроков из players.json
```

После добавления фото пересоберите образ `app` (`docker-compose up -d --build app`) — файлы
запекаются в образ.

### Запуск фронтенда

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, обращается к API из frontend/.env (VITE_API_URL)
```

Бэкенд должен быть запущен на http://localhost:8000 (CORS для `localhost:5173` уже настроен,
список origin — переменная `cors_origins` в настройках).

