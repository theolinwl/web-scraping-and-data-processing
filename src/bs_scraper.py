import requests
from bs4 import BeautifulSoup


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


def parse_robots_txt(soup):
    robots_text = soup.get_text()
    lines = robots_text.splitlines()
    parsed_lines = [line.strip() for line in lines if line.strip() and not line.startswith('#')]
    return parsed_lines



    