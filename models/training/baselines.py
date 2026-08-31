"""NEXUS Baseline ML Models.

Pure-NumPy model implementations for Phase 1 CPU-only baseline prediction.
Importable across training, evaluation, and API services for clean serialization.
"""

from __future__ import annotations

from typing import Any
import numpy as np


class NEXUSLogisticRegression:
    """Pure-NumPy Logistic Regression classifier with class balancing and L2 regularization.

    Ensures Phase 1 is 100% CPU executable with zero compiled C-extension dependencies,
    guaranteeing seamless execution across Python/NumPy environments without ABI mismatches.
    """

    def __init__(
        self,
        learning_rate: float = 0.08,
        epochs: int = 1500,
        l2_reg: float = 0.005,
    ) -> None:
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.l2_reg = l2_reg
        self.weights: np.ndarray | None = None
        self.bias: float = 0.0
        self.mean: np.ndarray | None = None
        self.std: np.ndarray | None = None
        self.log_prior_correction: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NEXUSLogisticRegression":
        N, D = X.shape
        # Z-score normalization
        self.mean = np.mean(X, axis=0)
        self.std = np.std(X, axis=0)
        self.std[self.std == 0] = 1.0
        X_norm = (X - self.mean) / self.std

        # Balanced class weights
        n_pos = max(1, int(np.sum(y)))
        n_neg = max(1, N - n_pos)
        pos_weight = N / (2.0 * n_pos)
        neg_weight = N / (2.0 * n_neg)
        sample_weights = np.where(y == 1, pos_weight, neg_weight)

        # Initialize weights
        self.weights = np.zeros(D)
        self.bias = 0.0

        for _ in range(self.epochs):
            z = np.clip(np.dot(X_norm, self.weights) + self.bias, -30.0, 30.0)
            preds = 1.0 / (1.0 + np.exp(-z))

            # Weighted gradient
            error = sample_weights * (preds - y)
            dw = (np.dot(X_norm.T, error) / N) + self.l2_reg * self.weights
            db = float(np.sum(error) / N)

            self.weights -= self.learning_rate * dw
            self.bias -= self.learning_rate * db

        # Calibrate bias back to true prior distribution (Bayesian class-weight correction)
        self.log_prior_correction = float(np.log(n_neg / n_pos)) if n_pos > 0 else 0.0

        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if self.weights is None or self.mean is None or self.std is None:
            raise RuntimeError("Model is not fitted yet.")
        X_norm = (X - self.mean) / self.std
        correction = getattr(self, "log_prior_correction", 0.0)
        z = np.clip(np.dot(X_norm, self.weights) + self.bias - correction, -30.0, 30.0)
        p1 = 1.0 / (1.0 + np.exp(-z))
        p0 = 1.0 - p1
        return np.column_stack((p0, p1))


class NaiveBaseline:
    """Predicts CRITICAL if current coal_stock_days < 14 (double the critical threshold).

    This is the non-ML baseline. All ML models must beat its Brier score.
    """

    threshold: float = 14.0  # Days — if stock < 14 days, predict 1

    def predict_proba(self, X: list[list[float]], feature_names: list[str]) -> list[float]:
        """Return probability estimates for each row."""
        if "coal_stock_days" not in feature_names:
            return [0.3] * len(X)

        stock_idx = feature_names.index("coal_stock_days")
        probs: list[float] = []
        for row in X:
            stock = row[stock_idx]
            if stock <= 0:
                probs.append(0.99)
            elif stock < self.threshold:
                # Linear interpolation: 0.99 at 0 days -> 0.3 at 14 days
                probs.append(0.99 - (stock / self.threshold) * (0.99 - 0.30))
            else:
                probs.append(0.05)
        return probs
