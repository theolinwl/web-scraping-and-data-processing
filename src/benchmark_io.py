import requests
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from utils import (
    run_experiment, check_same_results, summarize_runs, PROCESSED_DIR
)


def fetch_page(url):
    try:
        response = requests.get(url, timeout=15)

        return {
            'url': url,
            'status': 'success' if response.status_code == 200 else 'error',
            'status_code': response.status_code,
            'content': response.content
        }

    except requests.RequestException as error:
        return {
            'url': url,
            'status': 'error',
            'status_code': None,
            'content': None,
            'error': str(error)
        }


def run_sequential(urls):
    return [fetch_page(url) for url in urls]


def run_threads_2(urls):
    with ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(fetch_page, urls))


def run_threads_4(urls):
    with ThreadPoolExecutor(max_workers=4) as executor:
        return list(executor.map(fetch_page, urls))


MODES = {
    'Sequential': run_sequential,
    'Threads_2': run_threads_2,
    'Threads_4': run_threads_4
}


def experiment(urls):
    return run_experiment(MODES, urls)


def check_data_comparability(res):
    check_same_results(
        res,
        lambda results: {
            r['url']: (r['status_code'], r['content']) for r in results
        }
    )


def calculate_median_speedup(res):
    def counts(runs):
        ok = sum(r['status'] == 'success' for r in runs[0]['results'])
        return {'successful_pages': ok, 'errors': len(runs[0]['results']) - ok}
    return summarize_runs(res, extra=counts)


def main():
    df = pd.read_csv(PROCESSED_DIR / 'catalog_clean.csv')
    urls = (
        df['source_url']
        .dropna()
        .drop_duplicates()
        .tolist()
    )
    # Запуск эксперимента
    experiment_results = experiment(urls)

    # Проверка совпадения результатов
    check_data_comparability(experiment_results)

    # Формирование итоговой таблицы
    df_io = calculate_median_speedup(experiment_results)

    print('\nИтоговые результаты:')
    print(df_io.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
