import time
from collections import Counter

from tools.classic.solve_exact import solve
from modes.classic.graph import branches
from modes.classic.value import value
from modes.classic.optimal import second_value

#====================基础配置====================

PAIRS = (8,10,12,13,14)

#====================精确价值对拍====================

def test(n):
    start = time.perf_counter()

    branches.cache_clear()
    value.cache_clear()
    second_value.cache_clear()

    ids,dist = solve(n)

    first = 0
    second = 0

    errors = Counter()
    examples = []

    for key,i in ids.items():
        _,parts = key

        expected = (dist[i]+1)//2

        if dist[i]%2:
            actual = second_value(key)
            second += 1
            stage = "second"

        else:
            actual = value(parts)
            first += 1
            stage = "first"

        if expected!=actual:
            errors[stage] += 1

            if len(examples)<10:
                examples.append((
                    parts,
                    expected,
                    actual
                ))

    elapsed = time.perf_counter()-start

    print(
        f"n={n:>2} "
        f"first={first:>8} "
        f"second={second:>8} "
        f"first_error={errors['first']:>5} "
        f"second_error={errors['second']:>5} "
        f"value={dist[0]//2:>3} "
        f"time={elapsed:.3f}s",
        flush=True
    )

    for item in examples:
        print(item)

    return sum(errors.values())

#====================初始局面检查====================

def test_initial():
    for n in range(1,23):
        parts = (("UU",1),)*n

        actual = value(parts)
        expected = 1 if n==1 else (5*n-1)//2

        assert actual==expected,(
            n,
            actual,
            expected
        )

#====================程序入口====================

def main():
    test_initial()

    total = 0

    for n in PAIRS:
        total += test(n)

    print("="*80)
    print(f"价值异常总数 {total}")
    print(f"价值缓存 {value.cache_info()}")
    print(f"半回合缓存 {second_value.cache_info()}")

if __name__=="__main__":
    main()