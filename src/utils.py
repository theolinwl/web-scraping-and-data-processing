import re
import html
import pandas as pd


def normalize_org(org):
    org = org.copy()

    # ID организации
    try:
        org_id = int(org['org_id'])
    except (ValueError, TypeError):
        return None

    # Текстовые поля
    for field in ['org_name', 'sector']:
        value = org.get(field)
        org[field] = str(value).strip() if pd.notna(value) else None

    # Количество публикаций
    reports = org.get('reports_count')

    if pd.isna(reports):
        reports_count = pd.NA
    else:
        match = re.search(r'-?\d+', str(reports))
        reports_count = int(match.group()) if match else pd.NA

        if pd.notna(reports_count) and reports_count < 0:
            reports_count = pd.NA

    # Дата последнего обзора
    raw_date = org.get('last_reviewed')

    if pd.isna(raw_date):
        last_reviewed = pd.NA
    else:
        raw_date = html.unescape(str(raw_date))
        match = re.search(
            r'\d{4}-\d{1,2}-\d{1,2}|\d{1,2}-\d{1,2}-\d{4}',
            raw_date
        )

        if match:
            date_str = match.group()

            if re.match(r'\d{4}-', date_str):
                parsed_date = pd.to_datetime(
                    date_str, format='%Y-%m-%d', errors='coerce'
                )
            else:
                parsed_date = pd.to_datetime(
                    date_str, format='%d-%m-%Y', errors='coerce'
                )

            last_reviewed = (
                parsed_date.strftime('%Y-%m-%d')
                if pd.notna(parsed_date)
                else pd.NA
            )
        else:
            last_reviewed = pd.NA

    # Описание
    description = org.get('description')
    description = (
        str(description).strip()
        if pd.notna(description)
        else ''
    )

    # Время извлечения
    scraped_at = org.get('scraped_at')
    if pd.notna(scraped_at):
        scraped_at = pd.to_datetime(
            scraped_at, utc=True, errors='coerce'
        )
        scraped_at = (
            scraped_at.isoformat()
            if pd.notna(scraped_at)
            else pd.NA
        )
    else:
        scraped_at = pd.NA

    return {
        'org_id': org_id,
        'org_name': org['org_name'],
        'sector': org['sector'],
        'reports_count': reports_count,
        'last_reviewed': last_reviewed,
        'description': description,
        'source_url': org.get('source_url'),
        'scraped_at': scraped_at
    }


def normalize_dataset(df):
    records = []

    for org in df.to_dict(orient='records'):
        normalized = normalize_org(org)

        if normalized is not None:
            records.append(normalized)

    result = pd.DataFrame(records)

    result['org_id'] = result['org_id'].astype('Int64')
    result['reports_count'] = result['reports_count'].astype('Int64')

    return result


def fix_duplicates(df):
    df = df.copy()

    fields = [
        'org_name', 'sector', 'reports_count',
        'last_reviewed', 'description', 'source_url'
    ]

    df['_completeness'] = df[fields].apply(
        lambda row: sum(
            pd.notna(value) and str(value).strip() != ''
            for value in row
        ),
        axis=1
    )

    df = df.sort_values(
        '_completeness',
        ascending=False,
        kind='stable'
    )

    return (
        df.drop_duplicates(subset='org_id', keep='first')
          .drop(columns='_completeness')
          .reset_index(drop=True)
    )


def merge_datasets(df_first, df_second):
    first = fix_duplicates(df_first)
    second = fix_duplicates(df_second)

    merged = first.merge(
        second,
        on='org_id',
        how='outer',
        suffixes=('_first', '_second')
    )

    result = pd.DataFrame()
    result['org_id'] = merged['org_id']

    fields = [
        'org_name', 'sector', 'reports_count',
        'last_reviewed', 'description', 'source_url',
        'scraped_at'
    ]

    for field in fields:
        first_col = f'{field}_first'
        second_col = f'{field}_second'

        result[field] = (
            merged[first_col].combine_first(merged[second_col])
        )

    return result.reset_index(drop=True)

