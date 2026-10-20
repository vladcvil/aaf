from typing import Dict, List, Any, Optional


class Table:
    def __init__(self, name: str, columns: List[Dict[str, Any]]):
        """
        columns: список словників {"name": str, "indexed": bool}
        """
        self.name = name
        self.columns = columns  
        self.col_names = [c["name"] for c in columns]
        self.rows: List[List[str]] = []

    def col_index(self, col_name: str) -> int:
        """Повертає індекс стовпця або -1 якщо не існує."""
        try:
            return self.col_names.index(col_name)
        except ValueError:
            return -1


class Database:
    def __init__(self):
        self.tables: Dict[str, Table] = {}

    #  CREATE                                                              
    def create_table(self, name: str, columns: List[Dict[str, Any]]) -> str:
        if name in self.tables:
            raise ValueError(f"Таблиця з іменем '{name}' вже існує")
        self.tables[name] = Table(name, columns)
        return f"Table {name} has been created"

    #  INSERT                                                              
    def insert_row(self, table_name: str, values: List[str]) -> str:
        table = self._get_table(table_name)

        if len(values) != len(table.col_names):
            raise ValueError(
                f"Очікується {len(table.col_names)} значень, "
                f"але передано {len(values)}"
            )

        table.rows.append(list(values))
        return f"1 row has been inserted into {table_name}"

    #  SELECT                                                              
    def select(
        self,
        table_name: str,
        where: Optional[Dict] = None,
        group_by: Optional[List[str]] = None,
        aggregations: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Повертає {"headers": [...], "rows": [[...], ...]}.
        """
        table = self._get_table(table_name)

        if where:
            self._check_col_exists(table, where["left"])
            if not where["is_literal"]:
                self._check_col_exists(table, where["right"])

        if group_by:
            for col in group_by:
                self._check_col_exists(table, col)

        if aggregations:
            for agg in aggregations:
                self._check_col_exists(table, agg["column"])

        # WHERE
        rows = self._apply_where(table, table.rows, where)

        # GROUP_BY 
        if group_by:
            headers, result_rows = self._apply_group_by(
                table, rows, group_by, aggregations or []
            )
        else:
            headers = list(table.col_names)
            result_rows = [list(r) for r in rows]

        return {"headers": headers, "rows": result_rows}

    def _get_table(self, name: str) -> Table:
        if name not in self.tables:
            raise ValueError(f"Таблиця '{name}' не існує")
        return self.tables[name]

    def _check_col_exists(self, table: Table, col_name: str):
        if table.col_index(col_name) == -1:
            raise ValueError(
                f"Стовпець '{col_name}' не існує в таблиці '{table.name}'"
            )

    #  WHERE                                                               
    def _apply_where(self, table: Table, rows: List[List[str]], where: Optional[Dict]) -> List[List[str]]:
        if where is None:
            return rows

        left_idx = table.col_index(where["left"])
        operator = where["operator"]  # тільки "<" для варіанту 2

        filtered = []
        for row in rows:
            left_val = row[left_idx]

            if where["is_literal"]:
                right_val = where["right"]
            else:
                right_idx = table.col_index(where["right"])
                right_val = row[right_idx]

            if self._compare(left_val, operator, right_val):
                filtered.append(row)

        return filtered

    @staticmethod
    def _compare(left: str, operator: str, right: str) -> bool:
        if operator == "<":
            return left < right
        if operator == ">":
            return left > right
        if operator == "=":
            return left == right
        raise ValueError(f"Невідомий оператор: '{operator}'")

    #  GROUP_BY                                                
    def _apply_group_by(
        self,
        table: Table,
        rows: List[List[str]],
        group_by: List[str],
        aggregations: List[Dict],
    ):
        gb_indices = [table.col_index(c) for c in group_by]

        groups: Dict[tuple, List[List[str]]] = {}
        for row in rows:
            key = tuple(row[i] for i in gb_indices)
            groups.setdefault(key, []).append(row)

        headers = list(group_by)
        for agg in aggregations:
            headers.append(f"{agg['function']}({agg['column']})")

        result_rows = []
        for key, group_rows in groups.items():
            result_row = list(key)  
            for agg in aggregations:
                result_row.append(
                    self._aggregate(table, group_rows, agg["function"], agg["column"])
                )
            result_rows.append(result_row)

        return headers, result_rows

    def _aggregate(
        self,
        table: Table,
        rows: List[List[str]],
        func: str,
        col_name: str,
    ) -> str:
        col_idx = table.col_index(col_name)
        values = [row[col_idx] for row in rows]

        if func == "COUNT":
            return str(len(values))

        if func == "MAX":
            return max(values)  

        if func == "LONGEST":
            return max(values, key=lambda s: (len(s), s))

        raise ValueError(f"Невідома агрегатна функція: '{func}'")
