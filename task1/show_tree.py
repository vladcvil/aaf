from database import Database
from parser import parse_query


def show(node, depth=0):
    if node is None:
        return
    show(node.right, depth + 1)
    print("          " * depth + f"{node.key} {node.row_indices}")
    show(node.left, depth + 1)


db = Database()
ast = parse_query("CREATE cats (id INDEXED, name)")
db.create_table(ast["table_name"], ast["columns"])
tree = db.tables["cats"].indexes["id"]

for key in ["10", "20", "30", "40", "50", "25", "20"]:
    ast = parse_query(f'INSERT cats ("{key}", "cat{key}")')
    db.insert_row(ast["table_name"], ast["values"])
    print(f'--- після INSERT "{key}" ---')
    show(tree.root)
    print()
