import subprocess
import sys
import time
import requests

PORT = 8765
sys.path.insert(0, 'src')

import bs_scraper
import benchmark_io
import benchmark_cpu
from utils import build_clean_dataset


def main():
    server = subprocess.Popen([sys.executable, 'starter/lab3/delay_server.py',
                            '--dir', 'site', '--port', str(PORT), '--delay', '0.12'])
    try:
        for _ in range(50):  # ждём, пока сервер поднимется
            try:
                requests.get(f'http://127.0.0.1:{PORT}/robots.txt', timeout=1)
                break
            except requests.RequestException:
                time.sleep(0.2)
        subprocess.run([sys.executable, '-m', 'scrapy', 'runspider',
                        'src/catalog_spider.py'], check=True)
        bs_scraper.main(f'http://127.0.0.1:{PORT}/')
        build_clean_dataset()  # нормализация, merge, quality_report
        benchmark_io.main()
        benchmark_cpu.main()
    finally:
        server.terminate()


if __name__ == '__main__':
    main()
