import json
import os
import pandas as pd


def compile_results_to_dataframe(root_directory):
    # Initialize a list to hold the parsed data dictionaries
    data_list = []

    # os.walk recursively traverses the entire directory tree
    for dirpath, dirnames, filenames in os.walk(root_directory):
        for filename in filenames:
            # Check for the specific target JSON file name
            if filename == "analysis.json":
                file_path = os.path.join(dirpath, filename)

                try:
                    with open(file_path, "r") as f:
                        data = json.load(f)

                    # Extract fields using .get() for safety
                    experiment_name = data.get("name")

                    # Extract Entropy values
                    entropy_data = data.get("entropy", {})
                    entropy_val = entropy_data.get("transformed_mean_total")
                    entropy_delta = entropy_data.get("delta", {}).get("absolute")

                    # Extract Re-identification values
                    reid_data = data.get("reid", {})
                    reid_rate = reid_data.get("transformed_mean")
                    reid_delta = reid_data.get("delta", {}).get("absolute")

                    # Append the extracted data as a row dictionary
                    data_list.append(
                        {
                            "experiment_name": experiment_name,
                            "overall_reid_rate": round(reid_rate, 2),
                            "reid_delta": round(reid_delta, 2),
                            "overall_entropy_val": round(entropy_val, 2),
                            "entropy_delta": round(entropy_delta, 2),
                        }
                    )

                except (json.JSONDecodeError, OSError) as e:
                    print(f"Skipping file {file_path} due to error: {e}")

    # Convert the list of dicts into a Pandas DataFrame
    df = pd.DataFrame(data_list)
    return df


# --- Example Usage ---
if __name__ == "__main__":
    # Pass the path to the root of your tree structure here
    # Use '.' for the current directory, or an absolute path like '/path/to/root'
    root_path = "results/"

    df_results = compile_results_to_dataframe(root_path)

    # Display the final DataFrame
    if not df_results.empty:
        df_results.to_csv("compiled_results.csv")
    else:
        print(f"No valid 'analysis.json' files found starting from: {root_path}")
