import requests
from bs4 import BeautifulSoup
from requests.exceptions import RequestException
from urllib.parse import urljoin
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from utils import RAW_DIR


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

        return response.content, response, None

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
            'profile_url':
                urljoin(base_url, link_tag.get('href'))
                if link_tag and link_tag.get('href')
                else None
        }

        orgs.append(org)

    return orgs


def get_next_page(html):
    soup = BeautifulSoup(html, 'html.parser')
    next_link = soup.select_one('a.next[rel="next"]')

    return next_link.get('href') if next_link else None


def make_error_record(url, error):
    resp = getattr(error, 'response', None)
    return {'url': url, 'error_type': type(error).__name__,
            'status_code': resp.status_code if resp is not None else None,
            'message': str(error),
            'timestamp': datetime.now(timezone.utc).isoformat()}


def scrape_catalog(start_url, session, errors):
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
            errors.append(make_error_record(current_url, error))
            break

        orgs = parse_list_page(html, current_url)
        all_orgs.extend(orgs)

        next_page = get_next_page(html)
        current_url = (
            urljoin(current_url, next_page)
            if next_page else None
        )

    return all_orgs, visited_urls


def parse_detail_page(html, url):
    soup = BeautifulSoup(html, 'html.parser')

    reports_tag = soup.select_one('p.reports-count')
    date_tag = soup.select_one('p.last-reviewed')
    description_tag = soup.select_one('p.description')

    return {
        'reports_count': (
            reports_tag.get_text(strip=True) if reports_tag else None
        ),
        'last_reviewed': (
            date_tag.get_text(strip=True) if date_tag else None
        ),
        'description': (
            description_tag.get_text(strip=True) if description_tag else None
        ),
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


def scrape_with_details(all_orgs, session, errors):
    errors.extend(find_duplicates(all_orgs))
    cache = {}
    result = []
    for org in all_orgs:
        org = dict(org)
        url = org.get('profile_url')
        if url:
            if url not in cache:
                html, resp, error = fetch_html(url, session)
                scraped_at = datetime.now(timezone.utc).isoformat()
                if error:
                    errors.append(make_error_record(url, error))
                    cache[url] = ({}, scraped_at)
                else:
                    cache[url] = (parse_detail_page(html, url), scraped_at)
            details, org['scraped_at'] = cache[url]
            org.update(details)
        result.append(org)
    return result


def main(base_url='http://127.0.0.1:8765/'):
    session = requests.Session()
    errors = []
    orgs, _ = scrape_catalog(base_url, session, errors)
    orgs = scrape_with_details(orgs, session, errors)
    save_errors(errors)
    df = pd.DataFrame(orgs).rename(columns={'profile_url': 'source_url'})
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW_DIR / 'catalog_bs.csv', index=False, encoding='utf-8-sig')


if __name__ == '__main__':
    main()
