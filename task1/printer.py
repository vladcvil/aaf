# Модуль форматування виводу таблиць (Етап 2)

def print_table(headers, rows):
    widths = [len(h) for h in headers]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(value))

    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    print(line)
    print("| " + " | ".join(h.center(w) for h, w in zip(headers, widths)) + " |")
    print(line)
    for row in rows:
        print("| " + " | ".join(v.center(w) for v, w in zip(row, widths)) + " |")
    print(line)
