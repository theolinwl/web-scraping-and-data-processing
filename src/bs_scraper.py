import requests
from bs4 import BeautifulSoup
from requests.exceptions import RequestException
from urllib.parse import urljoin
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import re


# Этап А
# фиксируем URL, status_code, Content-Type, размер ответа и время получения.
def scrape_page(url, timeout=10):
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()

    result = {
        'url': url,
        'status_code': response.status_code,
        'content_type': response.headers.get('Content-Type'),
        'response_size_bytes': len(response.content),
        'elapsed_time': response.elapsed.total_seconds()
    }

    soup = BeautifulSoup(response.content, 'html.parser')
    return soup, result


# Этап B
# пункт 1
def fetch_html(url, session, timeout=10):
    response = None

    try:
        response = session.get(url, timeout=timeout)
        response.raise_for_status()

        return response.text, response, None

    except RequestException as e:
        return None, response or getattr(e, 'response', None), e
    

# пункт 2
def parse_list_page(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    orgs = []

    cards = soup.select('article.org-card')

    for card in cards:
        org_id = card.get('data-org-id')

        name_tag = card.select_one('h2')
        sector_tag = card.select_one('p.sector')
        link_tag = card.select_one('a')

        org = {
            'org_id': org_id,
            'org_name': name_tag.get_text(strip=True) if name_tag else None,
            'sector': sector_tag.get_text(strip=True) if sector_tag else None,
            'profile_url': urljoin(
                base_url, 
                link_tag.get('href'))
                if link_tag and link_tag.get('href') 
                else None
        }

        orgs.append(org)

    return orgs


def get_next_page(html):
    soup = BeautifulSoup(html, 'html.parser')
    next_link = soup.select_one('a.next[rel="next"]')

    return next_link.get('href') if next_link else None


def scrape_catalog(start_url, session):
    all_orgs = []

    visited_urls = set()
    current_url = start_url

    while current_url:
        if current_url in visited_urls:
            break

        visited_urls.add(current_url)

        html, response, error = fetch_html(current_url, session)

        if error:
            print(f'Ошибка при получении HTML: {error}')
            break

        orgs = parse_list_page(html, current_url)
        all_orgs.extend(orgs)

        next_page = get_next_page(html)
        current_url = (
            urljoin(current_url, next_page)
            if next_page else None
        )

    return all_orgs, visited_urls


def parse_detail_page(html):
    soup = BeautifulSoup(html, 'html.parser')

    reports_tag = soup.select_one('p.reports-count')
    date_tag = soup.select_one('p.last-reviewed')
    description_tag = soup.select_one('p.description')

    return {
        'reports_count': reports_tag.get_text(strip=True) if reports_tag else None,
        'last_reviewed': date_tag.get_text(strip=True) if date_tag else None,
        'description': description_tag.get_text(strip=True) if description_tag else None
    }


def find_duplicates(all_orgs):
    seen = set()
    duplicates = []

    for org in all_orgs:
        org_id = org.get('org_id')
        if org_id in seen:
            duplicates.append({
                'url': org.get('profile_url'),
                'error_type': 'DuplicateRecord',
                'status_code': None,
                'message': f'Повторная карточка организации с ID {org_id}',
                'timestamp': datetime.now(timezone.utc).isoformat()
            })
        else:
            seen.add(org_id)

    return duplicates


def save_errors(errors):
    project_dir = Path(__file__).resolve().parents[1]
    results_dir = project_dir / 'results'
    results_dir.mkdir(exist_ok=True)

    errors_df = pd.DataFrame(
        errors,
        columns=[
            'url',
            'error_type',
            'status_code',
            'message',
            'timestamp'
        ]
    )

    errors_df.to_csv(
        results_dir / 'scraping_errors.csv',
        index=False
    )


def scrape_with_details(all_orgs, session):
    errors = find_duplicates(all_orgs)

    for org in all_orgs:
        profile_url = org.get('profile_url')
        if profile_url:
            html, response, error = fetch_html(profile_url, session)
            if not error:
                details = parse_detail_page(html)
                org.update(details)
            else:
                errors.append({
                    'url': profile_url,
                    'error_type': type(error).__name__,
                    'status_code': error.response.status_code if error.response is not None else None,
                    'message': str(error),
                    'timestamp': datetime.now(timezone.utc).isoformat()
                })

    save_errors(errors)

    return all_orgs, errors


def log_quality_issue(issues, org_id, field, issue_type, original_value, message):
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


def normalise_org(org, issues):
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

    org['org_name'] = str(org.get('org_name', '')).strip()
    org['sector'] = str(org.get('sector', '')).strip()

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
            r'^Последний обзор:\s*', '', str(original_date)
        )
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
    org['source_url'] = org.pop('profile_url', None)
    org['scraped_at'] = datetime.now(timezone.utc).isoformat()

    return org



