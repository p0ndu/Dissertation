##########################################
# main.py

import dotenv
import os
import json
from sqlalchemy import create_engine
import pandas as pd
from hashlib import sha1

import database_utils
import strategy_context


# connects to fp-stalker database
def get_engine():

    con_string = f"mysql+pymysql://{os.getenv('user')}:{os.getenv('password')}@{os.getenv('host')}/{os.getenv('database')}"

    return create_engine(
        con_string,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )


def setup():
    # connection details
    dotenv.load_dotenv("db.env")

    # attribute pools
    with open("data/pools.json", "r") as f:
        attribute_pools = json.load(f)

    return get_engine(), attribute_pools


def hash_required_fields(config, fingerprint):
    # check if each attribute that was changed has a corresponding hashed col
    for changed_attr in config.keys():
        hashed_name = changed_attr + "Hashed"

        # if it exists hash it and put it in that col
        if hashed_name in fingerprint:
            to_hash = fingerprint[changed_attr]
            # encode because it needs to be a bytes object to use the buffer API
            # hexdigest to turn it back to a string from the hash object
            fingerprint[hashed_name] = sha1(to_hash.encode()).hexdigest()

    return fingerprint


# tests for connection to table_name


if __name__ == "__main__":
    table_name = "extensionDataScheme"
    example_config = {
        "pluginsJS": "randomise",
        "fontsFlash": "randomise",
        "languageHttp": "standardise",
        "platformJS": "zero",
    }

    engine, attribute_pools = setup()
    database_utils.test_connection(engine, "extensionDataScheme")

    fp = database_utils.get_single_fingerprint(engine, table_name, 4)

    factory = strategy_context.ContextFactory(example_config, fp, attribute_pools)
    contexts = factory.get_contexts()

    #  res = contexts[0].execute_strategy()

    #  print(f"len before: {len(plugins)}\nlen after: {len(res)}")

    #  print(f"Value of plugins before:\n{plugins}")
    #  print(f"\nValue of plugins after: \n {res}")

    new_fingerprint = fp.copy()

    for strat in contexts:
        new_fingerprint.at[fp.index[0], strat[0]] = strat[1].execute_strategy()

    #  example_config = {
    #      "pluginsJS": "randomise",
    #      "fontsFlash": "randomise",
    #      "languageHttp": "standardise",
    #      "platformJS": "zero",
    #  }
    #
    # Joinked from stack overflow, just makes pandas print dataframes easier
    # Source - https://stackoverflow.com/a/30691921
    # Posted by tsvikas, modified by community. See post 'Timeline' for change history
    # Retrieved 2026-04-29, License - CC BY-SA 4.0
    #
    #  with pd.option_context(
    #      "display.max_rows", None, "display.max_columns", None
    #  ):  # more options can be specified also
    #      print("Old fingerprint:")
    #      print(f"pluginJS: \n{fp['pluginsJS']}")
    #      print(f"fontsFlash: \n{fp['fontsFlash']}")
    #      print(f"languageHttp: \n{fp['languageHttp']}")
    #      print(f"platformJS: \n{fp['platformJS']}")
    #      print("\n")

    #      print("New fingerprint:")
    #      print(f"pluginJS: \n{new_fingerprint['pluginsJS']}")
    #      print(f"fontsFlash: \n{new_fingerprint['fontsFlash']}")
    #      print(f"languageHttp: \n{new_fingerprint['languageHttp']}")
    #      print(f"platformJS: \n{new_fingerprint['platformJS']}")
    #      print("\n")

    print("=======================Now hashing=========================\n")

    new_fingerprint = hash_required_fields(example_config, fingerprint=new_fingerprint)

    print(f"Full fingerprint after attempting to hash")

    with pd.option_context(
        "display.max_rows", None, "display.max_columns", None
    ):  # more options can be specified also
        print(new_fingerprint)
