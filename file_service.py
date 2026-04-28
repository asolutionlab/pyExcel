import hashlib
import os
import re
import tempfile

import pandas as pd
from sqlalchemy import create_engine


def normalize_table_name(name):
    normalized_name = re.sub(r"\W+", "_", str(name)).strip("_")
    return normalized_name or "sheet_data"


def build_temp_db_path(file_path):
    normalized_path = os.path.abspath(file_path)
    path_hash = hashlib.md5(normalized_path.encode("utf-8")).hexdigest()[:12]
    file_name = os.path.splitext(os.path.basename(file_path))[0]
    safe_name = normalize_table_name(file_name)
    return os.path.join(tempfile.gettempdir(),
                        f"pyexcel_{safe_name}_{path_hash}.db")


def convert_to_database(file_path):
    db_path = build_temp_db_path(file_path)
    engine = create_engine(f"sqlite:///{db_path}")
    table_headers = {}

    if file_path.lower().endswith(".xlsx"):
        excel_data = pd.read_excel(file_path, sheet_name=None)
        for sheet_name, dataframe in excel_data.items():
            table_name = normalize_table_name(sheet_name)
            dataframe.to_sql(table_name, engine, if_exists="replace", index=False)
            table_headers[table_name] = [str(column) for column in dataframe.columns]
    else:
        dataframe = pd.read_csv(file_path)
        table_name = normalize_table_name(os.path.splitext(os.path.basename(file_path))[0])
        dataframe.to_sql(table_name, engine, if_exists="replace", index=False)
        table_headers[table_name] = [str(column) for column in dataframe.columns]

    engine.dispose()
    return db_path, table_headers
