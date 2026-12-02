import random
import time

from database import Database
from parser import parse_query


def run(db, sql):
    ast = parse_query(sql)
    if ast["type"] == "CREATE":
        return db.create_table(ast["table_name"], ast["columns"])
    if ast["type"] == "INSERT":
        return db.insert_row(ast["table_name"], ast["values"])
    return db.select(ast["table_name"], ast["where"], ast["group_by"], ast["aggregations"])


def measure(db, sql, repeats=100):
    start = time.perf_counter()
    for _ in range(repeats):
        result = run(db, sql)
    return (time.perf_counter() - start) * 1000 / repeats, result


print('Запит: SELECT FROM ... WHERE id < "00010" (завжди знаходить 10 рядків)\n')
print("Рядків | INSERT без індексу, мс | INSERT з індексом, мс | SELECT без індексу, мс | SELECT з індексом, мс | Прискорення SELECT")

for n in [1000, 2000, 5000, 10000]:
    db = Database()
    run(db, "CREATE plain (id, name)")
    run(db, "CREATE indexed (id INDEXED, name)")

    ids = list(range(n))
    random.shuffle(ids)

    start = time.perf_counter()
    for i in ids:
        run(db, f'INSERT plain ("{i:05d}", "cat{i}")')
    insert1 = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    for i in ids:
        run(db, f'INSERT indexed ("{i:05d}", "cat{i}")')
    insert2 = (time.perf_counter() - start) * 1000

    t1, r1 = measure(db, 'SELECT FROM plain WHERE id < "00010"')
    t2, r2 = measure(db, 'SELECT FROM indexed WHERE id < "00010"')
    assert sorted(r1["rows"]) == sorted(r2["rows"])

    print(f"{n:6} | {insert1:22.1f} | {insert2:21.1f} | {t1:22.3f} | {t2:21.3f} | x{t1 / t2:.0f}")
