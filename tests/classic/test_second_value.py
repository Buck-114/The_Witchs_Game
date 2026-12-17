from modes.classic.greedy import second_value
from tools.classic.solve_exact import solve


#====================半回合价值对拍====================

def verify(n):
    ids,dist = solve(n)

    count = 0

    for key,i in ids.items():
        parts = key[1]

        if not parts:
            continue

        if parts[0][0][0]!="C":
            continue

        exact = (dist[i]+1)//2
        estimate = second_value(key)

        assert estimate==exact,(
            key,
            estimate,
            exact
        )

        count += 1

    print(
        f"n={n} "
        f"states={count} "
        f"errors=0",
        flush=True
    )


#====================程序入口====================

if __name__=="__main__":
    for n in range(1,15):
        verify(n)