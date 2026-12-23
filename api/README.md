# NBA CraftedPM Forecast API

FastAPI-сервис для предсезонного прогноза `CraftedPM` одного игрока НБА по истории его прошлых сезонов.

## Состав

- `GET /info` — описание сервиса и параметры загруженной модели.
- `POST /forward` — предобработка истории и прогноз для одного игрока.
- `GET /docs` — интерактивная Swagger-документация со схемами Pydantic v2.
- `GET /openapi.json` — схема OpenAPI.

## Установка и запуск

Проверено с Python 3.14.8. Для воспроизведения окружения ноутбука также можно использовать Python 3.13. Команды ниже приведены для Windows с Git Bash.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Для PowerShell активация окружения: `.venv\Scripts\Activate.ps1`.

Финальная модель уже находится в `artifacts/model.cbm`. Чтобы использовать другой совместимый артефакт, замените файл или задайте `MODEL_PATH`. Относительный путь разрешается от корня проекта:

```bash
cp .env.example .env
```

Содержимое `.env.example`:

```dotenv
MODEL_PATH=artifacts/model.cbm
```

Модель загружается один раз при старте. Если файл отсутствует или его признаки не совпадают с финальной схемой, приложение завершит запуск с ошибкой.

После запуска документация доступна по адресу <http://127.0.0.1:8000/docs>.

## `GET /info`

```bash
curl http://127.0.0.1:8000/info
```

Ожидаемый ответ:

```json
{
  "service": "NBA CraftedPM Forecast API",
  "description": "Предсезонный прогноз CraftedPM игрока НБА по истории прошлых сезонов",
  "target": "CraftedPM",
  "model_type": "CatBoostRegressor",
  "model_track": "B — A + прошлый CraftedPM",
  "catboost_version": "1.2.10",
  "features_count": 40,
  "tree_count": 645,
  "docs_url": "/docs"
}
```

## `POST /forward`

### Входные данные

Верхний уровень запроса:

- `bref_id` — идентификатор игрока на Basketball Reference;
- `Player` — имя игрока;
- `season_start` — год начала прогнозируемого сезона, например `2026` для 2026–27;
- `Age` — возраст игрока по соглашению Basketball Reference;
- `history` — все доступные прошлые сезоны. Для новичка обязательно передать `[]`.

Каждая запись `history` содержит `season_start`, `CraftedPM` и исходные статистики с именами из датасета:

- базовые: `G`, `GS`, `MP` (минуты **за матч**);
- advanced: `adv_BPM`, `adv_DBPM`, `adv_TS%`, `adv_USG%`, `adv_AST%`, `adv_TOV%`, `adv_ORB%`, `adv_DRB%`, `adv_STL%`, `adv_BLK%`, `adv_3PAr`, `adv_FTr`;
- per 100: `p100_3PA`, `p100_3P%`, `p100_FT%`, `p100_ORtg`, `p100_DRtg`;
- shooting: `shoot_Dist.`, `shoot_0-3`, `shoot_% of FG Ast'd_2P`;
- play-by-play: `pbp_On-Off`, `pbp_OnCourt`, `pbp_PG%`, `pbp_SG%`, `pbp_SF%`, `pbp_PF%`, `pbp_C%`.

Статистики могут быть `null` или отсутствовать. Неизвестные поля, дубликаты сезонов и записи из текущего/будущего сезона дают `422`. Статистики прогнозируемого сезона в `history` передавать нельзя.

Сервис сам вычисляет признаки истории, долю стартов `GS/G` и календарные лаги `CraftedPM`. Пропущенный сезон не заменяется более старым наблюдением. Медианное заполнение, масштабирование и отбор признаков при inference не применяются.

### Пример с реальными данными

Файл `tests/fixtures/wembanyama_2026.json` содержит историю Виктора Вембаньямы за 2023–24…2025–26. Строка 2026–27 в историю не включена.

```bash
curl -X POST http://127.0.0.1:8000/forward \
  -H "Content-Type: application/json" \
  --data-binary @tests/fixtures/wembanyama_2026.json
```

Ожидаемый ответ совпадает с прогнозом финального ноутбука:

```json
{
  "bref_id": "wembavi01",
  "Player": "Victor Wembanyama",
  "season_start": 2026,
  "CraftedPM_prediction": 3.670991526444214,
  "model_track": "B"
}
```

## Тесты

```bash
python -m pytest
```

Тесты используют отдельный JSON с реальными входными данными и проверяют `/info`, численный результат `/forward`, ошибки `422`, OpenAPI и граничные случаи предобработки. Внешние сервисы и парсер во время тестов не вызываются.

## Архитектура и интеграция с остальной командой

Поток `POST /forward`:

1. `app/api/prediction.py` принимает HTTP-запрос.
2. `app/schemas/prediction.py` проверяет JSON через Pydantic v2.
3. `app/dependencies.py` передает загруженный `PredictionService` через `Depends`.
4. `app/services/preprocessing.py` строит 40 признаков финальной модели.
5. `app/services/prediction.py` упорядочивает их по именам из `.cbm` и вызывает CatBoost.
6. Маршрут возвращает результат через `PredictionResponse`.
