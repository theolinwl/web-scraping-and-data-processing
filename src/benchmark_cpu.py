import re
import time
import statistics
import pandas as pd
from collections import Counter
from multiprocessing import Pool
from concurrent.futures import ProcessPoolExecutor


def analyze_text(text):
    text = text.lower()
    words = re.findall(r'[а-яёa-z0-9]+', text)

    word_counts = Counter(words)
    bigram_counts = Counter(zip(words, words[1:]))

    return {
        'words': dict(word_counts),
        'bigrams': dict(bigram_counts)
    }


def run_sequential(texts):
    return [analyze_text(text) for text in texts]


def run_pool(texts):
    with Pool(processes=2) as pool:
        return pool.map(analyze_text, texts)


def run_process_executor(texts):
    with ProcessPoolExecutor(max_workers=2) as executor:
        return list(executor.map(analyze_text, texts))


def measure_run(func, texts):
    start = time.perf_counter()
    results = func(texts)
    elapsed = time.perf_counter() - start

    return {
        'time': elapsed,
        'results': results
    }


def run_experiment(texts, repeats=3):
    modes = {
        'Sequential': run_sequential,
        'Multiprocessing_Pool': run_pool,
        'ProcessPoolExecutor': run_process_executor
    }

    experiment_results = {}

    for mode_name, func in modes.items():
        runs = []

        print(f'\nРежим: {mode_name}')

        for run_number in range(1, repeats + 1):
            result = measure_run(func, texts)
            runs.append(result)

            print(
                f'Запуск {run_number}: '
                f'{result["time"]:.3f} сек.'
            )

        experiment_results[mode_name] = runs

    return experiment_results


def compare_results(experiment_results):
    reference = experiment_results['Sequential'][0]['results']

    for mode_name, runs in experiment_results.items():
        for run_number, run in enumerate(runs, start=1):
            assert run['results'] == reference, (
                f'Результаты отличаются: {mode_name}, '
                f'запуск {run_number}'
            )

    print('\nРезультаты всех режимов совпадают.')


def create_summary(experiment_results):
    sequential_median = statistics.median(
        run['time']
        for run in experiment_results['Sequential']
    )

    summary = []

    for mode_name, runs in experiment_results.items():
        median_time = statistics.median(
            run['time'] for run in runs
        )

        summary.append({
            'mode': mode_name,
            'median_time_sec': median_time,
            'speedup': sequential_median / median_time
        })

    return pd.DataFrame(summary)


if __name__ == '__main__':
    # Подготовка текстов из сохранённого датасета
    texts = prepare_texts(
        'data/processed/catalog_clean.csv',
        fragments_count=200,
        repeat_factor=100
    )

    print('Количество текстовых фрагментов:', len(texts))
    print('Размер первого фрагмента:', len(texts[0]), 'символов')

    # Запуск эксперимента
    experiment_results = run_experiment(texts, repeats=3)

    # Проверка совпадения результатов
    compare_results(experiment_results)

    # Формирование итоговой таблицы
    df_cpu = create_summary(experiment_results)

    print('\nИтоговые результаты:')
    print(df_cpu.round(3).to_string(index=False))
