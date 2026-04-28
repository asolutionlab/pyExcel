import re
import re


def quote_field_name(field_name):
    return f'"{field_name}"'


def normalize_expression_symbols(expression):
    return (expression.replace("，", ",").replace("（", "(").replace("）", ")")
            .replace("＋", "+").replace("－", "-").replace("＊", "*")
            .replace("／", "/").replace("％", "%"))


def normalize_expression(expression, available_fields):
    normalized_expression = normalize_expression_symbols(expression)
    for field_name in sorted(available_fields, key=len, reverse=True):
        pattern = rf'(?<!["\w]){re.escape(field_name)}(?!["\w])'
        normalized_expression = re.sub(pattern,
                                       quote_field_name(field_name),
                                       normalized_expression)
    return normalized_expression


def format_sql(table_name, select_clause, where_sql, group_fields, order_fields):
    sql_lines = [
        f"-- 表: {table_name}", f"SELECT {select_clause}",
        f'FROM "{table_name}"'
    ]
    if where_sql:
        sql_lines.append("WHERE")
        sql_lines.append(f"    {where_sql}")
    if group_fields:
        sql_lines.append("GROUP BY")
        sql_lines.append("    " + ", ".join(group_fields))
    if order_fields:
        sql_lines.append("ORDER BY")
        sql_lines.append("    " + ", ".join(order_fields))
    sql_lines[-1] = sql_lines[-1] + ";"
    return "\n".join(sql_lines)


def build_in_condition(field_name, operator, raw_value):
    normalized_input_value = raw_value.replace("，", ",")
    in_values = [
        value.strip() for value in normalized_input_value.split(",")
        if value.strip()
    ]
    if not in_values:
        return "", False
    escaped_in_values = [
        "'" + value.replace("'", "''") + "'" for value in in_values
    ]
    return f'"{field_name}" {operator} ({", ".join(escaped_in_values)})', True


def build_table_sql(table_name, rows_state):
    display_fields = []
    condition_fields = []
    group_fields = []
    order_fields = []
    left_parenthesis_count = 0
    right_parenthesis_count = 0
    condition_row_indexes = []

    for row_state in rows_state:
        row_index = row_state["row_index"]
        field_name = row_state["field_name"]
        if row_state["display"]:
            display_fields.append(f'"{field_name}"')
        if row_state["condition"]:
            left_parenthesis = row_state["left_parenthesis"]
            connector = row_state["connector"]
            operator = row_state["operator"]
            input_value = row_state["input_value"]
            right_parenthesis = row_state["right_parenthesis"]
            if operator in ["IS NULL", "IS NOT NULL"] or input_value:
                normalized_input_value = input_value.replace("，", ",")
                if operator in ["IS NULL", "IS NOT NULL"]:
                    condition_body = f'"{field_name}" {operator}'
                elif operator in ["IN", "NOT IN"]:
                    condition_body, has_value = build_in_condition(
                        field_name, operator, input_value)
                    if not has_value:
                        continue
                else:
                    escaped_value = normalized_input_value.replace("'", "''")
                    condition_body = f'"{field_name}" {operator} \'{escaped_value}\''
                condition_row_indexes.append(row_index)
                left_parenthesis_count += left_parenthesis.count("(")
                right_parenthesis_count += right_parenthesis.count(")")
                condition_sql = f"{left_parenthesis}{condition_body}{right_parenthesis}"
                condition_fields.append((connector, condition_sql, row_index))

        if row_state["group"]:
            group_fields.append(f'"{field_name}"')
        sort_value = row_state["sort"]
        if sort_value == "升序":
            order_fields.append(f'"{field_name}" ASC')
        elif sort_value == "降序":
            order_fields.append(f'"{field_name}" DESC')

    if left_parenthesis_count != right_parenthesis_count:
        return {
            "table_name": table_name,
            "sql": "",
            "error": "SQL 条件括号不匹配，请检查高亮行的左括号和右括号数量。",
            "error_rows": condition_row_indexes,
        }

    select_clause = ", ".join(display_fields) if display_fields else "*"
    where_sql = ""
    if condition_fields:
        where_sql = condition_fields[0][1]
        for connector, condition_sql, _ in condition_fields[1:]:
            where_sql += f" {connector} {condition_sql}"

    return {
        "table_name": table_name,
        "sql": format_sql(table_name, select_clause, where_sql, group_fields,
                          order_fields),
        "error": "",
        "error_rows": [],
    }
