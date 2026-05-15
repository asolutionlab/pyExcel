import os
import re
import sqlite3
import tempfile
import uuid

import pandas as pd
from sqlalchemy import create_engine, text


CSV_ENCODINGS = ["utf-8", "utf-8-sig", "gbk", "gb18030"]


def normalize_table_name(name):
    normalized_name = re.sub(r"\W+", "_", str(name)).strip("_")
    return normalized_name or "sheet_data"


def build_temp_db_path(file_path=None):
    if file_path:
        file_name = os.path.splitext(os.path.basename(file_path))[0]
        safe_name = normalize_table_name(file_name)
    else:
        safe_name = "session"
    unique_suffix = uuid.uuid4().hex[:12]
    return os.path.join(tempfile.gettempdir(),
                        f"pyexcel_{safe_name}_{unique_suffix}.db")


def create_empty_database(db_path=None):
    target_db_path = db_path or build_temp_db_path()
    connection = sqlite3.connect(target_db_path)
    connection.close()
    return target_db_path


def clear_database_tables(db_path):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        table_names = [row[0] for row in cursor.fetchall()]
        for table_name in table_names:
            cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        connection.commit()
    finally:
        connection.close()


def remove_table_from_database(db_path, table_name):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        connection.commit()
    finally:
        connection.close()


def build_table_display_name(file_path, sheet_name=None):
    file_name = os.path.splitext(os.path.basename(file_path))[0]
    if sheet_name:
        return f"{file_name} / {sheet_name}"
    return file_name


def import_file_to_database(file_path, db_path):
    engine = create_engine(f"sqlite:///{db_path}")
    table_headers = {}
    file_name = os.path.splitext(os.path.basename(file_path))[0]
    imported_encoding = None

    if file_path.lower().endswith(".xlsx"):
        excel_data = pd.read_excel(file_path, sheet_name=None)
        for sheet_name, dataframe in excel_data.items():
            table_name = normalize_table_name(f"{file_name}_{sheet_name}")
            dataframe.to_sql(table_name, engine, if_exists="replace", index=False)
            table_headers[table_name] = {
                "headers": [str(column) for column in dataframe.columns],
                "display_name": build_table_display_name(file_path, sheet_name),
            }
    else:
        dataframe = None
        last_error = None
        for encoding in CSV_ENCODINGS:
            try:
                dataframe = pd.read_csv(file_path,
                                        encoding=encoding,
                                        low_memory=False)
                imported_encoding = encoding
                break
            except UnicodeDecodeError as error:
                last_error = error
        if dataframe is None:
            raise last_error

        table_name = normalize_table_name(file_name)
        dataframe.to_sql(table_name, engine, if_exists="replace", index=False)
        table_headers[table_name] = {
            "headers": [str(column) for column in dataframe.columns],
            "display_name": build_table_display_name(file_path),
        }

    engine.dispose()
    return {"table_headers": table_headers, "encoding": imported_encoding}


