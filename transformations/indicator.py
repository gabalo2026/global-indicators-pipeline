def get_indicator_info(records):
    return [
        {"country": record["countryiso3code"], "date": record["date"], "value": record["value"]} 
        for record in records
    ]

