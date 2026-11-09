import os

from connectors.world_bank_client import WorldBankClient
from connectors.owid_client import OWIDClient
from connectors.request_client import RequestClientError
from config.settings import Settings
from utils.file_utils import ensure_directory_exists, get_folder_path, is_file_fresh
from etl.extract.writers import write_json, write_bytes, write_xml


def extract_worldbank_indicators(client: WorldBankClient, dataset: str):
    return client.fetch_indicator(dataset)


def extract_worldbank_countries(client: WorldBankClient, dataset: str):
    return client.fetch_countries()


def extract_owid(client: OWIDClient, dataset: str):
    return client.download_indicator(dataset)


MAP_FUNCTIONS = {
    ("world_bank", "indicator"): (WorldBankClient, extract_worldbank_indicators, write_json),
    ("world_bank", "countries"): (WorldBankClient, extract_worldbank_countries, write_xml),
    ("owid", "indicator"): (OWIDClient, extract_owid, write_bytes),
}


def extract_dataset(logger, batch_id, dataset_info: dict, force: bool = False):
    source = dataset_info["source"]
    category = dataset_info["category"]
    dataset = dataset_info["code"]
    data_file = dataset_info["data_file"]

    try:
        client_cls, extractor_func, write_func = MAP_FUNCTIONS[(source, category)]
    except KeyError as e:
        logger.error(f"No extractor for source '{source}' and category '{category}': {e}")
        raise

    bronze_path = get_folder_path(Settings.BRONZE_DATA_PATH, source, dataset, batch_id)
    bronze_file_path = os.path.join(bronze_path, data_file)

    if not force and is_file_fresh(bronze_file_path, Settings.BRONZE_FILE_MAX_AGE_HOURS):
        logger.info(f"Using existing bronze file '{bronze_file_path}' (fresh within {Settings.BRONZE_FILE_MAX_AGE_HOURS}h)")
        return

    try:
        logger.info(f"Downloading '{dataset}' from {source}")
        data = extractor_func(client_cls(logger), dataset)
        logger.info(f"'{dataset}' dataset was downloaded successfully")
    except (RequestClientError) as e:
        logger.error(f"Failed to download '{dataset}' from {source}: {e}")
        raise

    ensure_directory_exists(bronze_path)

    try:
        logger.info(f"Saving '{dataset}' dataset to {bronze_file_path}")
        write_func(data, bronze_file_path)
        logger.info(f"'{dataset}' dataset was saved successfully")
    except Exception as e:
        logger.error(f"Failed to save '{dataset}' to {bronze_file_path}: {e}")
        raise


def extract_to_bronze(logger, batch_id, force: bool = False):
    """Download every dataset listed in Settings.DATASETS and save it to the bronze layer."""
    for dataset in Settings.DATASETS:
        extract_dataset(logger, batch_id, dataset, force)
