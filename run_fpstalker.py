import os
import sys
import MySQLdb as mdb

# path to fpstalker
sys.path.insert(0, "/home/alex/Work/Dissertation/code/FPStalker")

# fpstalker imports
from fingerprint import Fingerprint
from algo import replay_scenario, analyse_scenario_result, split_data, rule_based
from utils import get_fingerprints_experiments


DB_CONF = {
    "user": "alex",
    "password": "pass",
    "host": "localhost",
    "database": "fpstalker",
}

# stolen from fpstalkers main.py
# as far as i can tell this specifies what attributes to care about
ATTRIBUTES = (
    Fingerprint.INFO_ATTRIBUTES
    + Fingerprint.HTTP_ATTRIBUTES
    + Fingerprint.JAVASCRIPT_ATTRIBUTES
    + Fingerprint.FLASH_ATTRIBUTES
)

# also from fpstalkers main
# no clue what this does
VISIT_FREQUENCIES = [1, 2, 3, 4, 5, 6, 7, 8, 10, 15, 20]


def run(table: str, results_dir: str, min_num_fingerprints: int = 6):
    # first make results directory
    os.makedirs(results_dir, exist_ok=True)

    # does not like it without **
    con = mdb.connect(**DB_CONF)

    # dictCursor so that rows come back as dicts
    cursor = con.cursor(mdb.cursors.DictCursor)

    # fetches the fingerprints
    fingerprints = get_fingerprints_experiments(
        cursor, min_num_fingerprints, ATTRIBUTES, table=table
    )

    # train test split, discarding training data because i dont need it
    # tbh not sure why its being split but im not about to mess with someone elses code
    _, test = split_data(0.4, fingerprints)

    # core loop from fpstalkers main.py
    # slightly modified to use os.path.join instead of raw string concat
    # also replaced algo_matching for rule_based directly as im not using other methods
    for visit in VISIT_FREQUENCIES:
        results = replay_scenario(
            test,
            visit,
            rule_based,
            filename=os.path.join(results_dir, f"rulebased_{visit}_scenario.csv"),
        )
        analyse_scenario_result(
            results,
            test,
            fileres1=os.path.join(results_dir, f"rulebased_{visit}-res1.csv"),
            fileres2=os.path.join(results_dir, f"rulebased_{visit}-res2.csv"),
        )

    con.close()


# example call
# python ../run_fpstalker.py extensionDataScheme_zeroJS /home/alex/zero
if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: run_fpstalker.py <table> <output_dir>")
        sys.exit(1)

    run(table=sys.argv[1], results_dir=sys.argv[2])
