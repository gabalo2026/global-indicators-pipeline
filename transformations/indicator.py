import pandas as pd
import io


def get_indicator_info(records):
    return [
        {"country": record["countryiso3code"], "date": record["date"], "value": record["value"]} 
        for record in records
    ]


def world_bank_indicators_to_frame(records, indicator_code):
    df = pd.DataFrame(get_indicator_info(records), columns=['country', 'date', 'value'])

    # rename
    df = df.rename(columns={'country': 'country_code', 'date': 'year'})
    # add new columns
    df["source"] = "world_bank"
    df["indicator_code"] = indicator_code
    # reorder the columns
    df = df[['country_code', 'indicator_code', 'year', 'value', 'source']]
    # removes the group rows (empty country code). 
    # reset_index: avoid having gaps in the index
    df = df[df["country_code"] != ""].reset_index(drop=True)
    # change columns data type
    df["year"] = df["year"].astype("int64")
    df["value"] = df["value"].astype("float64")

    return df


OWID_COUNTRY_CODE_MAP = {
    'OWID_KOS': 'XKX',
}

def owid_indicators_to_frame(csv_bytes, indicator_code, value_column):
    bytes_io = io.BytesIO(csv_bytes)
    df = pd.read_csv(bytes_io)

    # rename
    df = df.rename(columns={'code': 'country_code', value_column: 'value'})
    # add new columns
    df["source"] = "owid"
    df["indicator_code"] = indicator_code
    # reorder the columns
    df = df[['country_code', 'indicator_code', 'year', 'value', 'source']]
    # map country codes
    df["country_code"] = df["country_code"].replace(OWID_COUNTRY_CODE_MAP)
    # removes the group rows (empty country code). 
    df = df.dropna(subset=["country_code"])
    # remove the rows whose code starts with OWID_
    # reset_index: avoid having gaps in the index
    mask = ~df["country_code"].str.startswith("OWID_")
    df = df[mask].reset_index(drop=True)
    # change columns data type
    df["year"] = df["year"].astype("int64")
    df["value"] = df["value"].astype("float64")

    return df
