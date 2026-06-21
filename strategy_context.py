#######################
# strategy_context.py

# Strategy context class
# This class should handle the execution of strategies it is given


import AFPT
import pandas as pd
import database_utils
import main

# For conversion
ZERO = "zero"
STANDARDISE = "standardise"
RANDOMISE = "randomise"

STRATEGY_MAP = {
    ZERO: AFPT.ZeroStrategy,
    STANDARDISE: AFPT.StandardiseStrategy,
    RANDOMISE: AFPT.RandomiseStrategy,
}

ATOMIC_STANDARDISE_ATTRS = {
    "pluginsJS",
    "fontsFlash",
}


# Helper funcs for readability
def is_atomic_standardise(attr, strategy):
    return strategy == STANDARDISE and attr in ATOMIC_STANDARDISE_ATTRS


# returns the required sub-pool
def get_correct_pool(total_pool, attribute, browser_name):
    attr_pool = total_pool[attribute]
    return attr_pool.get(browser_name) or attr_pool["_no_browser"]


def select_pool(key, strat, pools, browser):
    # Zero doesnt need a pool
    if strat not in (STANDARDISE, RANDOMISE):
        return None

    pool_name = key

    # overwrite to atomic pool if using standardise on a list
    if strat == STANDARDISE and key in ATOMIC_STANDARDISE_ATTRS:
        pool_name = f"{key}Atomic"

    return get_correct_pool(pools, pool_name, browser)


# TODO: Fix this function never returning anything, issue seems to be on line 62
def get_standardise_val(strat, pool, val):
    if strat == STANDARDISE and pool is not None:
        result = max(pool, key=pool.get)
        return result

    return val


class Context:
    # requires self to be passed in so to do the equivalent of this. from c#
    # it gets it automatically i think? you dont need to pass in the self
    def __init__(self, strategy: AFPT.Strategy, data: AFPT.StrategyInput | None):
        self.__strategy = strategy
        self.__data = data

    def set_strategy(self, strategy: AFPT.Strategy):
        self.__strategy = strategy

    def set_data(self, data: AFPT.StrategyInput):
        self.__data = data

    def get_data(self):
        return self.__data

    def get_strategy(self):
        return self.__strategy

    # run strategies via their interaface
    def execute_strategy(self):
        # print(f"Executing strategy: {self.__strategy}")
        # print(f"Data passed: {self.__data}")
        return self.__strategy.apply(self.__data)


def build_context(attribute, strategy_name, fingerprint, pools):
    # fetch strategy, parse/serialiation funcs and browser
    strategy_object = STRATEGY_MAP[strategy_name]()
    parse_and_serialise = database_utils.lookup_parse_serialise(attribute)
    browser = fingerprint["browserDetailed"]

    if browser == "":
        browser = "_no_browser"

    # fetch correct sub-pool
    pool = select_pool(attribute, strategy_name, pools, browser)

    # prepare value
    original_val = fingerprint[attribute]
    value = get_standardise_val(strategy_name, pool, original_val)

    # build input for Context
    input_data = AFPT.StrategyInput(value, attribute, pool, parse_and_serialise)

    return Context(strategy_object, input_data)


class ContextFactory:
    def __init__(
        self,
        config: dict[str, str],
        fingerprint: pd.DataFrame,
        pools: dict[str, dict[str, dict[str, int]]],
    ):

        # DEBUG
        #  print("Initialising ContextFactory instance")
        #  print(self)
        #  print("\n\n")

        self.__config = config
        self.__contexts = []

        for attr, strat in config.items():
            self.__contexts.append(
                (attr, build_context(attr, strat, fingerprint, pools))
            )

    def get_contexts(self):
        return self.__contexts

    def get_config(self):
        return self.__config


if __name__ == "__main__":
    table_name = "extensionDataScheme"
    config = database_utils.load_json("configs/randomise_all.json")
    engine, attribute_pools = main.setup()

    fp = database_utils.get_single_fingerprint(engine, table_name, 26).iloc[0]

    # Source - https://stackoverflow.com/a/30691921
    # Posted by tsvikas, modified by community. See post 'Timeline' for change history
    # Retrieved 2026-06-15, License - CC BY-SA 4.0

    with pd.option_context(
        "display.max_rows", None, "display.max_columns", None
    ):  # more options can be specified also
        print(fp)

    fac = ContextFactory(config["strategies"], fp, attribute_pools)
    contexts = fac.get_contexts()

    for a, c in contexts:
        print(f"Randomising attribute {a}")
        fp[a] = c.execute_strategy()

    with pd.option_context(
        "display.max_rows", None, "display.max_columns", None
    ):  # more options can be specified also
        print(fp)
