
import argparse
import csv
import gc
import io
import time
import tracemalloc

from personal_expense_tracker.adapters.importers.csv_parser import (
    parse_csv_statement,
)


def generate_csv_content(record_count: int) -> bytes:
    """Створює тестову CSV-виписку заданого розміру."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)

    writer.writerow(
        ["date", "amount", "description", "external_id", "currency"]
    )

    for number in range(1, record_count + 1):
        amount = "-125.50" if number % 2 == 0 else "250.00"

        writer.writerow(
            [
                "2026-12-01",
                amount,
                f"Тестова операція {number}",
                f"TEST-{number:08d}",
                "UAH",
            ]
        )

    return buffer.getvalue().encode("utf-8")


def measure_list(content: bytes) -> tuple[int, int, float]:
    """Вимірює пам'ять під час накопичення всіх результатів."""
    gc.collect()
    tracemalloc.start()
    started_at = time.perf_counter()

    try:
        records = list(parse_csv_statement(content))
        elapsed = time.perf_counter() - started_at
        record_count = len(records)
        _, peak_memory = tracemalloc.get_traced_memory()

        return record_count, peak_memory, elapsed
    finally:
        tracemalloc.stop()


def measure_generator(content: bytes) -> tuple[int, int, float]:
    """Вимірює пам'ять під час послідовної обробки генератора."""
    gc.collect()
    tracemalloc.start()
    started_at = time.perf_counter()

    try:
        record_count = 0

        for record in parse_csv_statement(content):
            if record.transaction is not None or record.error is not None:
                record_count += 1

        elapsed = time.perf_counter() - started_at
        _, peak_memory = tracemalloc.get_traced_memory()

        return record_count, peak_memory, elapsed
    finally:
        tracemalloc.stop()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Вимірювання використання пам'яті під час парсингу CSV."
    )
    parser.add_argument(
        "--records",
        type=int,
        default=100_000,
        help="Кількість тестових записів.",
    )
    args = parser.parse_args()

    if args.records < 1:
        parser.error("Кількість записів повинна бути додатною.")

    print(f"Створення CSV-виписки на {args.records:,} записів...")
    content = generate_csv_content(args.records)

    print(f"Розмір CSV: {len(content) / (1024 * 1024):.2f} MiB")
    print("\nВимірювання накопичення результатів у списку...")

    list_count, list_peak, list_time = measure_list(content)

    print("Вимірювання послідовної обробки генератора...")
    generator_count, generator_peak, generator_time = measure_generator(
        content
    )

    if list_count != generator_count:
        raise RuntimeError(
            "Кількість оброблених записів у двох режимах не збігається."
        )

    list_mib = list_peak / (1024 * 1024)
    generator_mib = generator_peak / (1024 * 1024)
    memory_saving = (1 - generator_peak / list_peak) * 100

    print("\n=== Результати вимірювання ===")
    print(f"Кількість записів: {list_count:,}")
    print(f"Список:     {list_mib:.2f} MiB, {list_time:.2f} с")
    print(f"Генератор:  {generator_mib:.2f} MiB, {generator_time:.2f} с")
    print(f"Зменшення пікового використання пам'яті: {memory_saving:.2f}%")


if __name__ == "__main__":
    main()
