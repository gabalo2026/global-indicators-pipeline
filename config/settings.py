import os
from enum import Enum

 
# Project root (2 levels up from this file)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class LoadMode(str, Enum):
    FULL = "full"
    INCREMENTAL = "incremental"

class Settings:
    # TTL
    BRONZE_FILE_MAX_AGE_HOURS = 24

    # Paths
    BRONZE_DATA_PATH = os.path.join(BASE_DIR, "data", "bronze")
    SILVER_DATA_PATH = os.path.join(BASE_DIR, "data", "silver")
    GOLD_DATA_PATH = os.path.join(BASE_DIR, "data", "gold")
    LOG_DATA_PATH = os.path.join(BASE_DIR, "logs")
    TESTS_PATH = os.path.join(BASE_DIR, "tests")
 
    # SQL Server
    SQL_SERVER_HOST = os.getenv("SQL_SERVER_HOST", "localhost")
    SQL_SERVER_DB = os.getenv("SQL_SERVER_DB", "GlobalIndicators")
    SQL_SERVER_USER = os.getenv("INDICATORS_DB_USER")
    SQL_SERVER_PASSWORD = os.getenv("INDICATORS_DB_PASSWORD")
    SQL_SERVER_DRIVER = os.getenv("SQL_SERVER_DRIVER", "ODBC Driver 18 for SQL Server")
    SQL_SERVER_TRUST_CERTIFICATE = os.getenv("SQL_SERVER_TRUST_CERTIFICATE", "yes")
    SQL_SERVER_ENCRYPT = os.getenv("SQL_SERVER_ENCRYPT", "yes")
    SQL_SERVER_LOGIN_TIMEOUT = int(os.getenv("SQL_SERVER_LOGIN_TIMEOUT", "30"))
    SQL_SERVER_FAST_EXECUTEMANY = True
    SQL_SERVER_STAGE_SCHEMA = 'stage'
    SQL_SERVER_GOLD_SCHEMA = 'gold'

    # Logging
    LOG_FILE = os.path.join(LOG_DATA_PATH, "pipeline.log")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    LOAD_MODE = LoadMode(os.getenv("LOAD_MODE", "full"))
 
    # API request
    API_REQUEST_TIMEOUT = 10

    # World Bank API
    WORLD_BANK_BASE_URL = "https://api.worldbank.org/v2"
    WORLD_BANK_INDICATORS_URL = f"{WORLD_BANK_BASE_URL}/country/<country_code>/indicator/<indicator_code>"
    WORLD_BANK_COUNTRIES_URL = f"{WORLD_BANK_BASE_URL}/country/<country_code>"
    WORLD_BANK_NAMESPACE = "http://www.worldbank.org"
    NS = {"wb": WORLD_BANK_NAMESPACE}
    PAGE_FORMAT = "json"
    PER_PAGE = 500

    # Our world in data
    OWID_URL = "https://ourworldindata.org/grapher/<slug>.csv?v=1&csvType=full&useColumnShortNames=true"
    OWID_HEADERS = {"User-Agent": "global-indicators-pipeline/1.0 (learning project)"}

    # Datasets
    DATASETS = [
        {
            "code": "SP.POP.TOTL", 
            "source": "world_bank", 
            "category": "indicator",
            "data_file": "data.json"
        },
        {
            "code": "countries", 
            "source": "world_bank", 
            "category": "countries",
            "data_file": "data.xml"
        },
        {
            "code": "co-emissions-per-capita", 
            "source": "owid", 
            "category": "indicator", 
            "value_column": "emissions_total_per_capita",
            "data_file": "data.csv"
        },
    ]
