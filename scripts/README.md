# scripts — скрипты проекта

Единственный список скриптов, их запуска и порядка сборки. Подробности каждого скрипта — в его докстринге (первые строки файла).

## Запуск

| Где | Команда |
|---|---|
| Редактор UE, скрипт | `python scripts/ue_run.py scripts/<x>.py` |
| Редактор UE, функция модуля | `python scripts/ue_run.py -c "import sys; sys.path.insert(0, 'D:/PskovKrom/scripts'); import importlib, <m>; importlib.reload(<m>); <m>.<f>(…)"` |
| Офлайн (numpy, rasterio…) | `.venv\Scripts\python scripts/<x>.py` |
| Планы и утилиты (чистый Python) | `python scripts/<x>.py` |
| Blender без окна | `python scripts/bl_run.py scripts/blender/<x>.py [-- аргументы]` |

- `ue_run` находит среди процессов проекта редактор (тот, у кого есть подсистемы редактора): команда уходит в него, даже когда рядом идёт рендер `UnrealEditor-Cmd -game`. Код возврата: 0 — скрипт отработал, 1 — ошибка в скрипте, 2 — редактор не найден.
- Строки лога скрипта (`[имя] …`) `ue_run` печатает в консоль. Работа на тиках редактора (`shot_krom`, `budget_krom`, рендер внутри редактора) кончается позже команды — её итог смотреть в `Krom/Saved/Logs/Krom.log`. Для отдельного процесса см. «Проверка облёта».
- Через `-c` вызываются функции модулей (в таблице — «модуль»); остальные скрипты собирают сцену уже при импорте.
- `D:/PskovKrom/scripts` в `-c` (здесь и в докстрингах) — путь основного клона. В другом клоне (например, `D:\PskovKrom-test` для D-045) ставить путь к его `scripts`: иначе его редактор импортирует модули основного, и их выходы (`REPO` считается от `__file__`) лягут в основной репозиторий.
- Python редактора живёт между запусками: модули из `scripts/` кешируются, после правки — `importlib.reload(<m>)`.
- Кириллица и знаки «→», «≈» в консоли Windows — с `PYTHONIOENCODING=utf-8` (bash: префикс команды; PowerShell: `$env:PYTHONIOENCODING = "utf-8"`). Без него офлайн-скрипты падают на `print`, `ue_run` заменяет такие знаки на «?».

## Агент в редакторе (UE 5.9, D-047)

1. **Движок.** Открыть `Krom/Krom.uproject` в UE 5.9. Если движок установлен вне `D:/Games/Epic Games/UE_5.9`, задать `UE_ROOT` до запуска скриптов. Из этой папки берутся Python редактора для `ue_run` и образцы деревьев для Blender.
2. **Соединение.** Встроенный Unreal MCP запускается с редактором на `http://127.0.0.1:8000/mcp`. Для второй копии задавать отдельный `-ModelContextProtocolPort=8019`. Сервер даёт доступ к Python без пароля, оставлять только на локальном адресе. Подключение клиента проверять списком инструментов, одного файла `.mcp.json` в корне для T3 Code недостаточно. Если в сессии нет инструментов Unreal, использовать `ue_mcp.py` ниже.
3. **Проверка цели.** Перед правками сверить версию, каталог проекта и уровень. Та же проверка при недоступном MCP через `python scripts/ue_run.py -c "import unreal as u; print(u.SystemLibrary.get_engine_version(), u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name())"`. Ожидаются 5.9, каталог текущего клона и `/Game/Krom/Maps/L_Krom.L_Krom`.
4. **Python через MCP.** Найти `PythonScriptingTools`, один раз прочитать `read_me`. Доступные методы и сигнатуры смотреть через `search_symbols` и `get_symbol`. В `execute_python` импорты идут в начале, результат возвращает последнее выражение, `print` пишет в журнал. Повторяемые действия хранить в скриптах проекта. Запуск файлов и проверка кода возврата — «Запуск».
5. **Снимок.** Вызвать `view_krom.view('oblique')` по образцу из «Запуск». Открыть уменьшенную копию снимка, проверить землю за Кромом и материалы. Для геометрии без Lumen есть `shot_krom`.
6. **Нагрузка.** Вызвать `budget_krom.start('oblique')`, дождаться нового законченного CSV в `Krom/Saved/Profiling/CSV`, затем `print(budget_krom.report())`. Сопоставлять время GPU, занятую видеопамять и её бюджет в одинаковых условиях. В фоне редактор сам ограничивает частоту кадров.

**Проверка MCP из PowerShell.** Команды идут прямо в редактор. Для копии добавить `--port 8019` после имени скрипта. Порт выбирает редактор независимо от текущего каталога.

```powershell
python scripts/ue_mcp.py | Select-String 'PythonScriptingTools|StatsToolset'
$py = 'editor_toolset.toolsets.python_scripting.PythonScriptingTools'
python scripts/ue_mcp.py "$py.read_me"
python scripts/ue_mcp.py "$py.search_symbols" '{"pattern":"get_engine_version|project_dir"}'
python scripts/ue_mcp.py "$py.get_symbol" '{"name":"Paths.project_dir"}'
python scripts/ue_mcp.py "$py.execute_python" '{"script":{"language":"Python","content":"(unreal.SystemLibrary.get_engine_version(), unreal.Paths.project_dir())"}}'
python scripts/ue_mcp.py PerfToolset.StatsToolset.GetFrameTimings
```

Готово, когда ответ Python указывает на текущий клон, а последняя команда вернула `gpuMs`. Для другого метода запросить схему через `--describe Набор.Метод`. Во встроенном клиенте MCP вызывать `call_tool` с отдельными `toolset_name` и `tool_name`. Полное имя в одном поле для Python в 5.9.0 даёт `not found`.

**Справка Epic** — [подключение MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor), [Python для агентов](https://dev.epicgames.com/documentation/unreal-engine/using-python-with-ai-agents-in-unreal-engine), [Codex внутри Unreal Assistant](https://dev.epicgames.com/documentation/unreal-engine/run-external-ai-agents-in-the-unreal-assistant-panel-in-unreal-engine). Последний вариант требует отдельного `codex-acp` и запускает свою сессию.

## Соглашения
- Акторы скрипта лежат в папке Outliner `Generated/<имя_скрипта>` (тег `generated:<имя_скрипта>` — AGENTS.md).
- Размеры в коде — метры; в uu (×100) переводит сам скрипт.
- API редактора — editor subsystems и `unreal.load_asset`: `EditorScriptingUtilities` в UE 5.8 deprecated (D-011).

## Первичная сборка (D-045)
В свежем клоне есть уровень `L_Krom` (в git — `L_Krom.umap`, `__ExternalActors__`, `__ExternalObjects__`) и все `refs/`. В уровне уже есть акторы: Landscape с 64 прокси, свет и акторы всех `Generated/*`, но их меши и материалы пустые — ассетов `Content/Krom/*` (кроме `Maps`), `SEQ_Flyover` и `build/` в git нет. Каждый скрипт заменяет свои акторы. После сборки `git status` показывает сотни изменений в `__External*__` и `L_Krom.umap` (акторы пересозданы): так и должно быть, в проверочном клоне их не коммитить. Шаги — по порядку, шаг готов, когда выполнен его критерий. «Первая» — шаг нужен при первой сборке и при правке его собственных входов, от рельефа он не зависит.

Замер UE 5.8.3 от 2026-09-27 на клоне с GitHub (коммит 549c32c, `D:\PskovKrom-test`): вся сборка — ≈35 мин, из них редактор — ≈25 (`heroes_krom` — 10). Время у шагов ниже — из этой проверки, ноутбук из AGENTS.md.

1. **Окружение** (один раз):

       git lfs pull
       git config core.hooksPath .githooks
       python -m venv .venv
       .venv\Scripts\python -m pip install -r scripts/requirements.txt

   Blender — по AGENTS.md (или путь в переменной `BLENDER`). Для `web_export.py` нужен ещё node/npx.
   Готово: `.venv\Scripts\python -c "import rasterio"` без ошибки; `refs/dem/heightmap_L_Krom.png` открывается как картинка, а не как текстовый указатель LFS.
   Текстуры `refs/textures/` приходят из git; `textures_fetch`, `leaf_atlas`, `water_normals` запускать только при их правке.
   Время: клон с LFS (≈1,6 ГБ) — 4 мин, venv и pip — 24 с.
   Редактор (шаг 4) можно открыть сразу после этого шага: пока он стартует и компилирует шейдеры, идут шаги 2 и 3. `build/` ему нужен только с `heights_krom`.

2. **Офлайн** (`.venv`), по порядку. Готово: код возврата 0 и выходной файл со свежим временем. Все семь — ≈3 мин.

   | Скрипт | Когда | Нужно до него | Выход | Время |
   |---|---|---|---|---|
   | `terrain_krom` | каждая | — | `build/terrain/heightmap_L_Krom.r16`, `build/terrain/water_pools.json`, `refs/dem/*` (в свежем клоне переписываются байт в байт, `git status` чистый) | 51 с |
   | `horizon_mesh` | первая | terrain_krom (стык по heightmap) | `build/horizon/horizon.json`, `*.bin`, `T_HorizonMask.png` | 11 с |
   | `roads_mesh` | каждая | terrain_krom (heightmap) | `build/roads/roads.json` | 64 с |
   | `trees_points` | каждая | terrain_krom (рельеф и маски) | `build/trees/points.json` | 27 с |
   | `city_mesh` | каждая | terrain_krom (heightmap) | `build/city/city.json` | 10 с |
   | `cemetery_points` | каждая | trees_points | `build/cemetery/points.json` | 7 с |
   | `furniture_points` | первая | — (только OSM) | `build/furniture/points.json` | 11 с |

3. **Blender**, после `terrain_krom`: `pskov_church` строит ограды храмов по heightmap. Каждый скрипт — отдельным запуском (bash):

       for s in cathedral belfry round_tower facet_tower paromenye chapels pskov_church krom_yard prikaz \
                pskovgu pozemskogo zapskovye lenina tree street_furniture cemetery landmarks finpark; do
         python scripts/bl_run.py scripts/blender/$s.py || echo "FAIL $s"; done

   Готово: ни одного `FAIL`; GLB героев лежат в `build/blender/` — `heroes_krom` импортирует всех героев плана и без любого из них остановится. Превью с камер фото строятся, только если в `build/` есть файлы восстановления камер (`views.json`, `solve.json`); выгрузке GLB они не нужны.
   Время: все 18 — 1,5 мин (`tree` 20 с, `pskov_church` 15 с, остальные 3–5 с); выход — 71 GLB в `build/blender/` и 9 в `build/finpark/`.

4. **Редактор.** Открыть `Krom\Krom.uproject` (PowerShell: `Start-Process "<UE>\Engine\Binaries\Win64\UnrealEditor.exe" "<клон>\Krom\Krom.uproject"`): `Content/Python/init_unreal.py` сам держит загруженным регион `LoadAll` (все 64 прокси Landscape). Готов, когда `python scripts/ue_run.py -c "import unreal; print(unreal.Paths.project_dir())"` печатает папку `Krom` своего клона (`ue_run` выбирает редактор своего клона) и загружены все 64 прокси. Если `LoadAll` был загружен при открытии, строки `[init_unreal]` в журнале может не быть. Первый запуск на машине, где основной проект уже открывался, — ≈3 мин (шейдеры в общем DDC); на чистой машине — до 10–20 мин.
   Дальше по порядку `python scripts/ue_run.py scripts/<x>.py`, по одному:

   | # | Скрипт | Когда | Почему здесь | Готово, когда в выводе | Время |
   |---|---|---|---|---|---|
   | 1 | `level_krom` | первая | свет, небо, объём `LoadAll` | `[level_krom] /Game/Krom/Maps/L_Krom: …, saved` (в клоне — `already open, light rebuilt, saved`) | 2 с |
   | 2 | `heights_krom` | каждая | создание или обновление Landscape, см. «Landscape» | `[heights_krom] done: 4068289 точек совпали, прокси 64` | — |
   | 3 | `horizon_krom` | первая | `T_HorizonMask` нужна `landscape_krom` | `[horizon_krom] done` | 36 с |
   | 4 | `materials_krom` | первая | `M_Krom<Ключ>`; `T_BuildingPlanks_D` нужна `landscape_krom` (настилы) | `[materials_krom] материалов …`; при первой сборке «слоты переназначены: нигде» — мешей ещё нет, стены и герои берут материалы сами | 23 с |
   | 5 | `landscape_krom` | каждая | материал земли, вода; `T_Ground*_D` нужны `roads_krom` и `gabions_krom` | `[landscape_krom] done` | 11 с |
   | 6 | `blockout_krom` | каждая | `M_Blockout` и `MI_BO_*` — материалы для ключей цвета без `M_Krom<Ключ>` | `[blockout_krom] done` | 13 с |
   | 7 | `walls_krom` | каждая | убирает коробки стен blockout | `[walls_krom] done` | 20 с |
   | 8 | `heroes_krom` | каждая | убирает примитивы blockout своих зданий | `[heroes_krom] done: 46 героев` | 10 мин |
   | 9 | `bridge_krom` | каждая | `M_KromConcrete`, `M_KromRailing` нужны `finpark_krom` | `[bridge_krom] done` | 31 с |
   | 10 | `gabions_krom` | каждая | после `heights_krom` и `landscape_krom` | `[gabions_krom] done` | 8 с |
   | 11 | `furniture_krom` | каждая | `SM_Furn_Bench`, `MI_KromLampGlow` нужны `finpark_krom` | `[furniture_krom] done` | 15 с |
   | 12 | `finpark_krom` | каждая | после мостов и малых форм | `[finpark_krom] done` | 41 с |
   | 13 | `trees_krom` | каждая | | `[trees_krom] done` | 2 мин |
   | 14 | `city_krom` | каждая | | `[city_krom] done` | 1,5 мин |
   | 15 | `roads_krom` | каждая | | `[roads_krom] done` | 3,5 мин |
   | 16 | `cemetery_krom` | каждая | `MI_BO_Ruin` от blockout | `[cemetery_krom] done` | 24 с |
   | 17 | `landmarks_krom` | каждая | | `[landmarks_krom] done` | 36 с |
   | 18 | `flyover_krom` | первая | `SEQ_Flyover` для `render_krom` | `[flyover_krom] /Game/Krom/Cinematics/SEQ_Flyover: …` | 4 с |

   `ue_run` ждёт конца скрипта без таймаута и печатает его строки разом в конце: `heroes_krom` молчит 10 мин. Агенту — таймаут команды не меньше 15 мин или фоновый запуск. Ход `heroes_krom` виден в `Krom.log` по строкам `Interchange start importing … build/blender/SM_*.glb`. Если клиент `ue_run` оборвался, скрипт в редакторе дорабатывает сам: ждать `[имя] done` в `Krom.log`, повторно не запускать — пока редактор занят, новые команды ждут.
   `AssetCheck: Error: … программная ссылка на несохранённый пакет` в `Krom.log` при первом сохранении уровня (`blockout_krom`) — проверка ассетов при сохранении, не сбой: внешние акторы сохраняются следом.

5. **Проверка.** Снимки (`-c`, путь к `scripts` своего клона — раздел «Запуск»): `view_krom.view('oblique')` → `media/renders/views/oblique.png`, `view_krom.view('oblique')`. Земля и здания без «шашечки» материалов, без дыр в земле, стены и герои на местах. В `Krom.log` нет `Failed to compile Material`, `LogPython: Error` и «нет … — сначала …».
   Итог проверки 2026-09-27 (549c32c) — ориентир для счёта акторов по папкам Outliner: всего 326; `heroes_krom` 46; `city_krom` 60 клеток (960 зданий); `roads_krom` 62 клетки (306 424 треугольника); `trees_krom` 7761 в 6 HISM; `furniture_krom` 279 в 4 HISM; `cemetery_krom` 2975 в 8 HISM; `finpark_krom` 10 акторов, 25 инстансов; `landmarks_krom` 7; `walls_krom` 22; `blockout_krom` 10 — остаток после `walls_krom` и `heroes_krom`; Landscape и 64 прокси, `is_spatially_loaded` ни у одного. «Мимо Landscape» у `finpark_krom` 1 и у `trees_krom` 11 — как в основном проекте.
6. По желанию: `cameras_krom` (ракурсы `CAM_*` и их снимки), `web_export.py` (веб-сцена, редактор не нужен).

## После правки рельефа
Самая частая пересборка: правки `terrain_krom.py`, `osm_layers.py` и планов, которые он читает.

1. Офлайн: `terrain_krom` → `roads_mesh` → `trees_points` → `city_mesh` → `cemetery_points`. Готово — выходы из таблицы шага 2.
   Менялся край Landscape — ещё `horizon_mesh` → (редактор) `horizon_krom`. `furniture_points` рельеф не читает: высоту малым формам даёт трасса `furniture_krom`.
2. Blender: менялась земля под оградами храмов генератора — `python scripts/bl_run.py scripts/blender/pskov_church.py`, потом `heroes_krom`.
3. Редактор: `heights_krom` (ждать `[heights_krom] done` в `Krom.log`) → `landscape_krom` → `blockout_krom` → `walls_krom` → `heroes_krom` → `bridge_krom` → `gabions_krom` → `furniture_krom` → `finpark_krom` → `trees_krom` → `city_krom` → `roads_krom` → `cemetery_krom` → `landmarks_krom`. Готово — `[имя] done` у каждого.
   `blockout_krom`, `walls_krom`, `heroes_krom` нужны, когда земля менялась под стенами или героями.

## Скрипты

### Редактор (ue_run)
| Скрипт | Что делает | Входы → выходы |
|---|---|---|
| `level_krom.py` | уровень `L_Krom`: солнце, небо, облака, дымка, PostProcess, регион загрузки `LoadAll` | пресет `light_krom.DEFAULT` → `/Game/Krom/Maps/L_Krom` |
| `heights_krom.py` | создание Landscape, импорт и сверка всех высот | `build/terrain/heightmap_L_Krom.r16` → Landscape и 64 прокси |
| `horizon_krom.py` | кольцо горизонта: земля и вода за краем Landscape, материал по маске WorldCover | `build/horizon/*` → `/Game/Krom/Environment/Horizon` |
| `materials_krom.py` | материалы зданий по ключам цвета, переназначение слотов мешей Architecture | `refs/textures/textures.json` («buildings») → `/Game/Krom/Materials/Buildings`, `/Game/Krom/Architecture/Textures` |
| `landscape_krom.py` | материал Landscape по двум маскам покрытия, вода на урезе и выше плотины | `refs/dem/*mask*`, `refs/textures`, `build/terrain/water_pools.json`, `build/horizon/horizon.json` → `/Game/Krom/Environment/{Terrain,Water}`, `/Game/Krom/Materials/Terrain` |
| `blockout_krom.py` | blockout из примитивов для зданий без героя и участков стен без меша | `krom_plan` → `/Game/Krom/Blockout` (`M_Blockout`, `MI_BO_*`, `SM_BO_*`) |
| `walls_krom.py` | стены Крома, Довмонтова и Окольного города: меш на участок, земля трассой | `krom_plan`, `okolny_plan`, `wall_mesh` → `/Game/Krom/Architecture/Walls` |
| `heroes_krom.py` | герои из Blender: импорт, материалы по слотам, установка на землю по плану | `build/blender/*.glb`, `krom_plan` → пути `Building.hero` в `/Game/Krom/Architecture` |
| `bridge_krom.py` | мосты через Великую и Пскову: плита, балки, опоры, перила, фонари | OSM (`BRIDGES`) → `/Game/Krom/Environment/Bridges`, `/Game/Krom/Materials/Bridges` |
| `gabions_krom.py` | габионы левого берега Псковы: подпорная стенка у тропы, земля трассой | Landscape, `T_GroundRiprap_D` → `SM_Gabions_Pskova`, `M_KromGabion` |
| `furniture_krom.py` | фонари, скамейки, урны HISM по точкам; модуль: `lights(True)` — вечерний свет | `build/furniture/points.json`, `build/blender/SM_Furn_*.glb` → `/Game/Krom/Environment/Furniture`, `/Game/Krom/Materials/Furniture` |
| `finpark_krom.py` | Финский парк и плотина на Пскове: модели по плану, фонари и скамейки HISM | `finpark_plan`, `build/finpark/*.glb`, `SM_Furn_Bench` → `/Game/Krom/Environment/FinPark` |
| `trees_krom.py` | деревья и кусты HISM по точкам, материалы коры и листвы | `build/trees/points.json`, `build/blender/SM_Tree_*.glb`, `refs/textures/leaves` → `/Game/Krom/Environment/Trees`, `/Game/Krom/Materials/Trees` |
| `city_krom.py` | рядовая застройка мешами клеток: фасады, стёкла, кровли | `build/city/city.json` → `/Game/Krom/Environment/City`, `/Game/Krom/Materials/City` |
| `roads_krom.py` | дороги и дорожки мешами клеток поверх Landscape, разметка материалом | `build/roads/roads.json`, `refs/textures` («roads») → `/Game/Krom/Environment/Roads`, `/Game/Krom/Materials/Roads` |
| `cemetery_krom.py` | Мироносицкое кладбище: надгробия и звенья ограды HISM по точкам | `build/cemetery/points.json`, `build/blender/SM_Cem_*.glb` → `/Game/Krom/Environment/Cemetery` |
| `landmarks_krom.py` | памятные знаки и памятники по плану, высота трассой | `landmarks_plan`, `build/blender/SM_Mark_*.glb` → `/Game/Krom/Environment/Landmarks` |
| `flyover_krom.py` | облёт: камера по опорным точкам `WAYPOINTS`; `storyboard()` — раскадровка | → `/Game/Krom/Cinematics/SEQ_Flyover`, `CAM_Flyover` |
| `cameras_krom.py` | ракурсы-кандидаты `CAM_*` на высоте глаз и их снимки | REFERENCES «Ракурсы-кандидаты» → `CAM_*`, `media/renders/shots/cam_*.png`; сбрасывает очередь `shot_krom` — свои снимки ставить после него |
| `hello_krom.py` | smoke test: куб в начале координат, стрелки на север и восток | → акторы `generated:hello_krom` |
| `palette_krom.py` | модуль: палитра `MPC_KromPalette`, вода `M_KromWater`, импорт текстур, узлы материалов | `krom_plan.COLORS`, `refs/textures/water` → `collection()` обновляет цвета на месте |
| `light_krom.py` | модуль: пресеты времени суток — `apply('day' / 'dawn' / 'sunset')` | акторы `level_krom` → их свойства (сохранить уровень — `save=True`) |
| `shot_krom.py` | модуль: снимок SceneCapture без Lumen для проверки геометрии, асинхронно | `shot(имя)`, `shot_photos()`, ракурсы `VIEWS` → `media/renders/shots/<имя>.png` |
| `view_krom.py` | модуль: снимок вьюпорта с Lumen и облаками, синхронно; `clouds(True)` | `view(имя)` → `media/renders/views/<имя>.png` |
| `budget_krom.py` | модуль: замер GPU и видеопамяти CSV-профайлером — `start()`, потом `report()` | → `Krom/Saved/Profiling/CSV`, медианы кадра |
| `render_krom.py` | модуль: рендер отрезка облёта через MRQ в MP4 — `preview()`, `render()`, `status()` | `SEQ_Flyover` → `media/renders/movies/<name>/<name>.mp4` |

### Офлайн (.venv)
| Скрипт | Что делает | Входы → выходы |
|---|---|---|
| `terrain_krom.py` | рельеф Landscape: FABDEM, берега OSM, местные правила → heightmap и маски покрытия | `refs/dem/fabdem_krom.tif`, `refs/osm`, планы → `refs/dem/heightmap_L_Krom.{png,json}`, `ground_mask{,2}_L_Krom.png`, `build/terrain/*`, превью `media/renders/terrain` |
| `horizon_mesh.py` | кольцо горизонта: сетка FABDEM с кривизной Земли, вода, маска WorldCover | `refs/dem/fabdem_horizon.tif`, `refs/landcover/worldcover_horizon.tif`, heightmap → `build/horizon` |
| `roads_mesh.py` | дороги, тротуары, дорожки, лестницы, «зебры» из OSM: элементы и меши клеток | `refs/osm`, heightmap → `build/roads/roads.json` + превью; `corridors()` — для `terrain_krom` |
| `trees_points.py` | точки деревьев и кустов на Landscape: OSM и WorldCover, с исключениями | `refs/osm`, `refs/dem`, `refs/landcover` → `build/trees/points.json` + превью |
| `city_mesh.py` | рядовая застройка из OSM с фасадным генератором, меши клеток | `refs/osm`, heightmap, `facade_rules` → `build/city/city.json`; `--glb` — клетки ещё и в GLB |
| `cemetery_points.py` | точки надгробий и звеньев ограды Мироносицкого кладбища | `refs/osm`, `build/trees/points.json` → `build/cemetery/points.json` + превью |
| `furniture_points.py` | точки фонарей, скамеек, урн вдоль дорожек: OSM и правила по фото | `refs/osm` → `build/furniture/points.json` + превью |
| `textures_fetch.py` | тайловые текстуры Poly Haven (CC0, 2K) и их средние цвета | сеть → `refs/textures/polyhaven`, `refs/textures/textures.json` |
| `leaf_atlas.py` | процедурный атлас листвы и кора Poly Haven для деревьев | → `refs/textures/leaves/T_LeafAtlas_{D,N}.png`, `refs/textures/trees.json` |
| `water_normals.py` | бесшовная карта нормалей ряби для `M_KromWater` | → `refs/textures/water/T_WaterRipples_N.png`, `water.json` |
| `photo_refs.py` | фото Commons со свободными лицензиями и пары «фото / модель» | `fetch` → `refs/photos/commons` + манифест; `compare` (после `shot_photos()`) → `media/renders/compare` |
| `web_export.py` | лёгкая сцена для веб-просмотрщика three.js, без редактора | `build/*`, `refs/textures`, `web/` → `build/web` (node/npx; `--no-npx` — без сжатия) |

### Планы (чистый Python)
Данные и общие модули без `unreal` и `bpy`; их импортируют скрипты других групп. Запуск `python scripts/<x>.py` — самопроверка или сверка с OSM.

| Скрипт | Что делает | Входы → выходы |
|---|---|---|
| `krom_plan.py` | план Крома и Довмонтова города: башни, участки стен, здания, цвета `COLORS` | REFERENCES → числа всем скриптам |
| `okolny_plan.py` | стена Окольного города по Великой к югу от Ольгинского моста: участки `WallRun` | OSM, REFERENCES → `scene_runs()` для `walls_krom`, `trees_points`, `web_export` |
| `yard_plan.py` | Дом причта, Пороховые погреба, Консистория: габариты, оси, контуры | → `krom_plan.buildings()`, `blender/krom_yard.py` |
| `prikaz_plan.py` | Приказные палаты: габариты, крыльцо, высоты, ось | → `krom_plan.prikaz_palaty()`, `blender/prikaz.py` |
| `pskovgu_plan.py` | главный корпус ПсковГУ и корпус на Поземского, 6 | → `krom_plan.buildings()`, `blender/pskovgu.py` |
| `pozemskogo_plan.py` | герои Запсковья, партия 2: Поземского, 8, 6А, 10, 24 | → `krom_plan.buildings()`, `blender/pozemskogo.py` |
| `zapskovye_plan.py` | первый ряд Запсковья, партия 1: Советская наб., 4, 6, 1/2 и Поземского, 5 | → `krom_plan.buildings()`, `blender/zapskovye.py` |
| `lenina_plan.py` | площадь Ленина: библиотека Василева и «Центр семьи» | → `krom_plan.buildings()`, `blender/lenina.py` |
| `finpark_plan.py` | Финский парк и плотина: что, где и как по высоте ставить | → `finpark_krom`, `blender/finpark.py`; в `.venv` — `build/finpark_refs/plan.png`, `pool_ring.json` |
| `landmarks_plan.py` | памятные знаки: точка, азимут лица, отсчёт высоты | → `landmarks_krom`, `blender/landmarks.py` |
| `facade_rules.py` | стили рядовой застройки: класс здания, окна, цоколь, палитры стен и кровель | → `city_mesh` |
| `osm_layers.py` | слои OSM, классы покрытия земли, ширина и покрытие дорожек, площади | `refs/osm` → `terrain_krom`, `roads_mesh`, `furniture_points` |
| `wall_mesh.py` | геометрия стены участка по высотам земли, без булевых операций | → `walls_krom`, `bridge_krom`, `web_export` |
| `krom_geo.py` | широта/долгота → метры проекта (D-013), разбор выгрузок OSM | `refs/osm` → всем скриптам |

### Blender (bl_run)
Выгрузка — `build/blender/`, превью — `media/renders/blender/`, если в строке не сказано иное. `-- <ключ>` — одна модель (ключи — в докстринге).

| Скрипт | Что делает | Входы → выходы |
|---|---|---|
| `bl_krom.py` | модуль: геометрия в осях здания, выгрузка GLB, превью | → его импортируют все скрипты группы |
| `hello_axes.py` | smoke test конвейера Blender → glTF → UE: метки по осям | → `SM_AxisTest.glb` |
| `cathedral.py` | Троицкий собор | `krom_plan.TRINITY` → `SM_TrinityCathedral.glb` |
| `belfry.py` | колокольня Троицкого собора | `krom_plan.BELFRY` → `SM_TrinityBelfry.glb` |
| `round_tower.py` | круглые башни Крома с тёсовым шатром и сторожевой вышкой | `krom_plan.RoundTowerPlan` → `SM_<Башня>.glb` |
| `facet_tower.py` | гранёные башни: Довмонтова, Власьевская, Рыбницкая | `krom_plan.FacetTowerPlan` → `SM_<Башня>.glb` |
| `paromenye.py` | церковь Успения с Пароменья и её звонница | `krom_plan.PAROMENYE*` → `SM_Paromenye.glb`, `SM_ParomenyeBelfry.glb` |
| `chapels.py` | часовни у Ольгинского моста: Анастасии, Ольгинская | `krom_plan.CHAPELS` → `SM_Chapel_<key>.glb` |
| `pskov_church.py` | генератор «псковского храма»: храмы, звонницы, ограды с воротами | `krom_plan.CHURCHES`, `refs/dem/heightmap_L_Krom.png` → `SM_<key>.glb` |
| `krom_yard.py` | Дом причта, Пороховые погреба, Консистория | `yard_plan` → 3 GLB, превью `build/yard/renders` |
| `prikaz.py` | Приказные палаты | `prikaz_plan` → `SM_PrikazPalaty.glb`, превью `build/prikaz/renders` |
| `pskovgu.py` | корпуса ПсковГУ | `pskovgu_plan` → 2 GLB, превью `build/pskovgu/renders` |
| `pozemskogo.py` | герои Запсковья, партия 2 | `pozemskogo_plan` → 4 GLB, превью `build/pozemskogo/renders` |
| `zapskovye.py` | герои Запсковья, партия 1 | `zapskovye_plan` → 4 GLB, превью `build/zapskovye/renders` |
| `lenina.py` | библиотека Василева и «Центр семьи» на площади Ленина | `lenina_plan` → 2 GLB, превью `build/lenina/renders` |
| `tree.py` | деревья и кусты: ветви трубками, листва карточками по скелетам PVE | скелеты плагина движка PVE, `refs/textures/trees.json` → `SM_Tree_*.glb`, `trees_report.json` |
| `street_furniture.py` | фонари, скамейка, урна | → `SM_Furn_*.glb`, `furniture_report.json` |
| `cemetery.py` | надгробия и звено ограды кладбища | → `SM_Cem_*.glb`, `cemetery_report.json` |
| `landmarks.py` | памятные знаки и памятники по фото | `landmarks_plan` → `SM_Mark_*.glb`, `landmarks_report.json` |
| `finpark.py` | плотина, лестницы, мостики, «корабль», фонарь Финского парка | `finpark_plan` → `build/finpark/SM_FinPark_*.glb`, превью `build/finpark_refs/renders` |

### Утилиты
| Скрипт | Что делает | Входы → выходы |
|---|---|---|
| `ue_mcp.py` | локальный клиент Unreal MCP 5.9, см. «Агент в редакторе» | имя инструмента и параметры JSON → ответ редактора |
| `ue_run.py` | файл или `-c "код"` — в открытый редактор через Remote Execution | `UE_ROOT` → вывод скрипта, код 0 / 1 / 2 |
| `bl_run.py` | скрипт Blender без окна, `--factory-startup` | `BLENDER` → код 0 / 1 / 2 (2 — Blender не найден) |
| `flyover_pick.py` | два коротких ролика для показа без подсказок и сверка освещения | два сентябрьских MP4 v2.1 из `media/progress` → `media/renders/pick` |
| `check_text.py` | управляющие символы и битый UTF-8 в текстовых файлах; хук `pre-commit` | индекс git (`--all` — все файлы) → код 1 и список нарушений |

## Выбор ролика M6

1. Запустить `python scripts/flyover_pick.py` из корня проекта. Нужны исходные ролики из Git LFS, `ffmpeg` с libx264 и drawtext, `ffprobe`. Редактор не нужен.
2. В `media/renders/pick` проверить `01.mp4` (день), `02.mp4` (закат) и `compare.jpg`. В обоих роликах одинаковый монтаж без подписей, по 576 кадров при 24 кадрах/с. Отрезки задаёт `CUTS` в скрипте.
3. Для проверки узнаваемости показать зрителю один MP4 до показа сравнения. Спросить «Что за место и по чему ты его узнал?» и записать первый ответ в итог сессии. Сравнение света показать после ответа.

## Проверка облёта в отдельном процессе (D-042)

1. Проверить, что открыт нужный `L_Krom` и очередь Movie Render Queue пуста. `render_krom` заменяет задания в очереди. Процесс читает с диска сохранённые свет и облака. Пример для дневной сцены без облаков, с новым именем выходного файла на каждый запуск:

   ```powershell
   python scripts/ue_run.py -c "import sys, time; sys.path.insert(0,'D:/PskovKrom/scripts'); import render_krom as r; r.render('check_' + str(time.time_ns()),0,8,preset='day',res=(1280,720),temporal=1,warmup=8,clouds=False,overrides=False,separate=True)"
   ```

2. Дождаться выхода `UnrealEditor-Cmd` и строки `Movie Pipeline completed` в новом журнале из `Krom/Saved/Logs` (обычно `Krom_2.log`). До завершения MP4 может быть пустым. Для превью в журнале не должно быть `Applying Game Override`, для финального качества эта строка ожидается. В обоих случаях MCP остаётся у редактора.
3. Проверить MP4 из `media/renders/movies/<имя>/` через `ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_read_frames <файл>`. Для примера ожидаются 1280 × 720, 24 кадра/с и 192 кадра. Проверить землю за Кромом с первого кадра, берег, материалы и отсутствие `Failed to compile Material` в журнале.

## Landscape: создание и обновление
1. Подготовить `build/terrain/heightmap_L_Krom.r16` через `terrain_krom.py`. Это те же 16-битные значения, что в PNG для остальных генераторов.
2. Открыть `L_Krom` с загруженным `LoadAll`, остановить игру, сохранить свои правки. При несохранённых пакетах импорт остановится до изменений. Запустить `python scripts/ue_run.py scripts/heights_krom.py`. Если Landscape отсутствует, скрипт создаёт его с центром у собора, 16 × 16 компонентами по 2 × 2 секции и 63 квадратами в секции.
3. Дождаться `[heights_krom] done` в выводе команды. Скрипт проверяет 64 прокси, сверяет объединённые высоты с исходным файлом побайтно и отключает выгрузку дальних прокси при рендере (D-042). В UE 5.9.0 даже чтение объединённых высот помечает все 64 прокси изменёнными. После сверки скрипт сохраняет их. При расхождении проверить базовый слой `Layer`, разрешение 2017 × 2017 и загрузку региона. Дальше — «Первичная сборка» или «После правки рельефа».

## Blender → UE: оси и слоты
Импорт `.glb` — `AssetImportTask` (Interchange): StaticMesh с Nanite и MaterialInstance на каждый материал Blender, слоты названы по материалам — по имени слота скрипты UE назначают материалы. Оси: Blender (x, y, z) м → UE (100x, −100y, 100z) см, поэтому точка здания (u, v, z) в Blender — (u, −v, z) (`bl_krom`). Проверено импортом `SM_AxisTest`: bbox (−100, −350, 0)…(550, 100, 500).
