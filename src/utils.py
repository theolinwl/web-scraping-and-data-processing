import re
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
import time
import statistics


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / 'data' / 'raw'
PROCESSED_DIR = PROJECT_DIR / 'data' / 'processed'
RESULTS_DIR = PROJECT_DIR / 'results'


def log_quality_issue(
        issues, org_id, field, issue_type, original_value, message
        ):
    if issues is None:
        return

    issues.append({
        'org_id': org_id,
        'field': field,
        'issue_type': issue_type,
        'original_value': original_value,
        'message': message,
        'timestamp': datetime.now(timezone.utc).isoformat()
    })


def save_quality_issues(issues):
    project_dir = Path(__file__).resolve().parents[1]
    results_dir = project_dir / 'results'
    results_dir.mkdir(exist_ok=True)

    columns = [
        'org_id', 'field', 'issue_type',
        'original_value', 'message', 'timestamp'
    ]

    issues_df = pd.DataFrame(issues, columns=columns)

    issues_df.to_csv(
        results_dir / 'data_quality_issues.csv',
        index=False,
        encoding='utf-8-sig'
    )


def normalize_org(org, issues=None):
    original_id = org.get('org_id')
    org['org_id'] = pd.to_numeric(org.get('org_id'), errors='coerce')

    if pd.isna(org['org_id']):
        log_quality_issue(
            issues, original_id, 'org_id', 'invalid_value',
            original_id, 'Не удалось преобразовать ID в число'
        )
        return None
    else:
        org['org_id'] = int(org['org_id'])

    for field in ['org_name', 'sector']:
        value = org.get(field)
        if pd.isna(value):
            org[field] = None
            log_quality_issue(
                issues,
                org['org_id'],
                field,
                'missing_value',
                value,
                f'Поле {field} отсутствует')
        else:
            org[field] = str(value).strip()

    # Количество публикаций
    reports_count = org.get('reports_count')

    if pd.isna(reports_count):
        org['reports_count'] = None
        log_quality_issue(
            issues, org['org_id'], 'reports_count', 'missing_value',
            reports_count, 'Поле количества публикаций отсутствует'
        )
    else:
        match = re.search(r'-?\d+', str(reports_count))

        if match is None:
            org['reports_count'] = None
            log_quality_issue(
                issues, org['org_id'], 'reports_count', 'invalid_value',
                reports_count, 'Не удалось извлечь числовое значение'
            )
        else:
            number_reports = int(match.group())

            if number_reports < 0:
                org['reports_count'] = None
                log_quality_issue(
                    issues, org['org_id'], 'reports_count', 'negative_value',
                    reports_count, 'Отрицательное количество публикаций'
                )
            else:
                org['reports_count'] = number_reports

    # Дата последнего обзора
    original_date = org.get('last_reviewed')

    if pd.isna(original_date):
        org['last_reviewed'] = None
        log_quality_issue(
            issues, org['org_id'], 'last_reviewed', 'missing_value',
            original_date, 'Дата последнего обзора отсутствует'
        )
    else:
        date_value = re.sub(
            r'^\s*Последний обзор:\s*',
            '',
            str(original_date or ''),
        ).strip()

        parsed_date = pd.to_datetime(date_value, errors='coerce')

        if pd.isna(parsed_date):
            org['last_reviewed'] = None
            log_quality_issue(
                issues, org['org_id'], 'last_reviewed', 'invalid_date',
                original_date, 'Некорректный формат или значение даты'
            )
        else:
            org['last_reviewed'] = parsed_date.date().isoformat()

    # Описание
    description = org.get('description')

    if pd.isna(description):
        org['description'] = ''
        log_quality_issue(
            issues, org['org_id'], 'description', 'missing_value',
            description, 'Описание организации отсутствует'
        )
    else:
        org['description'] = str(description).strip()

    # URL и время получения
    source_url = org.get('source_url')
    if pd.isna(source_url):
        source_url = org.get('profile_url')
    org['source_url'] = source_url
    org.pop('profile_url', None)

    scraped_at = org.get('scraped_at')
    org['scraped_at'] = (
        scraped_at if pd.notna(scraped_at)
        else datetime.now(timezone.utc).isoformat()
    )

    return org


def normalize_dataset(df, issues=None):
    records = []

    for org in df.to_dict(orient='records'):
        normalized = normalize_org(org, issues)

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


def measure_run(func, data):
    start = time.perf_counter()
    results = func(data)
    return {'time': time.perf_counter() - start, 'results': results}


def run_experiment(modes, data, repeats=3):
    out = {}
    for name, func in modes.items():
        print(f'\nРежим: {name}')
        runs = []
        for n in range(1, repeats + 1):
            run = measure_run(func, data)
            runs.append(run)
            print(f'Запуск {n}: {run["time"]:.3f} сек.')
        out[name] = runs
    return out


def check_same_results(experiment_results, signature=lambda r: r):
    ref = signature(experiment_results['Sequential'][0]['results'])
    for mode, runs in experiment_results.items():
        for n, run in enumerate(runs, 1):
            assert signature(run['results']) == ref, f'Результаты отличаются: {mode}, запуск {n}'
    print('Результаты всех режимов совпадают.')


def summarize_runs(experiment_results, extra=None):
    seq = statistics.median(r['time'] for r in experiment_results['Sequential'])
    rows = []
    for mode, runs in experiment_results.items():
        med = statistics.median(r['time'] for r in runs)
        row = {'mode': mode, 'median_time_sec': med, 'speedup': seq / med}
        if extra:
            row.update(extra(runs))
        rows.append(row)
    return pd.DataFrame(rows)


# Проверки качества
KEY_FIELDS = ['org_name', 'sector', 'reports_count', 'last_reviewed', 'description']


def compare_scrapers(df_bs, df_scrapy, fields=KEY_FIELDS):
    merged = fix_duplicates(df_bs).merge(fix_duplicates(df_scrapy), on='org_id',
                                         how='inner', suffixes=('_bs', '_scrapy'))
    mismatches = 0
    for f in fields:
        a = merged[f'{f}_bs'].astype('string').fillna('<NA>')
        b = merged[f'{f}_scrapy'].astype('string').fillna('<NA>')
        mismatches += int((a != b).sum())
    return len(merged), mismatches


def build_quality_report(df_clean, common_count, mismatch_count):
    dates = df_clean['last_reviewed'].dropna().astype(str)
    parsed = pd.to_datetime(dates, format='%Y-%m-%d', errors='coerce')
    dates_ok = parsed.notna().all() and (parsed.dt.strftime('%Y-%m-%d') == dates).all()
    neg = int((df_clean['reports_count'].dropna() < 0).sum())
    checks = [
        ('Уникальность org_id',
         f'{df_clean["org_id"].nunique()} уникальных ID из {len(df_clean)} записей',
         df_clean['org_id'].is_unique),
        ('Отсутствие отрицательных reports_count', f'{neg} отрицательных значений', neg == 0),
        ('Корректность ISO-дат', f'{len(dates)} заполненных дат проверено', dates_ok),
        ('Совпадение результатов скраперов',
         f'{common_count} общих организаций, {mismatch_count} несовпадений',
         common_count > 0 and mismatch_count == 0),
    ]
    return pd.DataFrame([{'check_name': n, 'actual_result': a,
                          'status': 'passed' if ok else 'failed'} for n, a, ok in checks])


def build_clean_dataset():            # для run_all.py
    df_bs = pd.read_csv(RAW_DIR / 'catalog_bs.csv')
    df_sc = pd.read_json(RAW_DIR / 'catalog_scrapy.jsonl', lines=True)
    issues = []
    bs, sc = normalize_dataset(df_bs, issues), normalize_dataset(df_sc)
    save_quality_issues(issues)
    clean = merge_datasets(bs, sc)
    common, mism = compare_scrapers(bs, sc)
    report = build_quality_report(clean, common, mism)
    assert (report['status'] == 'passed').all(), report
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    clean.to_csv(PROCESSED_DIR / 'catalog_clean.csv', index=False, encoding='utf-8-sig')
    report.to_csv(RESULTS_DIR / 'quality_report.csv', index=False, encoding='utf-8-sig')
    return clean
