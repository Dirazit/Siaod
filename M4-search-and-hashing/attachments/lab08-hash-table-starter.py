#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 8. Хеш-таблица с отдельным цепочечным хешированием — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-08 и правилами использования генеративного ИИ
(docs/ai-verification.md).

Запуск: python lab08-hash-table-starter.py --variant N
"""
from __future__ import annotations

import argparse
import random
import statistics
import string
import time
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 1. Хеш-функции для строковых ключей
# ---------------------------------------------------------------------------

P = 31  # основание полинома (простое число, близкое к размеру алфавита)


def poly_hash(key: str, mod: int) -> int:
    """Полиномиальный хеш строки по модулю mod.

    h(s) = (s[0]·P^(k-1) + s[1]·P^(k-2) + … + s[k-1]) mod mod,
    где s[i] — код символа (ord). Ожидаемое свойство: равномерное
    распределение ключей по бакетам (обосновать в отчёте).
    """
    # TODO: реализовать по схеме Горнера, беря остаток на каждом шаге
    result = 0
    for char in key:
        result = (result * P + ord(char)) % mod
    return result


def bad_hash(key: str, mod: int) -> int:
    """Заведомо плохая хеш-функция: только первый символ ключа.

    Все ключи с общим первым символом попадают в один бакет — используется
    в эксперименте с гистограммой длин цепочек как контрпример.
    """
    return (ord(key[0]) if key else 0) % mod


# ---------------------------------------------------------------------------
# 2. Хеш-таблица с отдельными цепочками
# ---------------------------------------------------------------------------


class HashTable:
    """Хеш-таблица: бакеты — списки пар (ключ, значение) (отдельные цепочки).

    Инварианты (проверяются в check_invariants):
      1) каждая пара лежит в бакете с индексом hash_fn(ключ, число бакетов);
      2) сумма длин всех цепочек равна len(таблицы);
      3) ключи внутри таблицы не повторяются.
    """

    INITIAL_CAPACITY = 8

    def __init__(self, capacity: int = INITIAL_CAPACITY, hash_fn=poly_hash,
                 max_load_factor: float = 0.75) -> None:
        if capacity <= 0 or not max_load_factor > 0:
            raise ValueError("Ёмкость и порог загрузки должны быть положительными")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        # max_load_factor=float("inf") отключает rehash — нужно в эксперименте,
        # где коэффициент загрузки задаётся вручную
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        """Индекс бакета для ключа при текущем числе бакетов."""
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        """Коэффициент загрузки α = размер / число бакетов."""
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        """Вставить пару или обновить значение существующего ключа.

        После вставки нового ключа при load_factor > max_load_factor
        вызвать _rehash(). Средняя сложность: TODO (обосновать в отчёте).
        Для ключей фиксированной длины в среднем амортизированно O(1 + α).
        """
        # TODO: найти ключ в своей цепочке; обновить либо добавить пару,
        # TODO: увеличить _size и при необходимости выполнить _rehash()
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored, _) in enumerate(bucket):
            if stored == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        while self.load_factor > self._max_load_factor:
            self._rehash()


    def get(self, key: str, default: object = None) -> object:
        """Вернуть значение по ключу или default, если ключа нет."""
        # TODO: просмотреть цепочку бакета ключа
        for stored, value in self._buckets[self._bucket_index(key)]:
            if stored == key:
                return value
        return default

    def delete(self, key: str) -> None:
        """Удалить ключ; если ключа нет — возбудить KeyError."""
        # TODO: удалить пару из цепочки, уменьшить _size
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored, _) in enumerate(bucket):
            if stored == key:
                bucket.pop(i)
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self) -> None:
        """Удвоить число бакетов и заново распределить все пары."""
        # TODO: создать новые бакеты и переложить пары по новым индексам
        old = self._buckets
        self._buckets = [[] for _ in range(2 * len(old))]
        for bucket in old:
            for key, value in bucket:
                self._buckets[self._bucket_index(key)].append((key, value))

    def chain_lengths(self) -> list[int]:
        """Длины всех цепочек — сырьё для гистограммы."""
        return [len(bucket) for bucket in self._buckets]


# ---------------------------------------------------------------------------
# 3. Верификация: инварианты, граничные случаи, сверка с dict
# ---------------------------------------------------------------------------


def check_invariants(table: HashTable) -> None:
    """Программная проверка инвариантов таблицы (см. docstring HashTable)."""
    n_buckets = len(table._buckets)
    seen: set[str] = set()
    for i, bucket in enumerate(table._buckets):
        for key, _value in bucket:
            assert table._hash_fn(key, n_buckets) == i, \
                f"ключ {key!r} лежит не в своём бакете"
            assert key not in seen, f"ключ {key!r} встречается дважды"
            seen.add(key)
    assert sum(table.chain_lengths()) == len(table), \
        "сумма длин цепочек не равна размеру таблицы"


def random_keys(rng: random.Random, n: int, length: int = 8) -> list[str]:
    """n различных случайных строковых ключей фиксированной длины."""
    keys: set[str] = set()
    while len(keys) < n:
        keys.add("".join(rng.choice(string.ascii_lowercase) for _ in range(length)))
    return sorted(keys)


def self_check(seed: int = 0) -> None:
    """Граничные и типовые случаи + сверка поведения с эталоном dict."""
    t = HashTable()
    assert len(t) == 0
    assert t.get("нет") is None  # отсутствующий ключ -> default
    t.put("a", 1)
    t.put("a", 2)  # обновление значения, а не дубликат
    assert len(t) == 1 and t.get("a") == 2
    t.delete("a")
    assert len(t) == 0
    try:
        t.delete("a")
        raise AssertionError("delete отсутствующего ключа обязан дать KeyError")
    except KeyError:
        pass

    # rehash: после массовой вставки α не превышает порога, ключи не теряются
    t = HashTable()
    rng = random.Random(seed)
    for key in random_keys(rng, 100):
        t.put(key, 0)
    assert len(t) == 100 and t.load_factor <= t._max_load_factor
    check_invariants(t)

    # сверка с dict на последовательности случайных операций
    t, etalon = HashTable(), {}
    keys = random_keys(rng, 40)
    for _ in range(2000):
        key, op = rng.choice(keys), rng.random()
        if op < 0.5:
            value = rng.randint(0, 999)
            t.put(key, value)
            etalon[key] = value
        elif op < 0.8:
            assert t.get(key, -1) == etalon.get(key, -1)
        elif key in etalon:
            t.delete(key)
            del etalon[key]
        assert len(t) == len(etalon)
        check_invariants(t)
        assert all(t.get(k) == v for k, v in etalon.items())

    t = HashTable(hash_fn=bad_hash)
    for i in range(6):
        t.put(f"a{i}", i)
    assert len(t._buckets) == 8 and t.load_factor == 0.75
    t.put("a6", 6)
    assert len(t._buckets) == 16 and all(t.get(f"a{i}") == i for i in range(7))
    t.delete("a3")
    assert t.get("a3", -1) == -1 and t.get("a4") == 4
    t.put("", 42)
    assert t.get("") == 42
    check_invariants(t)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Эксперимент: гистограмма длин цепочек для двух хеш-функций
# ---------------------------------------------------------------------------


def chain_length_experiment(seed: int, n_keys: int = 2000, capacity: int = 512) -> None:
    """Распределение длин цепочек: poly_hash против bad_hash на одном наборе ключей."""
    rng = random.Random(seed)
    keys = random_keys(rng, n_keys)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, name, fn, color in zip(axes, ("poly_hash", "bad_hash"),
                                   (poly_hash, bad_hash), ("#087e83", "#bf542c")):
        # ёмкость фиксирована (rehash отключён), чтобы гистограммы были сравнимы
        table = HashTable(capacity=capacity, hash_fn=fn, max_load_factor=float("inf"))
        for key in keys:
            table.put(key, 0)
        check_invariants(table)
        lengths = table.chain_lengths()
        print(f"{name}: max цепочка = {max(lengths)}, "
              f"пустых бакетов = {lengths.count(0)} из {capacity}")
        # TODO: построить гистограмму длин цепочек (matplotlib) и включить в отчёт;
        # TODO: объяснить различие распределений качеством хеш-функций.
        ax.hist(lengths, bins=[i - 0.5 for i in range(max(lengths) + 2)],
                color=color, rwidth=0.9)
        ax.set(title=name, xlabel="Длина цепочки", ylabel="Число бакетов",
               yscale="log", ylim=(0.7, capacity * 1.3))
    fig.suptitle(f"{n_keys} ключей · {capacity} бакетов · α = {n_keys / capacity:.2f}")
    plt.show()


# ---------------------------------------------------------------------------
# 5. Бенчмарк: среднее время операций от α (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096  # фиксированная ёмкость: α регулируется числом ключей
N_PROBES = 1000  # число операций get в одном замере
REPEATS = 5


def bench(fn) -> float:
    """Медиана времени выполнения fn() по REPEATS запускам, с прогревом."""
    fn()  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int) -> list[tuple[float, ...]]:
    """Поиск и обновление существующих ключей при фиксированной загрузке."""
    rng = random.Random(seed)
    rows = []
    print("мкс/операция    get       dict.get    put       dict[k]=v")
    for alpha in ALPHAS:
        n = int(CAPACITY * alpha)
        keys = random_keys(rng, n)
        table = HashTable(capacity=CAPACITY, max_load_factor=float("inf"))
        etalon = {}
        for key in keys:
            table.put(key, 0)
            etalon[key] = 0
        probes = [rng.choice(keys) for _ in range(N_PROBES)]

        def probe_table() -> None:
            for key in probes:
                table.get(key)

        def probe_dict() -> None:
            for key in probes:
                etalon.get(key)

        t_table = bench(probe_table) / N_PROBES * 1e6
        t_dict = bench(probe_dict) / N_PROBES * 1e6

        def update_table() -> None:
            for key in probes:
                table.put(key, 1)

        def update_dict() -> None:
            for key in probes:
                etalon[key] = 1

        row = (t_table, t_dict, bench(update_table) / N_PROBES * 1e6,
               bench(update_dict) / N_PROBES * 1e6)
        rows.append(row)
        print(f"α={alpha:4.2f}      " + "".join(f"{v:10.4f}" for v in row))
        check_invariants(table)
        assert len(table) == n and all(table.get(k) == v for k, v in etalon.items())
    # TODO: аналогично замерить put; построить график «время от α»;
    # TODO: в отчёте объяснить рост времени с α и разрыв с dict
    #       (реализация на C, открытая адресация, кэширование хешей).
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, title, offset in zip(axes, ("get · поиск", "put · обновление"), (0, 2)):
        for i, label, style in [(0, "HashTable", "o-"), (1, "dict", "s--")]:
            ax.loglog(ALPHAS, [r[offset + i] for r in rows], style, label=label)
        ax.set_xticks(ALPHAS, labels=[str(a) for a in ALPHAS])
        ax.set(title=title, xlabel="Загрузка HashTable (α)", ylabel="мкс/операция")
        ax.grid(alpha=0.25)
        ax.legend()
    plt.show()
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check(seed)
    chain_length_experiment(seed)
    run_benchmarks(seed)


if __name__ == "__main__":
    main()
