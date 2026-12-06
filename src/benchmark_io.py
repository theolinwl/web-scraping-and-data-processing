import requests
import time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import statistics


def fetch_page(url):
    try:
        response = requests.get(url, timeout=15)

        return {
            'url': url,
            'status': 'success' if response.status_code == 200 else 'error',
            'status_code': response.status_code,
            'content': response.text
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


def measure_run(func, urls):
    start = time.perf_counter()

    results = func(urls)

    elapsed = time.perf_counter() - start

    successful = sum(
        result['status'] == 'success'
        for result in results
    )

    errors = len(results) - successful

    return {
        'time': elapsed,
        'successful': successful,
        'errors': errors,
        'results': results
    }


def experiment(urls):
    modes = {
        'Sequential': run_sequential,
        'Threads_2': run_threads_2,
        'Threads_4': run_threads_4
    }

    experiment_results = {}

    for mode_name, func in modes.items():
        runs = []

        print(f'\nРежим: {mode_name}')

        for run_number in range(1, 4):
            result = measure_run(func, urls)
            runs.append(result)

            print(
                f'Запуск {run_number}: '
                f'{result["time"]:.3f} сек., '
                f'успешно: {result["successful"]}, '
                f'ошибок: {result["errors"]}'
            )

        experiment_results[mode_name] = runs

    return experiment_results


def get_result_signature(results):
    return {
        result['url']: (
            result['status_code'],
            result['content']
        )
        for result in results
    }


def check_data_comparability(experiment_results):
    reference = get_result_signature(
        experiment_results['Sequential'][0]['results']
    )

    for mode_name, runs in experiment_results.items():
        for run_number, run in enumerate(runs, start=1):
            current = get_result_signature(run['results'])

            assert current == reference, (
                f'Результаты отличаются: {mode_name}, запуск {run_number}'
            )

    print('\nВсе запуски получили одинаковые результаты.')


def calculate_median_speedup(experiment_results):
    sequential_median = statistics.median(
        run['time'] for run in experiment_results['Sequential']
    )

    summary = []

    for mode_name, runs in experiment_results.items():
        median_time = statistics.median(
            run['time'] for run in runs
        )

        summary.append({
            'mode': mode_name,
            'median_time_sec': median_time,
            'successful_pages': runs[0]['successful'],
            'errors': runs[0]['errors'],
            'speedup': sequential_median / median_time
        })

    df_experiment = pd.DataFrame(summary)

    return df_experiment