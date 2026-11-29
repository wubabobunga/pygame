# Два слоя

Пиксельный платформер на Python и pygame-ce. После последней пары студент пытается выбраться из корпуса. Переключайся между обычным и обратным слоями, чтобы находить новые проходы, обходить тени и добраться до ворот. В игре семь локаций и несколько концовок.

## Требования

- **Python 3.14.x** — рекомендуемая версия. На macOS запуск проверен на виртуальном дисплее с Python **3.14.7** и **pygame-ce 2.5.8**. Для Linux можно начать с Python **3.10–3.14** из репозитория дистрибутива. [Требования pygame-ce 2.5.8](https://pypi.org/project/pygame-ce/2.5.8/)
- **pygame-ce >= 2.5.6, < 3** — зависимость уже указана в [requirements.txt](requirements.txt). Команды ниже установят её автоматически. В коде она импортируется как `pygame`.
- Для игры нужна графическая сессия. Игра запускается в полноэкранном режиме.

## Установка и запуск

Скачай или распакуй проект целиком. Открой терминал в папке, где лежат `main.py`, `requirements.txt` и `assets/`. Команды установки создают локальное окружение `.venv` и сразу вызывают его интерпретатор, поэтому активация окружения необязательна.

### macOS

Установи **Python 3.14.x** с [python.org](https://www.python.org/downloads/macos/). После установки открой новый терминал и выполни:

```bash
python3.14 --version
python3.14 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python main.py
```

### Windows (PowerShell)

Установи [Python Install Manager](https://www.python.org/downloads/windows/) и открой новое окно PowerShell. Команда `pymanager install 3.14` устанавливает Python 3.14. Если он уже установлен, начни с проверки версии.

```powershell
pymanager install 3.14
py -V:3.14 --version
py -V:3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Если `py` недоступна, но `python --version` показывает 3.14.x, создай окружение командой `python -m venv .venv`, затем выполни последние две строки. [Документация Python для Windows](https://docs.python.org/3.14/using/windows.html)

### Linux

На Ubuntu или Debian при необходимости установи Python и поддержку `venv`. На другом дистрибутиве используй его пакетный менеджер. [Руководство Ubuntu по настройке Python](https://ubuntu.com/developers/docs/howto/python-setup/)

```bash
sudo apt update
sudo apt install python3 python3-venv
```

Проверь версию и выполни команды из папки игры:

```bash
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python main.py
```

Если Python 3.14 установлен отдельно, можно создать окружение через `python3.14 -m venv .venv`.

### Повторный запуск и работа с окружением

После установки достаточно выполнить последнюю команду из раздела для своей ОС. Если удобнее вызывать просто `python`, сначала активируй окружение. [Документация по venv](https://docs.python.org/3.14/library/venv.html)

| Терминал | Команда активации |
| --- | --- |
| macOS или Linux, bash/zsh | `source .venv/bin/activate` |
| Windows, PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Windows, cmd | `.venv\Scripts\activate.bat` |

В активном окружении игра запускается через `python main.py`. Команда `python --version` показывает версию интерпретатора, `python -m pip show pygame-ce` — установленную версию зависимости, а `deactivate` завершает работу в окружении.

При ошибке `ModuleNotFoundError: No module named 'pygame'` используй команду с интерпретатором из `.venv` для своей ОС. Если ошибка повторится, выполни шаг установки зависимостей. При `permission denied` после попытки запустить `main.py` напрямую передай файл интерпретатору. В папке игры на macOS и Linux команда выглядит так:

```bash
./.venv/bin/python main.py
```

После запуска нажми **F11**, чтобы перейти в оконный режим.

Если PowerShell блокирует `Activate.ps1`, используй прямую команду `.\.venv\Scripts\python.exe main.py`. Если после переноса проекта или смены версии Python окружение перестало запускаться, переименуй старую папку `.venv` и повтори команды установки.

## Управление

| Клавиши | Действие |
| --- | --- |
| A / D или ← / → | Движение |
| Пробел | Прыжок |
| Q | Смена слоя |
| E | Взаимодействие |
| R | Возврат к контрольной точке |
| Esc | Поставить игру на паузу, продолжить с паузы или вернуться в меню с экрана концовки |
| F11 | Переключение полноэкранного и оконного режима |
| ↑ / ↓ и Enter или мышь | Управление в меню |

## Структура проекта

| Путь | Назначение |
| --- | --- |
| `main.py` | Точка входа |
| `game/` | Игровой цикл, механики и интерфейс |
| `game/maps.py` | Данные локаций и размещение объектов |
| `assets/` | Фоны, спрайты и текстуры |
| `requirements.txt` | Зависимости Python |
