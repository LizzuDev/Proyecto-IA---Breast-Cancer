"""Compilación y entrenamiento de la red neuronal en Keras.

Mantiene el conjunto de test sin tocar: aquí solo entrenamos sobre `train`
y monitoreamos generalización sobre `val` mediante EarlyStopping.
"""

from dataclasses import dataclass

from tensorflow import keras

from ml.nn.architecture import build_model
from ml.nn.config import ArchitectureConfig, TrainingConfig
from ml.nn.data import NNDataset, prepare_nn_dataset


@dataclass
class TrainingResult:
    """Resultado de un entrenamiento: modelo con mejores pesos, historial y métricas en validación."""

    model: keras.Model
    history: dict[str, list[float]]
    val_metrics: dict[str, float]
    epochs_ran: int
    best_epoch: int


def compile_model(model: keras.Model, cfg: TrainingConfig | None = None) -> keras.Model:
    """Compila el modelo con BinaryCrossentropy, Adam y métricas de clasificación binaria."""
    cfg = cfg or TrainingConfig()
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=cfg.learning_rate),
        loss=keras.losses.BinaryCrossentropy(),
        metrics=[
            keras.metrics.AUC(name="auc"),
            keras.metrics.Recall(name="recall"),
            keras.metrics.Precision(name="precision"),
            keras.metrics.BinaryAccuracy(name="accuracy"),
        ],
    )
    return model


def build_callbacks(cfg: TrainingConfig) -> list[keras.callbacks.Callback]:
    """Callbacks para detener el entrenamiento al estancarse val_loss y reducir el learning rate."""
    return [
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=cfg.patience,
            restore_best_weights=True,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=cfg.lr_patience,
            min_lr=cfg.min_lr,
        ),
    ]


def train_model(
    data: NNDataset,
    arch_cfg: ArchitectureConfig | None = None,
    train_cfg: TrainingConfig | None = None,
    verbose: int = 0,
) -> TrainingResult:
    """Entrena la red neuronal sobre `data.X_train` y valida en `data.X_val`."""
    train_cfg = train_cfg or TrainingConfig()
    arch_cfg = arch_cfg or ArchitectureConfig(input_dim=data.n_features)

    keras.utils.set_random_seed(train_cfg.random_state)

    model = compile_model(build_model(arch_cfg), train_cfg)
    hist = model.fit(
        data.X_train,
        data.y_train,
        validation_data=(data.X_val, data.y_val),
        epochs=train_cfg.epochs,
        batch_size=train_cfg.batch_size,
        callbacks=build_callbacks(train_cfg),
        verbose=verbose,
    )

    history = {k: [float(v) for v in vals] for k, vals in hist.history.items()}
    val_losses = history["val_loss"]
    best_epoch = int(min(range(len(val_losses)), key=val_losses.__getitem__)) + 1

    eval_values = model.evaluate(data.X_val, data.y_val, verbose=0, return_dict=True)
    val_metrics = {k: float(v) for k, v in eval_values.items()}

    return TrainingResult(
        model=model,
        history=history,
        val_metrics=val_metrics,
        epochs_ran=len(val_losses),
        best_epoch=best_epoch,
    )


if __name__ == "__main__":
    dataset = prepare_nn_dataset()
    result = train_model(dataset, verbose=0)
    print(f"Épocas ejecutadas: {result.epochs_ran} (mejor época por val_loss: {result.best_epoch})")
    print("Métricas en validación (mejores pesos restaurados):")
    for metric, value in result.val_metrics.items():
        print(f"  - {metric:<10}: {value:.4f}")
