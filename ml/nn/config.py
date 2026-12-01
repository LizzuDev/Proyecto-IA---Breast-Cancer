"""Configuración base del pipeline de red neuronal."""

from dataclasses import dataclass

from ml.config import DATA_PATH, RANDOM_STATE, ROOT_DIR, TEST_SIZE

# Porción del conjunto de entrenamiento reservada para validación durante el ajuste de la red.
VAL_SIZE = 0.2

# Directorio independiente para artefactos de la red neuronal (no modifica backend/artifacts).
NN_ARTIFACTS_DIR = ROOT_DIR / "ml" / "nn" / "artifacts"


@dataclass(frozen=True)
class ArchitectureConfig:
    """Hiperparámetros estructurales de la red neuronal densa (MLP)."""

    input_dim: int = 30
    hidden_units: tuple[int, ...] = (32, 16)
    activation: str = "relu"
    dropout_rate: float = 0.2
    l2_reg: float = 0.0
    name: str = "breast_cancer_mlp"


@dataclass(frozen=True)
class TrainingConfig:
    """Hiperparámetros de compilación y bucle de entrenamiento."""

    learning_rate: float = 1e-3
    batch_size: int = 16
    epochs: int = 100
    patience: int = 15
    lr_patience: int = 7
    min_lr: float = 1e-5
    random_state: int = RANDOM_STATE


__all__ = [
    "ArchitectureConfig",
    "DATA_PATH",
    "NN_ARTIFACTS_DIR",
    "RANDOM_STATE",
    "TEST_SIZE",
    "TrainingConfig",
    "VAL_SIZE",
]
