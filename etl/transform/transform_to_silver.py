import os
import pandas as pd

from config.settings import Settings
from utils.file_utils import get_folder_path, get_silver_path, ensure_directory_exists
from transformations.indicator import world_bank_indicators_to_frame, owid_indicators_to_frame
from etl.transform.readers import read_bytes, read_json
from etl.transform.writers import write_parquet


def convert_world_bank_indicator(data, dataset_info):
    return world_bank_indicators_to_frame(data, dataset_info["code"])


def convert_owid_indicator(data, dataset_info):
    return owid_indicators_to_frame(data, dataset_info["code"], dataset_info["value_column"])


MAP_FUNCTIONS = {
    ("world_bank", "indicator"): (convert_world_bank_indicator, read_json),
    ("owid", "indicator"): (convert_owid_indicator, read_bytes),
}


def transform_indicator_dataset(logger, batch_id, dataset_info: dict):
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


def transform_indicators(logger, batch_id):
    frames = []
    for dataset_info in Settings.DATASETS:
        if dataset_info["category"] != "indicator":
            continue
        frames.append(transform_indicator_dataset(logger, batch_id, dataset_info))

    try:
        logger.info(f"Stacking dataframes")
        df = pd.concat(frames, ignore_index=True)
        logger.info("Dataframes were stacked successfully")
    except Exception as e:
        logger.error(f"Failed to stack dataframes: {e}")
        raise

    silver_path = get_silver_path(Settings.SILVER_DATA_PATH, "indicators", batch_id)
    silver_file_path = os.path.join(silver_path, "data.parquet")

    ensure_directory_exists(silver_path)

    try:
        logger.info(f"Saving indicators data to {silver_file_path}")
        write_parquet(df, silver_file_path)
        logger.info("Indicators data was saved successfully")
    except Exception as e:
        logger.error(f"Failed to save indicators data: {e}")
        raise
