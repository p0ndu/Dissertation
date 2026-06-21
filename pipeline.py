##########################################
# pipeline.py

import sys
import os
import json
import pandas as pd
import time
from tqdm import tqdm

import main
import database_utils
import strategy_context
import run_fpstalker
import analyse
from entropy import calculate_entropy


def load_json(filepath="/configs/example_config.json"):
    # Config structure:
    # {"name": "name of experiment",
    #  "output_table": "name of mariadb table to be stored in",
    #  "strategies": {
    #   "cookiesJS": "zero", ... }
    # }

    with open(filepath, "r") as f:
        return json.load(f)


def save_file(data, path: str):
    with open(path, "w") as f:
        json.dump(data, f)


def display_fingerprint(fp: pd.DataFrame):
    # Joinked from stack overflow, just makes pandas print dataframes easier
    # Source - https://stackoverflow.com/a/30691921
    # Posted by tsvikas, modified by community. See post 'Timeline' for change history
    # Retrieved 2026-04-29, License - CC BY-SA 4.0

    with pd.option_context(
        "display.max_rows", None, "display.max_columns", None
    ):  # more options can be specified also
        print(fp)


def apply_afpt(dataset, config, pools):
    for index, fingerprint in tqdm(
        dataset.iterrows(), total=len(dataset), desc="Applying AFPT"
    ):  # build contexts for fingerprint
        factory = strategy_context.ContextFactory(config, fingerprint, pools)
        contexts = factory.get_contexts()

        # apply each context's strategy
        for context in contexts:
            dataset.at[index, context[0]] = context[1].execute_strategy()

        # hash
        dataset.iloc[index] = pd.Series(
            main.hash_required_fields(config, dataset.iloc[index])
        )

    return dataset


def run(config_path: str):
    config = load_json(config_path)

    print(f"Config strategies: {config['strategies']}")

    # optional, load baseline results and stats from file
    # Cant do this if its the first time running, but im leaving the code here anyway
    #
    baseline_entropies = load_json("results/entropy_results/baseline.json")
    baseline_stats = load_json("results/entropy_results/baseline_stats.json")

    engine, attribute_pools = main.setup()
    table_name = "extensionDataScheme"

    database_utils.test_connection(engine, table_name)

    print(f"\n === Transforming Dataset ===")
    # Transform and write to output table in maria
    dataset: pd.DataFrame = database_utils.get_all_fingerprints(engine, table_name)
    # Need to make a deep copy, found this out after 2 weeks of debugging only to realise the
    # problem was under the hood pointer magic python hides from you
    transformed = dataset.copy(deep=True)
    transformed = apply_afpt(transformed, config["strategies"], attribute_pools)

    # compute entropy
    baseline_entropies, stats = calculate_entropy(dataset, attribute_pools)
    transformed_entropies, stats = calculate_entropy(transformed, attribute_pools)

    # save entropy and aggregate statistics
    file_name = f"results/entropy_results/{config['name']}"
    save_file(stats, file_name + "_stats.json")
    save_file(transformed_entropies, file_name + ".json")

    # upload transformed dataset to mariadb
    # name of table comes from config
    database_utils.build_shadow_table(
        engine, "extensionDataScheme", config["output_table"], transformed
    )

    # run fpstalker on transformed
    print(f"\n === Beginning FP-Stalker analysis === ")
    result_dir = f"results/{config['name']}"
    run_fpstalker.run(table=config["output_table"], results_dir=result_dir)

    # delete left over shadow table
    database_utils.delete_table(engine, config["output_table"])

    print(f"\n\n=== Pipeline has finished running ===")
    print(f"FP-Stalker results saved to {result_dir}")
    print(f"Entropy stats saved to results/entropy_results/{config['name']}_stats.json")
    print(f"Raw entropy results saved to results/entropy_results/{config['name']}.json")
    time.sleep(1)

    # run deeper analysis on transformed and baseline
    analyse.run(config, baseline_entropies, transformed_entropies)


if __name__ == "__main__":
    # get conifg via cli arg
    # args = sys.argv[1:]
    # print(args)

    # config_path = args[0]
    # run(config_path)

    #  config = load_json("configs/baseline_config.json")
    #  engine, attribute_pools = main.setup()
    #  table_name = "extensionDataScheme"

    #  database_utils.test_connection(engine, table_name)

    #  dataset: pd.DataFrame = database_utils.get_all_fingerprints(engine, table_name)
    #  baseline_entropies, stats = calculate_entropy(dataset, attribute_pools)

    #  file_name = f"results/entropy_results/{config['name']}"
    #  save_file(stats, file_name + "_stats.json")
    #  save_file(baseline_entropies, "results/entropy_results/baseline.json")

    configs = []
    for f in os.listdir("configs"):
        if f.endswith(".json"):
            configs.append(f"configs/{f}")

    print(configs)

    for config in tqdm(configs):
        print(f"Running {config}")
        run(config)
