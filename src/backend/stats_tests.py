"""Normality tests and permutation (randomization) tests."""
import numpy as np
from scipy import stats
from sklearn.model_selection import StratifiedKFold, permutation_test_score

SEED = 5764