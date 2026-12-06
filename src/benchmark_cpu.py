import re
import pandas as pd
from collections import Counter
from multiprocessing import Pool
from concurrent.futures import ProcessPoolExecutor
from utils import (
    run_experiment, check_same_results, summarize_runs, PROCESSED_DIR
)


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


MODES = {
    'Sequential': run_sequential,
    'Multiprocessing_Pool': run_pool,
    'ProcessPoolExecutor': run_process_executor
}


def compare_results(res):
    check_same_results(res)


def create_summary(res):
    return summarize_runs(res)


def experiment(texts):
    return run_experiment(MODES, texts)


def prepare_texts(csv_path, fragments_count=200, repeat_factor=100):
    df = pd.read_csv(csv_path)
    descriptions = df['description'].dropna().astype(str).str.strip()
    descriptions = descriptions[descriptions != ''].drop_duplicates().tolist()
    return [(descriptions[i % len(descriptions)] + ' ') * repeat_factor
            for i in range(fragments_count)]


def main():
    # Подготовка текстов из сохранённого датасета
    texts = prepare_texts(
        PROCESSED_DIR / 'catalog_clean.csv',
        fragments_count=200,
        repeat_factor=100
    )

    print('Количество текстовых фрагментов:', len(texts))
    print('Размер первого фрагмента:', len(texts[0]), 'символов')

    # Запуск эксперимента
    experiment_results = experiment(texts)

    # Проверка совпадения результатов
    compare_results(experiment_results)

    # Формирование итоговой таблицы
    df_cpu = create_summary(experiment_results)

    print('\nИтоговые результаты:')
    print(df_cpu.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
