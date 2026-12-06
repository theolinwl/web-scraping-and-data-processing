import scrapy
from datetime import datetime, timezone
from scrapy.spidermiddlewares.httperror import HttpError
from twisted.internet.error import DNSLookupError, TimeoutError
from pathlib import Path
import csv


PROJECT_DIR = Path(__file__).resolve().parents[1]


class CatalogSpider(scrapy.Spider):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seen_ids = set()
        self.errors = []

    name = 'catalog'

    start_urls = ['http://127.0.0.1:8765/']

    custom_settings = {
        'ROBOTSTXT_OBEY': True,
        'CONCURRENT_REQUESTS_PER_DOMAIN': 1,
        'DOWNLOAD_DELAY': 0.25,
        'AUTOTHROTTLE_ENABLED': True,
        'FEEDS': {
            PROJECT_DIR / 'data/raw/catalog_scrapy.jsonl': {
                'format': 'jsonlines',
                'encoding': 'utf-8',
                'overwrite': True
            }
        }
    }

    def parse(self, response):
        for card in response.css('article.org-card'):
            org = {
                'org_id': card.attrib.get('data-org-id'),
                'org_name': card.css('h2::text').get(),
                'sector': card.css('p.sector::text').get(),
                'source_url': response.urljoin(
                    card.css('a::attr(href)').get()
                ),
                'scraped_at': datetime.now(timezone.utc).isoformat()
            }

            if org['org_id'] in self.seen_ids:
                self.errors.append({
                    'url': org['source_url'],
                    'error_type': 'DuplicateRecord',
                    'status_code': None,
                    'message': (
                        f"Повторная карточка организации с ID {org['org_id']}"
                    ),
                    'timestamp': datetime.now(timezone.utc).isoformat()
                })
                continue

            self.seen_ids.add(org['org_id'])

            yield response.follow(
                org['source_url'],
                callback=self.parse_detail,
                cb_kwargs={'org': org},
                errback=self.errback
            )

        next_page = response.css('a.next[rel="next"]::attr(href)').get()

        if next_page:
            yield response.follow(
                next_page,
                callback=self.parse,
                errback=self.errback
            )

    def parse_detail(self, response, org):
        org.update({
            'reports_count': response.css('p.reports-count::text').get(),
            'last_reviewed': response.css('p.last-reviewed::text').get(),
            'description': response.css('p.description::text').get()
        })

        yield org

    def errback(self, failure):
        request = failure.request

        if failure.check(HttpError):
            response = failure.value.response
            status_code = response.status
            error_type = 'HTTPError'
            message = str(failure.value)

        elif failure.check(DNSLookupError):
            status_code = None
            error_type = 'DNSLookupError'
            message = str(failure.value)

        elif failure.check(TimeoutError):
            status_code = None
            error_type = 'TimeoutError'
            message = str(failure.value)

        else:
            status_code = None
            error_type = 'OtherError'
            message = str(failure.value)

        error_record = {
            'url': request.url,
            'error_type': error_type,
            'status_code': status_code,
            'message': message,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }

        self.errors.append(error_record)

        self.logger.error(
            f'{error_type} | URL: {request.url} | Status: {status_code}'
        )

        org = request.cb_kwargs.get('org')

        if org is not None:
            org.update({
                'reports_count': None,
                'last_reviewed': None,
                'description': None
            })

            yield org

    def closed(self, reason):
        output_path = PROJECT_DIR / 'results/scraping_errors_scrapy.csv'
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', newline='', encoding='utf-8-sig') as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    'url',
                    'error_type',
                    'status_code',
                    'message',
                    'timestamp'
                ]
            )

            writer.writeheader()
            writer.writerows(self.errors)

        self.logger.info(
            f'Сохранено ошибок и предупреждений: {len(self.errors)}'
        )
