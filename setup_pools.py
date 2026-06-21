import pandas as pd
import json
from collections import Counter
from sqlalchemy import create_engine, table
import dotenv
import os
import database_utils
from tqdm import tqdm


# engine code yoinked from main.py, I only need to run this once so i dont care that its duplicated across 2 files that much
def get_engine():
    dotenv.load_dotenv("db.env")

    con_string = f"mysql+pymysql://{os.getenv('user')}:{os.getenv('password')}@{os.getenv('host')}/{os.getenv('database')}"

    return create_engine(
        con_string,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )


def count_per_browser(df: pd.DataFrame, col: str, split_fn) -> dict:
    result = {}

    # iterate over rows
    for _, row in df.dropna(subset=["browserDetailed", col]).iterrows():
        # pull out browser
        browser = str(row["browserDetailed"]).strip()

        # around half of the fingerprints in the dataset dont have an entry for browserDetailed
        # because its so many, there is a systematic issue in the data collection causing around half of the entries to not name their browser
        # because of this im putting them all in a "no browser" pool
        if browser == "":
            browser = "_no_browser"

        # count each item
        for item in split_fn(str(row[col])):
            # safeguard for empty strings
            if not item or not item.strip():
                continue
            result.setdefault(browser, Counter())
            result[browser][item] += 1

    return result


def count_browsers(df: pd.DataFrame):
    return df["browserDetailed"].dropna().str.strip().value_counts().to_dict()


if __name__ == "__main__":
    # setup
    # same basic connection code as in main.py
    engine = get_engine()
    table_name = "extensionDataScheme"
    database_utils.test_connection(engine, "extensionDataScheme")
    # fingerprints is pandas.DataFrame
    fingerprints = database_utils.get_all_fingerprints(engine, table_name)

    # build the pools
    pools = {}

    # maps attribute name (col) to parse function
    # some attributes need to be parsed, others dont so they have lambda functions that just return the same value in a list
    # Some attributes are not in this parse map, thats because they arent actually used internally
    # by FPStalker
    # webGLJS is never used, but rendererWebGLJS and vendorWebGLJS are
    # osDetailed is never used
    # browserVersion is never used
    PARSE_MAP = {
        "userAgentHttp": (lambda x: [x]),
        "platformJS": (lambda x: [x]),
        "platformFlash": (lambda x: [x]),
        "languageHttp": (lambda x: [x]),
        "languageFlash": (lambda x: [x]),
        "pluginsJS": (database_utils.parse_pluginsJS),
        "fontsFlash": (database_utils.parse_fontsFlash),
        "canvasJS": (lambda x: [x]),
        "vendorWebGLJS": (lambda x: [x]),
        "rendererWebGLJS": (lambda x: [x]),
        "resolutionJS": (lambda x: [x]),
        "resolutionFlash": (lambda x: [x]),
        "timezoneJS": (lambda x: [x]),
        "encodingHttp": (lambda x: [x]),
        "acceptHttp": (lambda x: [x]),
        "orderHttp": (lambda x: [x]),
        "dntJS": (lambda x: [x]),
        "cookiesJS": (lambda x: [x]),
        "adBlock": (lambda x: [x]),
        "localJS": (lambda x: [x]),
        "sessionJS": (lambda x: [x]),
        "connectionHttp": (lambda x: [x]),
    }

    # count each attribute and store the results in pools
    for attr, parse_func in tqdm(PARSE_MAP.items()):
        pools[attr] = count_per_browser(fingerprints, attr, parse_func)

    # count browsers
    pools["browserDetailed"] = count_browsers(fingerprints)

    # When calculating entropy, list items such as plugins and fonts must be treated atomically, i.e. as a whole not individual plugins/fonts
    # adding 2 cols to the bottom which count the values without parsing

    pools["pluginsJSAtomic"] = count_per_browser(
        fingerprints, "pluginsJS", lambda x: [x]
    )
    pools["fontsFlashAtomic"] = count_per_browser(
        fingerprints, "fontsFlash", lambda x: [x]
    )

    with open("data/pools.json", "w") as f:
        json.dump(pools, f)
