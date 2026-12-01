"""Preparación de datos para la red neuronal sin fuga de información.

Reutiliza exactamente el mismo split 80/20 estratificado de `ml.data` para que
las evaluaciones en test sean comparables con el pipeline clásico.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from ml.data import load_dataset
from ml.nn import config


@dataclass(frozen=True)
class NNDataset:
    """Conjuntos escalados en float32 listos para TensorFlow / Keras."""

    X_train: np.ndarray
    y_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    scaler: StandardScaler
    feature_names: tuple[str, ...]
    dropped_features: tuple[str, ...] = ()

    @property
    def n_features(self) -> int:
        return self.X_train.shape[1]


def find_redundant_features(
    X_train_df: pd.DataFrame,
    threshold: float = 0.90,
) -> tuple[list[str], pd.DataFrame]:
    """Identifica variables altamente correlacionadas solo sobre entrenamiento.

    Recorre la matriz de correlación absoluta en orden de columnas: si una variable
    tiene |r| >= threshold con alguna variable previa que se conserva, se marca como
    redundante para quedarse solo con una representante.

    Devuelve:
        - lista de nombres de columnas a descartar;
        - DataFrame con los pares redundantes (conservada, descartada, correlacion).
    """
    corr = X_train_df.corr().abs()
    cols = list(X_train_df.columns)
    kept: list[str] = []
    dropped: list[str] = []
    pairs: list[dict[str, object]] = []

    for col in cols:
        match = next((k for k in kept if corr.loc[k, col] >= threshold), None)
        if match is not None:
            dropped.append(col)
            pairs.append({
                "conservada": match,
                "descartada": col,
                "correlacion_abs": float(corr.loc[match, col]),
            })
        else:
            kept.append(col)

    pairs_df = pd.DataFrame(pairs)
    if not pairs_df.empty:
        pairs_df = pairs_df.sort_values("correlacion_abs", ascending=False).reset_index(drop=True)
    return dropped, pairs_df


def prepare_nn_dataset(
    val_size: float = config.VAL_SIZE,
    random_state: int = config.RANDOM_STATE,
    corr_threshold: float | None = None,
) -> NNDataset:
    """Carga WDBC, separa train/val/test, filtra redundancia (opcional) y escala solo con train."""
    base = load_dataset(config.DATA_PATH)

    X_train_df, X_val_df, y_train_s, y_val_s = train_test_split(
        base.X_train,
        base.y_train,
        test_size=val_size,
        random_state=random_state,
        stratify=base.y_train,
    )
    X_test_df = base.X_test

    dropped: list[str] = []
    if corr_threshold is not None:
        dropped, _ = find_redundant_features(X_train_df, threshold=corr_threshold)
        X_train_df = X_train_df.drop(columns=dropped)
        X_val_df = X_val_df.drop(columns=dropped)
        X_test_df = X_test_df.drop(columns=dropped)

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_df).astype(np.float32)
    X_val = scaler.transform(X_val_df).astype(np.float32)
    X_test = scaler.transform(X_test_df).astype(np.float32)

    y_train = y_train_s.to_numpy(dtype=np.float32)
    y_val = y_val_s.to_numpy(dtype=np.float32)
    y_test = base.y_test.to_numpy(dtype=np.float32)

    return NNDataset(
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        X_test=X_test,
        y_test=y_test,
        scaler=scaler,
        feature_names=tuple(X_train_df.columns),
        dropped_features=tuple(dropped),
    )
