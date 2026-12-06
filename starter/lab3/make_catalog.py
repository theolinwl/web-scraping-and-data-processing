from datetime import date, timedelta
import random
import pandas as pd
import argparse
from pathlib import Path


def load_organizations(file_path):
    df = pd.read_csv(file_path)

    return df


def make_output_directories(output_path):
    output_path = Path(output_path)

    output_path.mkdir(parents=True, exist_ok=True)
    (output_path / 'org').mkdir(exist_ok=True)

    return output_path


def create_card(org, catalog_filename):
    return f"""
    <article class="org-card" data-org-id="{org['org_id']}">
        <h2>{org['org_name']}</h2>
        <p class="sector">{org['sector']}</p>
        <p class="city-id">Город: {org['city_id']}</p>
        <a href="/org/{org['org_id']}.html?from={catalog_filename}">
            Подробнее
        </a>
    </article>
    """


def create_catalog_page(orgs, page_number, total_pages):
    cards = '\n'.join(
        create_card(org, 'index.html' if page_number == 1
                    else f'page{page_number}.html')
        for _, org in orgs.iterrows()
    )

    if page_number == 1:
        duplicate_org = orgs[orgs['org_id'] == 9]
        if not duplicate_org.empty:
            cards += create_card(duplicate_org.iloc[0], 'index.html')

    next_page = ''

    if page_number < total_pages:
        next_page = f"""
        <a class="next" rel="next"
           href="page{page_number + 1}.html">
            Следующая страница
        </a>
        """

    prev_page = ''
    if page_number > 1:
        prev_filename = (
            'index.html' if page_number == 2
            else f'page{page_number - 1}.html'
        )
        prev_page = f"""
        <a class="prev" href="/{prev_filename}">
            Предыдущая страница
        </a>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Каталог организаций</title>
        <link rel="stylesheet" href="/styles.css">
    </head>
    <body>
        <h1>Каталог организаций</h1>

        <main>
            {cards}
        </main>

        <nav>
            {prev_page}
            {next_page}
        </nav>
    </body>
    </html>
    """


def generate_catalog(df, output_path, page_size=20):
    total_pages = (len(df) + page_size - 1) // page_size

    for page_number in range(1, total_pages + 1):
        start = (page_number - 1) * page_size
        end = start + page_size

        orgs_page = df.iloc[start:end]

        catalog_html = create_catalog_page(orgs_page, page_number, total_pages)

        filename = (
            "index.html" if page_number == 1 else f"page{page_number}.html"
        )
        with open(output_path / filename, 'w', encoding='utf-8') as f:
            f.write(catalog_html)

    print(f'Создано страниц каталога: {total_pages}')


descriptions_by_sector = {
    "IT": [
        "Разрабатывает программное обеспечение и цифровые продукты",
        (
            "Предоставляет услуги по разработке корпоративных "
            "информационных систем"
        ),
        "Занимается внедрением облачных решений и автоматизацией бизнеса",
        "Разрабатывает инструменты анализа и обработки данных",
        "Предоставляет услуги в области информационной безопасности"
    ],

    "Finance": [
        "Предоставляет финансовые и инвестиционные консультации",
        "Занимается разработкой решений для банковского сектора",
        "Оказывает услуги по финансовому анализу и планированию",
        "Развивает цифровые финансовые сервисы",
        "Предоставляет услуги бухгалтерского и налогового сопровождения"
    ],

    "Retail": [
        "Осуществляет розничную торговлю потребительскими товарами",
        "Развивает сеть специализированных торговых точек",
        "Занимается электронной коммерцией",
        "Предоставляет услуги по организации розничных продаж",
        "Развивает многоканальные модели взаимодействия с покупателями"
    ],

    "Manufacturing": [
        "Занимается производством промышленного оборудования",
        "Осуществляет выпуск комплектующих и технических изделий",
        "Специализируется на промышленной обработке материалов",
        "Разрабатывает и производит производственные компоненты",
        "Предоставляет услуги промышленного производства"
    ],

    "Healthcare": [
        "Предоставляет медицинские и диагностические услуги",
        "Занимается разработкой медицинских технологий",
        "Оказывает услуги лабораторной диагностики",
        "Развивает решения для медицинских учреждений",
        "Предоставляет услуги в области профилактики и здоровья"
    ],

    "Logistics": [
        "Организует грузовые перевозки и доставку товаров",
        "Предоставляет услуги складской логистики",
        "Занимается управлением цепочками поставок",
        "Развивает транспортно-логистическую инфраструктуру",
        "Предоставляет услуги экспедирования грузов"
    ],

    "Education": [
        "Предоставляет образовательные и учебные программы",
        "Разрабатывает цифровые образовательные продукты",
        "Организует программы профессиональной подготовки",
        "Оказывает услуги дополнительного образования",
        "Развивает дистанционные форматы обучения"
    ],

    "Construction": [
        "Занимается строительством жилых и коммерческих объектов",
        "Предоставляет услуги проектирования зданий",
        "Выполняет строительно-монтажные работы",
        "Занимается реконструкцией и ремонтом объектов",
        "Предоставляет услуги технического надзора"
    ],

    "Telecom": [
        "Предоставляет услуги мобильной связи",
        "Развивает телекоммуникационную инфраструктуру",
        "Предоставляет услуги передачи данных",
        "Занимается обслуживанием сетей связи",
        "Разрабатывает решения для корпоративных коммуникаций"
    ],

    "Agriculture": [
        "Занимается выращиванием сельскохозяйственных культур",
        "Осуществляет производство растениеводческой продукции",
        "Предоставляет услуги агротехнического обслуживания",
        "Развивает технологии сельскохозяйственного производства",
        "Занимается переработкой сельскохозяйственного сырья"
    ]
}


def generate_profile_data(org, rng):
    sector = org['sector']

    if org['org_id'] == 2:
        reports_count = -5
    else:
        reports_count = (
            None if rng.random() < 0.1
            else rng.randint(0, 120)
        )

    last_reviewed = (
        '31-13-2024'
        if rng.random() < 0.05
        else
        (date(2025, 1, 1) + timedelta(days=rng.randint(0, 364))).isoformat()
    )

    description = (
        None if rng.random() < 0.05
        else rng.choice(descriptions_by_sector[sector])
    )

    return reports_count, last_reviewed, description


def check_defects(df):
    rng = random.Random(42)
    defects = []

    for _, org in df.iterrows():
        org_id = int(org['org_id'])

        # Отсутствующая страница профиля
        if org_id == 17:
            defects.append(
                f'[404] Отсутствует профиль организации {org_id}'
            )
            continue

        # Генерируем те же данные, что используются в HTML
        reports_count, last_reviewed, description = (
            generate_profile_data(org, rng)
        )

        # Отсутствие количества публикаций
        if reports_count is None:
            defects.append(
                f'[MISSING] Нет количества публикаций: org_id={org_id}'
            )

        # Отрицательное количество публикаций
        elif reports_count < 0:
            defects.append(
                f'[INVALID] Отрицательное количество публикаций: '
                f'org_id={org_id}, значение={reports_count}'
            )

        # Некорректная дата
        if last_reviewed == '31-13-2024':
            defects.append(
                f'[INVALID] Некорректная дата: org_id={org_id}, '
                f'значение={last_reviewed}'
            )

        # Отсутствие описания
        if description is None:
            defects.append(
                f'[MISSING] Нет описания: org_id={org_id}'
            )

    # Дублирующаяся карточка в каталоге
    if (df['org_id'] == 9).any():
        defects.append(
            '[DUPLICATE] Карточка организации 9 повторяется в каталоге'
        )

    print('Добавленные дефекты:')

    for defect in defects:
        print(defect)

    print(f'\nВсего обнаружено дефектов: {len(defects)}')


def make_profile_page(org, rng):
    org_id = int(org['org_id'])
    reports_count, last_reviewed, description = (
        generate_profile_data(org, rng)
    )

    reports_html = (
        f'<p class="reports-count">Количество публикаций: {reports_count}</p>'
        if reports_count is not None
        else ''
    )

    description_html = (
        f'<p class="description">{description}</p>'
        if description is not None
        else ''
    )

    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>{org['org_name']}</title>
        <link rel="stylesheet" href="/styles.css">
    </head>
    <body>
        <h1 class="org-name">{org['org_name']}</h1>

        <p class="org-id">{org_id}</p>

        <p class="sector">{org['sector']}</p>

        <div class="profile-details">
            {reports_html}

            <p class="last-reviewed">
                Последний обзор: {last_reviewed}
            </p>

            {description_html}
        </div>

        <a id="back-to-catalog" href="/index.html">Вернуться в каталог</a>

        <script>
            const params = new URLSearchParams(window.location.search);
            const source = params.get('from');

            if (source && /^(index|page\\d+)\\.html$/.test(source)) {{
                document.getElementById('back-to-catalog').href = '/' + source;
            }}
        </script>
    </body>
    </html>
    """


def generate_profile_pages(df, output_path):
    rng = random.Random(42)

    org_dir = output_path / 'org'
    for file in org_dir.glob("*.html"):
        file.unlink()

    page_count = 0
    for _, org in df.iterrows():
        org_id = int(org['org_id'])
        if org_id == 17:
            continue

        profile_html = make_profile_page(org, rng)

        profile_filename = output_path / 'org' / f"{org_id}.html"
        with open(profile_filename, 'w', encoding='utf-8') as f:
            f.write(profile_html)
        page_count += 1

    print(f'Создано страниц профилей: {page_count}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='starter/data/organizations.csv')
    parser.add_argument('--out', default='site')
    args = parser.parse_args()

    df = load_organizations(Path(args.input))
    output_dir = make_output_directories(args.out)

    df = load_organizations(Path("starter") / "data" / "organizations.csv")
    output_dir = make_output_directories("site")

    print("Загружено организаций:", len(df))
    print("Папка сайта:", output_dir.resolve())

    generate_catalog(df, output_dir, page_size=20)
    generate_profile_pages(df, output_dir)
    check_defects(df)
