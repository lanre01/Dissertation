#!/usr/bin/env python3

# Caches intermediate benchmark results to track performance difference 
# across different implementations
# command - ./cache.py 3-nbeap (optional message)

import sys
import os
from pathlib import Path 
import pandas as pd 
import re 

cache_dir = "bench_results_cache"
benchmark_dir = "benchmark_results"

def process(filename, message):
    bench = re.search(r".*/bench_(.*)\.csv$", str(filename)).group(1)
    dest_path = Path(cache_dir) / f"{bench}.csv"
    df_result = pd.read_csv(filename)
    df_summary = df_result[df_result["name"].str.contains(r":\d+_")].copy()
    df_summary["stat"] = df_summary["name"].str.extract(r".*:\d+_(.*)")
    df_summary["size"] = df_summary["name"].str.split("/").str[1].astype("float64")
    df_summary["op"] = df_summary["name"].str.extract(r"BM_([^/<]+)")

    df_out = df_summary[["op", "size", "cpu_time", "stat"]]

    if not dest_path.exists():
        df_out.to_csv(dest_path, index=False)
    else:
        df_dest = pd.read_csv(dest_path)
        key_cols = ["op", "size", "stat"]
        cpu_cols = [col for col in df_dest.columns if col.startswith("cpu_time")]
        col_numbers = [
            int(match.group(1))
            for col in cpu_cols
            if (match := re.match(r"cpu_time_?(\d+)", col))
        ]
        colLength = max(col_numbers, default=len(cpu_cols)) + 1
        colname = f"cpu_time_{colLength}{message}"

        df_out = df_out.drop_duplicates(subset=key_cols, keep="last")
        new_values = df_out.set_index(key_cols)["cpu_time"]
        dest_index = pd.MultiIndex.from_frame(df_dest[key_cols])
        df_dest[colname] = dest_index.map(new_values)

        out_index = pd.MultiIndex.from_frame(df_out[key_cols])
        missing_rows_mask = ~out_index.isin(dest_index)
        if missing_rows_mask.any():
            missing_keys = df_out.loc[missing_rows_mask, key_cols]
            missing_rows = pd.DataFrame(pd.NA, index=missing_keys.index, columns=df_dest.columns)
            for key in key_cols:
                missing_rows[key] = missing_keys[key]
            missing_rows[colname] = df_out.loc[missing_rows_mask, "cpu_time"]
            df_dest = pd.concat([df_dest, missing_rows], ignore_index=True)

        df_dest.to_csv(dest_path, index=False)

    


if __name__ == "__main__":  
    if len(sys.argv) <= 1:
        print("Error: Need to include file name and commit message")
        exit()
    
    bench_file = sys.argv[1]
    message = ""
    if len(sys.argv) > 2:
        message = sys.argv[2]
    
    path = Path(benchmark_dir)
    pattern = rf"^bench_(?:\d+-)?{re.escape(bench_file)}\.csv$"
    # filter out the benchmark result file from the dir
    files = [f for f in path.iterdir() if f.is_file() and re.match(pattern, f.name)]
    print(f"Processing {len(files)} files")

    for f in files:
        process(f, message)
    
    print("end")
    
