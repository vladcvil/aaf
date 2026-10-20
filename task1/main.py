from parser import parse_query
from database import Database
from printer import print_table

db = Database()

def split_by_semicolon(buffer: str):
    in_quotes = False
    for i, ch in enumerate(buffer):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == ';' and not in_quotes:
            return buffer[:i], buffer[i+1:]
    return None, buffer

def handle(ast: dict):
    t = ast["type"]

    if t == "CREATE":
        print(db.create_table(ast["table_name"], ast["columns"]))

    elif t == "INSERT":
        print(db.insert_row(ast["table_name"], ast["values"]))

    elif t == "SELECT":
        result = db.select(
            ast["table_name"],
            where=ast.get("where"),
            group_by=ast.get("group_by"),
            aggregations=ast.get("aggregations"),
        )
        print_table(result["headers"], result["rows"])

def main():
    buffer = ""

    while True:
        try:
            prompt = "> " if not buffer.strip() else "... "
            line = input(prompt)
            buffer += line + "\n"

            while True:
                cmd_str, remaining = split_by_semicolon(buffer)
                if cmd_str is None:
                    break

                buffer = remaining
                command = cmd_str.strip()
                if not command:
                    continue

                try:
                    ast = parse_query(command)
                    handle(ast)
                except Exception as err:
                    print(f"Error: {err}")

        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break

if __name__ == "__main__":
    main()
