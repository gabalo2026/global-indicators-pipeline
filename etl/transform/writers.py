from etl.extract.writers import atomic_write


def write_parquet(df, file_path):
    with atomic_write(file_path, mode="wb") as file:
        df.to_parquet(file)
