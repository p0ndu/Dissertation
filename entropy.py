##########################################
# entropy.py
import numpy
import pandas as pd
import math
from tqdm import tqdm
import json

import database_utils
import analyse


def load_json(path):
    with open(path) as f:
        return json.load(f)


IGNORED_COLS = [
    "counter",
    "id",
    "addressHttp",
    "creationDate",
    "updateDate",
    "endDate",
    "hostHttp",
    "connectionHttp",
    "browserDetailed",
    "IEDataJS",
    "octaneScore",
    "sunspiderTime",
    "pluginsJSHashed",
    "canvasJSHashed",
    "webGLJsHashed",
    "fontsFlashHashed",
    "webGLJs",
    "browserVersion",
    "osDetailed",
]

# Must be treated atomically
ATOMIC_ATTRIBUTES = ["fontsFlash", "pluginsJS"]


# this function calculates the surprisal of a value
# This is how identifying a value of an attribute is, in relation to a population
# -log2(p(X))
# p(X) = likelihood of value
def calculate_surprisal(input) -> float:
    # calculate p(X)
    pool, value = input
    population_size = sum(pool.values())
    # number of distinct values observed
    vocab_size = len(pool)

    # safeguard
    if population_size == 0 or vocab_size == 0:
        print(
            f"\n\n\n\n\n\n\n\n===================ERROR, POOL OR VOCAB EMPTY!!!{input}"
        )
        return 0.0

    # pX = freq / population_size
    # laplace smoothed pX equation
    pX = (pool.get(value, 0) + 1) / (population_size + vocab_size)

    # calculate bits of surprisal
    surprisal = -1 * math.log2(pX)

    # in some cases, the browser may be very rare, i.e. "maxthon" or "pale moon"
    # this results in a pX of barely over 1, and -log2 makes this a negative value
    # however there should never be a negative value of surprisal so clamping at 0
    return max(surprisal, 0.0)


# this function should calculate the bits of surprisal for each attribute in the fingerprint and then return a series containing the attribute for each col as well as a total value
def get_fp_surprisal(attribute_pools, fp: pd.DataFrame) -> tuple[dict, str]:
    browser = fp["browserDetailed"].iloc[0]
    if browser == "":
        browser = "_no_browser"

    result = {}

    for attr in fp.columns:
        if attr in IGNORED_COLS:
            continue

        val = fp[attr].iloc[0]
        if pd.isna(val):
            continue

        val = str(val)

        if attr in ATOMIC_ATTRIBUTES:
            sub_pool = attribute_pools[attr + "Atomic"].get(browser) or attribute_pools[
                attr + "Atomic"
            ].get("_no_browser")

            if sub_pool is None:
                continue

            result[attr] = calculate_surprisal((sub_pool, val))

        else:
            sub_pool = attribute_pools[attr].get(browser) or attribute_pools[attr].get(
                "_no_browser"
            )
            if sub_pool is None:
                continue

            parse_func = database_utils.lookup_parse_serialise(attr)[0]
            parsed_items = list(parse_func(val))

            result[attr] = sum(
                calculate_surprisal((sub_pool, item)) for item in parsed_items
            )

    return (result, fp["id"].iloc[0])


def measure_dataset_entropy(dataset: pd.DataFrame, attribute_pools) -> list[dict]:
    dataset_entropies = []
    num_fingerprints = len(dataset)

    for i in tqdm(range(num_fingerprints)):
        fp = dataset.iloc[[i]]

        # not using id currently but its here if i ever want it
        entropies, id = get_fp_surprisal(attribute_pools, fp)

        dataset_entropies.append(entropies)

    return dataset_entropies


def calculate_entropy(dataset: pd.DataFrame, attribute_pools):
    print("\n=== Calculating entropy ===")

    dataset_entropies = measure_dataset_entropy(dataset, attribute_pools)
    entropy_buckets = {}

    # gather all the entropies
    for entropies in dataset_entropies:
        for attr, val in entropies.items():
            if attr not in entropy_buckets:
                entropy_buckets[attr] = []

            entropy_buckets[attr].append(val)

    # compute stats
    stats = {}
    for attr in entropy_buckets.keys():
        row = numpy.array(entropy_buckets[attr])

        stats[attr] = {
            "mean": numpy.mean(row),
            "median": numpy.median(row),
            "p25": numpy.percentile(row, 25),
            "p75": numpy.percentile(row, 75),
            "p90": numpy.percentile(row, 90),
            "p95": numpy.percentile(row, 95),
        }

    print("")
    return dataset_entropies, stats


if __name__ == "__main__":
    attribute_pools = load_json("data/pools.json")
    baseline: pd.DataFrame = pd.read_pickle("baseline.pkl")
    transformed: pd.DataFrame = pd.read_pickle("transformed.pkl")

    # throwing away stats to unpack the tuple
    baseline_entropy, _ = calculate_entropy(baseline, attribute_pools)
    transformed_entropy, _ = calculate_entropy(transformed, attribute_pools)

    baseline_mean_total = analyse.calculate_mean_total_entropy(baseline_entropy)
    transformed_mean_total = analyse.calculate_mean_total_entropy(transformed_entropy)

    print(f"Baseline mean: {baseline_mean_total}")
    print(f"transformed mean: {transformed_mean_total}")
