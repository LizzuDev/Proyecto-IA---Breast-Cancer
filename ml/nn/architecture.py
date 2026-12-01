"""Definición de la arquitectura de la red neuronal en Keras.

Mantiene separada la definición del grafo de capas (arquitectura) de la lógica
de compilación y entrenamiento, para iterar sobre ambos de forma ordenada.
"""

from tensorflow import keras
from tensorflow.keras import layers, regularizers

from ml.nn.config import ArchitectureConfig


def build_model(cfg: ArchitectureConfig | None = None) -> keras.Model:
    """Construye una red neuronal densa (MLP) para clasificación binaria.

    Arquitectura por defecto:
        Input(30) -> Dense(32, ReLU) -> Dropout(0.2)
                  -> Dense(16, ReLU) -> Dropout(0.2)
                  -> Dense(1, Sigmoid)
    """
    cfg = cfg or ArchitectureConfig()
    reg = regularizers.L2(cfg.l2_reg) if cfg.l2_reg > 0 else None

    model_layers: list[layers.Layer] = [
        layers.Input(shape=(cfg.input_dim,), name="morphometric_features"),
    ]

    for idx, units in enumerate(cfg.hidden_units, start=1):
        model_layers.append(
            layers.Dense(
                units,
                activation=cfg.activation,
                kernel_regularizer=reg,
                name=f"hidden_{idx}",
            )
        )
        if cfg.dropout_rate > 0:
            model_layers.append(
                layers.Dropout(cfg.dropout_rate, name=f"dropout_{idx}")
            )

    model_layers.append(
        layers.Dense(1, activation="sigmoid", name="malignancy_prob")
    )

    return keras.Sequential(model_layers, name=cfg.name)


if __name__ == "__main__":
    model = build_model()
    model.summary()
