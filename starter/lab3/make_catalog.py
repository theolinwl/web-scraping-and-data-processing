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


def create_card(org):
    return f"""
    <article class="org-card" data-org-id="{org['org_id']}">
        <h2>{org['org_name']}</h2>
        <p class="sector">{org['sector']}</p>
        <p class="city-id">Город: {org['city_id']}</p>
        <a href="/org/{org['org_id']}.html">Подробнее</a>
    </article>
    """


def create_catalog_page(orgs, page_number, total_pages):
    cards = '\n'.join(
        create_card(org) for _, org in orgs.iterrows()
    )

    next_page = ''

    if page_number < total_pages:
        next_page = f"""
        <a class="next" rel="next"
           href="page{page_number + 1}.html">
            Следующая страница
        </a>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Каталог организаций</title>
    </head>
    <body>
        <h1>Каталог организаций</h1>

        <main>
            {cards}
        </main>

        <nav>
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

        filename = "index.html" if page_number == 1 else f"page{page_number}.html"
        with open(output_path / filename, 'w', encoding='utf-8') as f:
            f.write(catalog_html)

    print(f'Создано страниц каталога: {total_pages}')



descriptions_by_sector = {
    "IT": [
        "разрабатывает программное обеспечение и цифровые продукты",
        "предоставляет услуги по разработке корпоративных информационных систем",
        "занимается внедрением облачных решений и автоматизацией бизнеса",
        "разрабатывает инструменты анализа и обработки данных",
        "предоставляет услуги в области информационной безопасности"
    ],

    "Finance": [
        "предоставляет финансовые и инвестиционные консультации",
        "занимается разработкой решений для банковского сектора",
        "оказывает услуги по финансовому анализу и планированию",
        "развивает цифровые финансовые сервисы",
        "предоставляет услуги бухгалтерского и налогового сопровождения"
    ],

    "Retail": [
        "осуществляет розничную торговлю потребительскими товарами",
        "развивает сеть специализированных торговых точек",
        "занимается электронной коммерцией",
        "предоставляет услуги по организации розничных продаж",
        "развивает многоканальные модели взаимодействия с покупателями"
    ],

    "Manufacturing": [
        "занимается производством промышленного оборудования",
        "осуществляет выпуск комплектующих и технических изделий",
        "специализируется на промышленной обработке материалов",
        "разрабатывает и производит производственные компоненты",
        "предоставляет услуги промышленного производства"
    ],

    "Healthcare": [
        "предоставляет медицинские и диагностические услуги",
        "занимается разработкой медицинских технологий",
        "оказывает услуги лабораторной диагностики",
        "развивает решения для медицинских учреждений",
        "предоставляет услуги в области профилактики и здоровья"
    ],

    "Logistics": [
        "организует грузовые перевозки и доставку товаров",
        "предоставляет услуги складской логистики",
        "занимается управлением цепочками поставок",
        "развивает транспортно-логистическую инфраструктуру",
        "предоставляет услуги экспедирования грузов"
    ],

    "Education": [
        "предоставляет образовательные и учебные программы",
        "разрабатывает цифровые образовательные продукты",
        "организует программы профессиональной подготовки",
        "оказывает услуги дополнительного образования",
        "развивает дистанционные форматы обучения"
    ],

    "Construction": [
        "занимается строительством жилых и коммерческих объектов",
        "предоставляет услуги проектирования зданий",
        "выполняет строительно-монтажные работы",
        "занимается реконструкцией и ремонтом объектов",
        "предоставляет услуги технического надзора"
    ],

    "Telecom": [
        "предоставляет услуги мобильной связи",
        "развивает телекоммуникационную инфраструктуру",
        "предоставляет услуги передачи данных",
        "занимается обслуживанием сетей связи",
        "разрабатывает решения для корпоративных коммуникаций"
    ],

    "Agriculture": [
        "занимается выращиванием сельскохозяйственных культур",
        "осуществляет производство растениеводческой продукции",
        "предоставляет услуги агротехнического обслуживания",
        "развивает технологии сельскохозяйственного производства",
        "занимается переработкой сельскохозяйственного сырья"
    ]
}


def generate_profile_data(org, rng):
    sector = org['sector']

    reports_count = rng.randint(0, 120)

    last_reviewed = (
        date(2025, 1, 1) + timedelta(days=rng.randint(0, 364))
    ).isoformat()

    description = rng.choice(descriptions_by_sector[sector])

    return reports_count, last_reviewed, description


def make_profile_page(org, rng):
    org_id = int(org['org_id'])
    reports_count, last_reviewed, description = (
        generate_profile_data(org, rng)
    )

    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>{org['org_name']}</title>
    </head>
    <body>
        <h1 class="org-name">{org['org_name']}</h1>

        <p class="org-id">{org_id}</p>

        <p class="sector">{org['sector']}</p>

        <div class="profile-details">
            <p class="reports-count">
                Количество публикаций: {reports_count}
            </p>

            <p class="last-reviewed">
                Последний обзор: {last_reviewed}
            </p>

            <p class="description">
                {description}
            </p>
        </div>

        <a href="/index.html">Вернуться в каталог</a>
    </body>
    </html>
    """


def generate_profile_pages(df, output_path):
    rng = random.Random(42)

    for _, org in df.iterrows():
        org_id = int(org['org_id'])
        profile_html = make_profile_page(org, rng)

        profile_filename = output_path / 'org' / f"{org_id}.html"
        with open(profile_filename, 'w', encoding='utf-8') as f:
            f.write(profile_html)

    print(f'Создано страниц профилей: {len(df)}')


if __name__ == "__main__":
    df = load_organizations("starter\data\organizations.csv")
    output_dir = make_output_directories("site")

    print("Загружено организаций:", len(df))
    print("Папка сайта:", output_dir.resolve())

    generate_catalog(df, output_dir, page_size=20)
    generate_profile_pages(df, output_dir)