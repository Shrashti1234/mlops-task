import argparse
import pandas as pd
import numpy as np
import yaml
import logging
import json
import time
import sys
import os

def setup_logging(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

def load_config(config_path):
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    required = ["seed", "window", "version"]
    for key in required:
        if key not in config:
            raise ValueError(f"Missing config key: {key}")

    return config

def load_data(input_path):
    if not os.path.exists(input_path):
        raise FileNotFoundError("Input file not found")

    df = pd.read_csv(input_path)


    if len(df.columns) == 1:
        df = df.iloc[:, 0].str.split(",", expand=True)
        df.columns = ["timestamp","open","high","low","close","volume_btc","volume_usd"]


    df.columns = df.columns.str.strip().str.lower()


    df["close"] = pd.to_numeric(df["close"], errors="coerce")

    if df.empty:
        raise ValueError("CSV is empty")

    if "close" not in df.columns:
        raise ValueError("Missing 'close' column")

    return df

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)

    args = parser.parse_args()

    setup_logging(args.log_file)

    start_time = time.time()

    try:
        logging.info("Job started")

        config = load_config(args.config)
        seed = config["seed"]
        window = config["window"]
        version = config["version"]

        np.random.seed(seed)
        logging.info(f"Config loaded: {config}")

        df = load_data(args.input)
        logging.info(f"Rows loaded: {len(df)}")

        df["rolling_mean"] = df["close"].rolling(window=window).mean()
        df["signal"] = (df["close"] > df["rolling_mean"]).astype(int)

        valid_df = df.dropna()

        rows_processed = len(valid_df)
        signal_rate = valid_df["signal"].mean()

        latency_ms = int((time.time() - start_time) * 1000)

        result = {
            "version": version,
            "rows_processed": int(rows_processed),
            "metric": "signal_rate",
            "value": round(float(signal_rate), 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }

        logging.info(f"Metrics: {result}")

        with open(args.output, "w") as f:
            json.dump(result, f, indent=2)

        print(json.dumps(result, indent=2))
        sys.exit(0)

    except Exception as e:
        logging.error(str(e))

        error_result = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }

        with open(args.output, "w") as f:
            json.dump(error_result, f, indent=2)

        print(json.dumps(error_result, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()