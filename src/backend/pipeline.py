"""Run the full backend pipeline and write artifacts for the dashboard.

Usage (from repo root):
    python -m src.backend.pipeline                 # full run
    python -m src.backend.pipeline --fast          # quicker run for development
    python -m src.backend.pipeline --data path/to/hotel_bookings.csv

Outputs (in outputs/):
    clean_data.parquet      cleaned rows the dashboard plots from
    results.json            every statistic / test / model score
    model_results.csv       CV metrics table
    best_model.joblib       fitted best model + feature columns, for the inference tab
"""
import argparse
import json
import os
import time
import warnings

import joblib
import numpy as np
import pandas as pd

from . import data, models, outliers, stats_tests, transform

OUT = "outputs"