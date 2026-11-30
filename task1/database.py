from typing import Dict, List, Any, Optional, Tuple
from index import AVLIndex


class Table:
    def __init__(self, name: str, columns: List[Dict[str, Any]]):
        """
        columns: список словників {"name": str, "indexed": bool}
        """
        self.name = name
        self.columns = columns
        self.col_names = [c["name"] for c in columns]
        self.rows: List[List[str]] = []
        self.indexes: Dict[str, AVLIndex] = {
            c["name"]: AVLIndex() for c in columns if c["indexed"]
        }

    def col_index(self, col_name: str) -> int:
        """Повертає індекс стовпця або -1 якщо не існує."""
        try:
            return self.col_names.index(col_name)
        except ValueError:
            return -1


class Database:
    def __init__(self):
        self.tables: Dict[str, Table] = {}

    # CREATE
    def create_table(self, name: str, columns: List[Dict[str, Any]]) -> str:
        if name in self.tables:
            raise ValueError(f"Таблиця з іменем '{name}' вже існує")
        self.tables[name] = Table(name, columns)
        return f"Table {name} has been created"

    # INSERT
    def insert_row(self, table_name: str, values: List[str]) -> str:
        table = self._get_table(table_name)

        if len(values) != len(table.col_names):
            raise ValueError(
                f"Очікується {len(table.col_names)} значень, "
                f"але передано {len(values)}"
            )

        row = list(values)
        row_idx = len(table.rows)
        table.rows.append(row)

        for col_idx, col in enumerate(table.columns):
            if col["indexed"]:
                table.indexes[col["name"]].insert(row[col_idx], row_idx)

        return f"1 row has been inserted into {table_name}"

    # SELECT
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

        aggs = aggregations or []
        can_use_where_index = (
            where is not None
            and where["is_literal"]
            and where["left"] in table.indexes
        )

        if not group_by:
            rows = self._filter_rows(table, where)
            return {
                "headers": list(table.col_names),
                "rows": [list(r) for r in rows],
            }

        if can_use_where_index:
            rows = self._filter_rows(table, where)
            headers, result_rows = self._apply_group_by(table, rows, group_by, aggs)
            return {"headers": headers, "rows": result_rows}

        indexed_gb_pos = self._find_indexed_group_col(table, group_by)
        if indexed_gb_pos is not None:
            headers, result_rows = self._apply_group_by_with_index(
                table, where, group_by, indexed_gb_pos, aggs
            )
            return {"headers": headers, "rows": result_rows}

        rows = self._filter_rows(table, where)
        headers, result_rows = self._apply_group_by(table, rows, group_by, aggs)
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

    @staticmethod
    def _find_indexed_group_col(table: Table, group_by: List[str]) -> Optional[int]:
        for pos, col_name in enumerate(group_by):
            if col_name in table.indexes:
                return pos
        return None

    # WHERE
    def _filter_rows(self, table: Table, where: Optional[Dict]) -> List[List[str]]:
        if where is None:
            return table.rows

        if where["is_literal"] and where["left"] in table.indexes:
            indices = table.indexes[where["left"]].find_less_than(where["right"])
            return [table.rows[i] for i in indices]

        return self._apply_where(table, table.rows, where)

    def _apply_where(
        self, table: Table, rows: List[List[str]], where: Optional[Dict]
    ) -> List[List[str]]:
        if where is None:
            return rows

        left_idx = table.col_index(where["left"])
        operator = where["operator"]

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
        raise ValueError(f"Невідомий оператор: '{operator}'")

    # GROUP_BY
    def _build_group_headers(
        self, group_by: List[str], aggregations: List[Dict]
    ) -> List[str]:
        headers = list(group_by)
        for agg in aggregations:
            headers.append(f"{agg['function']}({agg['column']})")
        return headers

    def _apply_group_by(
        self,
        table: Table,
        rows: List[List[str]],
        group_by: List[str],
        aggregations: List[Dict],
    ) -> Tuple[List[str], List[List[str]]]:
        gb_indices = [table.col_index(c) for c in group_by]

        groups: Dict[tuple, List[List[str]]] = {}
        for row in rows:
            key = tuple(row[i] for i in gb_indices)
            groups.setdefault(key, []).append(row)

        headers = self._build_group_headers(group_by, aggregations)
        result_rows = []
        for key, group_rows in groups.items():
            result_row = list(key)
            for agg in aggregations:
                result_row.append(
                    self._aggregate(table, group_rows, agg["function"], agg["column"])
                )
            result_rows.append(result_row)

        return headers, result_rows

    def _apply_group_by_with_index(
        self,
        table: Table,
        where: Optional[Dict],
        group_by: List[str],
        indexed_pos: int,
        aggregations: List[Dict],
    ) -> Tuple[List[str], List[List[str]]]:
        indexed_col = group_by[indexed_pos]
        other_positions = [i for i in range(len(group_by)) if i != indexed_pos]
        other_col_indices = [table.col_index(group_by[i]) for i in other_positions]

        headers = self._build_group_headers(group_by, aggregations)
        result_rows: List[List[str]] = []

        for val, row_indices in table.indexes[indexed_col].iter_groups():
            bucket_rows = [table.rows[i] for i in row_indices]
            if where is not None:
                bucket_rows = self._apply_where(table, bucket_rows, where)
                if not bucket_rows:
                    continue

            if not other_col_indices:
                result_row = [val]
                for agg in aggregations:
                    result_row.append(
                        self._aggregate(table, bucket_rows, agg["function"], agg["column"])
                    )
                result_rows.append(result_row)
            else:
                subgroups: Dict[tuple, List[List[str]]] = {}
                for row in bucket_rows:
                    subkey = tuple(row[idx] for idx in other_col_indices)
                    subgroups.setdefault(subkey, []).append(row)

                for subkey, group_rows in subgroups.items():
                    full_key = [None] * len(group_by)
                    full_key[indexed_pos] = val
                    for pos, sub_val in zip(other_positions, subkey):
                        full_key[pos] = sub_val

                    result_row = list(full_key)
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
