# Разработка

Инструменты, структура проекта и правила работы с кодом.

## Стек

| Назначение | Инструмент | Комментарий |
| --- | --- | --- |
| Язык | Python 3.12+ | Используются `tomllib`, современные аннотации типов. |
| Проект и зависимости | [uv](https://docs.astral.sh/uv/), `pyproject.toml` | Один lock-файл `uv.lock`, виртуальное окружение создаётся автоматически. |
| Консольный интерфейс | `curses` (стандартная библиотека) | Без внешних зависимостей. Целевые платформы — Linux, macOS, WSL. |
| Тесты | `pytest`, `pytest-cov`, `hypothesis` | `hypothesis` — для свойств генератора и боевой логики. |
| Линтер и форматтер | `ruff` | |
| Проверка типов | `mypy --strict` | |
| CI | GitHub Actions | ruff, mypy, pytest при каждом push и pull request. |
| Документация | Markdown в `docs/`, docstrings | |
| Диаграммы | PlantUML, Excalidraw | Исходники — в `docs/diagrams/`, изображения — в `docs/images/`. |

## Структура проекта (план)

```text
pyproject.toml
src/roguelike/
    __main__.py          # точка входа: python -m roguelike
    app.py               # сборка зависимостей и запуск GameController
    controller/          # GameController, команды, игровой цикл, планировщик ходов
    domain/              # GameState, Level, GameMap, сущности, предметы, эффекты, FOV
    generation/          # LevelGenerator, RoomsLevelGenerator, FileLevelLoader
    content/             # ContentRegistry, загрузка и валидация TOML
    persistence/         # сериализация состояния, файлы сохранений и настроек
    ui/                  # UserInterface, CursesUserInterface, GameView
data/
    content/             # weapons.toml, armor.toml, potions.toml, mobs.toml
    levels/              # уровни, загружаемые из файла
tests/
    unit/
    integration/         # целые забеги через FakeUserInterface
docs/
```

Зависимости между пакетами направлены внутрь: `domain` не импортирует `ui`, `controller`, `persistence` и `curses`. Это обеспечивает тестируемость логики без терминала.

## Команды

```sh
uv sync                     # установить зависимости
uv run python -m roguelike  # запустить игру
uv run pytest               # тесты
uv run pytest --cov         # тесты с покрытием
uv run ruff check .         # линтер
uv run ruff format .        # форматирование
uv run mypy                 # проверка типов
```

## Непрерывная интеграция

Workflow `.github/workflows/ci.yml` запускается при push в `main` и на каждый pull request.

| Задача | Что проверяет |
| --- | --- |
| `Lint and types` | `ruff check` (замечания показываются прямо в diff pull request), `ruff format --check`, `mypy` в строгом режиме |
| `Tests (Python 3.12 / 3.13)` | `pytest` с покрытием на двух версиях Python |

Зависимости ставятся командой `uv sync --locked`: если `uv.lock` не соответствует `pyproject.toml`, сборка падает. После изменения зависимостей нужно закоммитить обновлённый `uv.lock`.

Перед push полезно прогнать то же самое локально:

```sh
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

## Стратегия тестирования

- **Модульные тесты** — правила движения, боя, инвентаря, экипировки, эффектов, поведения мобов, планировщика ходов.
- **Тесты свойств** (`hypothesis`) — для любого seed сгенерированный уровень связен: от старта достижимы руна и выход; предметы и мобы стоят на проходимых клетках.
- **Интеграционные тесты** — `FakeUserInterface` получает заранее заданную последовательность команд и собирает выведенные `GameView`. Так проверяются целые сценарии: подбор руны, переход на уровень, смерть, победа.
- **Воспроизводимость** — одинаковые seed и команды дают одинаковое итоговое состояние; сохранение с последующей загрузкой не меняет дальнейший ход игры.
- **Контент** — все файлы в `data/` проходят валидацию при загрузке; отдельный тест загружает весь реестр.


## Соглашения

- Стиль и форматирование — по `ruff`, имена — по PEP 8.
- Все публичные функции и классы аннотированы типами и имеют docstring.
- Интерфейсы оформляются через `typing.Protocol` (если важна структурная совместимость) или `abc.ABC` (если есть общая реализация).
- Значимые архитектурные решения фиксируются в `docs/architecture.md`, раздел 7.
- Ветки: `main` защищена, работа ведётся в отдельных ветках через pull request.
