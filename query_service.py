import pandas as pd
from sqlalchemy import create_engine, text


def execute_sql(db_path, sql_text):
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.connect() as connection:
            return pd.read_sql(text(sql_text), connection)
    finally:
        engine.dispose()


def save_dataframe_to_excel(dataframe, save_path):
    dataframe.to_excel(save_path, index=False)
