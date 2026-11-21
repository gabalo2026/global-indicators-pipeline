import pandas as pd
from config.settings import Settings


def _find_attr(element, path, namespaces, attr, default=None):
    node = element.find(path, namespaces)
    return node.get(attr, default) if node is not None else default

def get_country_info(countries):
    return [
        {
            "country_code": country.get("id"),
            "country_name": country.findtext("wb:name", namespaces=Settings.NS),
            "region": _find_attr(country, "wb:region", Settings.NS, "id"),
            "income_level": _find_attr(country, "wb:incomeLevel", Settings.NS, "id"),
        } 
        for country in countries
    ]


def countries_to_frame(countries):
    columns_names = ['country_code', 'country_name', 'region', 'income_level']
    return pd.DataFrame(get_country_info(countries), columns=columns_names)
