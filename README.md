# Лабораторная работа 3 - Веб-скрапинг и обработка данных

Воспроизводимый скрапер учебного каталога организаций: две независимые реализации
(**requests + BeautifulSoup** и **Scrapy**), проверка качества данных, эксперимент
с `ThreadPoolExecutor` и `multiprocessing`, обогащение аналитической витрины из лабораторной II.

Подробное описание результатов, таблица селекторов, измерения и выводы - в [`results/report.md`](results/report.md).

## Структура проекта

```
.
├── README.md
├── requirements.txt
├── lab_3.ipynb                  # основной ноутбук: этапы A–F
├── run_all.py                   # файл запуска
├── src/
│   ├── bs_scraper.py            # requests + BeautifulSoup: загрузка, парсинг, пагинация, журнал ошибок
│   ├── catalog_spider.py        # Scrapy Spider
│   ├── utils.py                 # нормализация, дедупликация, объединение результатов двух скраперов
│   ├── benchmark_io.py          # I/O: последовательно / ThreadPoolExecutor(2) / ThreadPoolExecutor(4)
│   └── benchmark_cpu.py         # CPU: последовательно / multiprocessing.Pool(2) / ProcessPoolExecutor(2)
├── starter/
│   ├── data/organizations.csv   # исходный список организаций (лабораторная II)
│   └── lab3/
│       ├── make_catalog.py      # генератор учебного сайта
│       └── delay_server.py      # локальный сервер с фиксированной задержкой
├── site/                        # сгенерированный учебный сайт (index.html, page2/3.html, org/*.html, robots.txt)
├── data/
│   ├── raw/                     # catalog_bs.csv, catalog_scrapy.jsonl
│   └── processed/               # data_mart.csv (вход из лаб. II), catalog_clean.csv, data_mart_web.csv
└── results/                     # selectors.md, журналы ошибок, quality_report.csv, benchmark.*, report.md
```

## Установка

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Все команды ниже выполняются **из корня проекта** - пути к `data/`, `results/` и `site/` относительные.

## Быстрый запуск (порядок важен)

Нужны два терминала: в первом работает сервер, во втором - всё остальное.

**1. Учебный сайт.** Папка `site/` уже есть в проекте. При необходимости её можно пересоздать
(генератор использует фиксированный `seed=42`, результат детерминирован):

```bash
python starter/lab3/make_catalog.py
```

**2. Сервер с задержкой 0,12 с** (терминал 1, держать запущенным):

```bash
python starter/lab3/delay_server.py
```

Проверка: <http://127.0.0.1:8765/index.html> и <http://127.0.0.1:8765/robots.txt>.

**3. Scrapy-скрапер** (терминал 2):

```bash
scrapy runspider src/catalog_spider.py -O data/raw/catalog_scrapy.jsonl
```

Результат: `data/raw/catalog_scrapy.jsonl` (флаг `-O` перезаписывает файл) и журнал
`results/scraping_errors_scrapy.csv`. Спайдер нужно запускать отдельным процессом, а не из ноутбука
(реактор Twisted нельзя перезапустить внутри Jupyter).

**3. Полный цикл с BeautifulSoup и Scrapy** (терминал 2):

```bash
python run_all.py
```

Результат: `data/raw/catalog_bs.csv` и журнал `results/scraping_errors.csv`.

**4. Ноутбук** (терминал 2):

```bash
jupyter lab lab_3.ipynb
```

Меню **Kernel → Restart Kernel and Run All Cells**. Ячейки Этапа C читают файлы,
созданные на шаге 3, поэтому Scrapy должен быть запущен до ноутбука.
Весь ноутбук выполняется примерно за минуту (из них ≈ 35 с занимает I/O-эксперимент).

Запуск без интерфейса:

```bash
jupyter nbconvert --to notebook --execute --inplace lab_3.ipynb
```

## Что запускается на каждом этапе

| Этап | Где выполняется | Результат |
|---|---|---|
| A. Исследование ресурса | `lab_3.ipynb`, `bs_scraper.scrape_page` | `results/selectors.md` |
| B. requests + BeautifulSoup | `lab_3.ipynb`, `src/bs_scraper.py` | `data/raw/catalog_bs.csv`, `results/scraping_errors.csv`, `results/data_quality_issues.csv` |
| C. Scrapy | `scrapy runspider src/catalog_spider.py ...` | `data/raw/catalog_scrapy.jsonl`, `results/scraping_errors_scrapy.csv` |
| D. Проверка и подготовка | `lab_3.ipynb`, `src/utils.py` | `data/processed/catalog_clean.csv`, `results/quality_report.csv` |
| E1. I/O-эксперимент | `lab_3.ipynb` → `src/benchmark_io.py` | строки I/O в `results/benchmark.csv`, `results/benchmark_io.png` |
| E2. CPU-эксперимент | `lab_3.ipynb` → `src/benchmark_cpu.py` | строки CPU в `results/benchmark.csv`, `results/benchmark_cpu.png` |
| F. Обогащение витрины | `lab_3.ipynb` | `data/processed/data_mart_web.csv`, `results/publications_by_sector.png` |

Эксперименты запускаются из ноутбука. Функции `src/benchmark_cpu.py` находятся на верхнем уровне модуля,
поэтому `multiprocessing` корректно работает и в Jupyter на Windows (метод запуска процессов `spawn`).

## Автоматические проверки

Четыре проверки (уникальность `org_id`, отсутствие отрицательных `reports_count`, ISO-даты,
совпадение полей двух скраперов для общих `org_id`) выполняются через `assert` в ноутбуке (Этап D);
итог записывается в `results/quality_report.csv` со статусами `passed` / `failed`.


## Воспроизводимость

- Сайт генерируется детерминированно (`seed=42`), а задержка сервера фиксирована.
- Повторный прогон BeautifulSoup-ветки даёт тот же `catalog_bs.csv`; меняются только временные метки.
- Результаты скраперов сравниваются автоматически: расхождений по общим `org_id` нет.
- Для I/O-эксперимента перед сравнением времени проверяется, что все режимы и все запуски получили
  одинаковые наборы URL и одинаковое содержимое страниц.
- Время в экспериментах зависит от машины (число ядер, ОС), поэтому абсолютные значения у других людей будут отличаться.
