import os
import pandas as pd

from config.settings import Settings
from utils.file_utils import get_folder_path, get_silver_path, ensure_directory_exists
from transformations.indicator import world_bank_indicators_to_frame, owid_indicators_to_frame
from transformations.country import countries_to_frame
from etl.transform.readers import read_bytes, read_json, read_xml
from etl.transform.writers import write_parquet


def convert_world_bank_indicator(data, dataset_info):
    return world_bank_indicators_to_frame(data, dataset_info["code"])


def convert_owid_indicator(data, dataset_info):
    return owid_indicators_to_frame(data, dataset_info["code"], dataset_info["value_column"])


def convert_countries(data, dataset_info):
    return countries_to_frame(data)


MAP_FUNCTIONS = {
    ("world_bank", "indicator"): (convert_world_bank_indicator, read_json),
    ("world_bank", "countries"): (convert_countries, read_xml),
    ("owid", "indicator"): (convert_owid_indicator, read_bytes),
}


def transform_dataset(logger, batch_id, dataset_info: dict):
    source = dataset_info["source"]
    category = dataset_info["category"]
    dataset = dataset_info["code"]
    data_file = dataset_info["data_file"]

    try:
        convert_func, read_func = MAP_FUNCTIONS[(source, category)]
    except KeyError as e:
        logger.error(f"No convertor for source '{source}' and category '{category}': {e}")
        raise

    bronze_path = get_folder_path(Settings.BRONZE_DATA_PATH, source, dataset, batch_id)
    bronze_file_path = os.path.join(bronze_path, data_file)

    try:
        logger.info(f"Reading '{dataset}' dataset from {bronze_file_path}")
        data = read_func(bronze_file_path)
        logger.info(f"'{dataset}' dataset was read successfully")
    except Exception as e:
        logger.error(f"Failed to read '{dataset}' from {bronze_file_path}: {e}")
        raise

    try:
        logger.info(f"Converting '{dataset}' data to dataframe")
        df = convert_func(data, dataset_info)
        logger.info(f"'{dataset}' data was converted successfully")
    except Exception as e:
        logger.error(f"Failed to convert '{dataset}' data to dataframe: {e}")
        raise

    return df


def transform_table(logger, batch_id, category, table):
    frames = []
    for dataset_info in Settings.DATASETS:
        if dataset_info["category"] != category:
            continue
        frames.append(transform_dataset(logger, batch_id, dataset_info))

    try:
        logger.info("Stacking dataframes")
        df = pd.concat(frames, ignore_index=True)
        logger.info("Dataframes were stacked successfully")
    except Exception as e:
        logger.error(f"Failed to stack dataframes: {e}")
        raise

    silver_path = get_silver_path(Settings.SILVER_DATA_PATH, table, batch_id)
    silver_file_path = os.path.join(silver_path, "data.parquet")

    ensure_directory_exists(silver_path)

    try:
        logger.info(f"Saving {table} data to {silver_file_path}")
        write_parquet(df, silver_file_path)
        logger.info(f"{table} data was saved successfully")
    except Exception as e:
        logger.error(f"Failed to save {table} data: {e}")
        raise


def transform_to_silver(logger, batch_id):
    try:
        logger.info("Transforming 'indicator' data")
        transform_table(logger, batch_id, "indicator", "indicators")
        logger.info("'indicator' data was transformed successfully")
    except Exception as e:
        logger.error("Failed to transform 'indicator' data: {e}")
        raise

    try:
        logger.info("Transforming 'countries' data")
        transform_table(logger, batch_id, "countries", "countries")
        logger.info("'countries' data was transformed successfully")
    except Exception as e:
        logger.error("Failed to transform 'countries' data: {e}")
        raise
