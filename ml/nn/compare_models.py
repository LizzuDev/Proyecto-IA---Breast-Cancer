"""Compare the two neural networks defined in ml/notebooks/nn on validation data."""

import json
from pathlib import Path

import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.nn.config import ArchitectureConfig, TrainingConfig
from ml.nn.data import prepare_nn_dataset
from ml.nn.train import train_model


def classification_metrics(y_true, probabilities):
    predictions = (probabilities >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, predictions, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "brier": float(brier_score_loss(y_true, probabilities)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def main():
    configurations = [
        (
            "mlp_2_capas_32_16",
            None,
            (32, 16),
            0.0,
            100,
        ),
        (
            "mlp_v1_1capa_16u_drop02_l2",
            0.90,
            (16,),
            1e-3,
            120,
        ),
    ]
    models = {}
    results = {}
    for name, corr_threshold, hidden_units, l2_reg, epochs in configurations:
        data = prepare_nn_dataset(corr_threshold=corr_threshold)
        arch = ArchitectureConfig(
            input_dim=data.n_features,
            hidden_units=hidden_units,
            dropout_rate=0.2,
            l2_reg=l2_reg,
            name=name,
        )
        training = TrainingConfig(epochs=epochs, batch_size=16, patience=15, learning_rate=1e-3)
        run = train_model(data, arch_cfg=arch, train_cfg=training, verbose=0)
        probabilities = run.model.predict(data.X_val, verbose=0).ravel()
        results[name] = {
            "n_features": data.n_features,
            "n_train": len(data.y_train),
            "n_validation": len(data.y_val),
            "n_test": len(data.y_test),
            "parameters": run.model.count_params(),
            "epochs_ran": run.epochs_ran,
            "best_epoch": run.best_epoch,
            "validation_loss": run.val_metrics["loss"],
            "validation": classification_metrics(data.y_val, probabilities),
        }
        models[name] = (run.model, data)
        print(f"Finished {name}", flush=True)

    # Clinical sensitivity is the primary objective; F1 and AUC break ties.
    winner = max(
        results,
        key=lambda name: (
            results[name]["validation"]["recall"],
            results[name]["validation"]["f1"],
            results[name]["validation"]["roc_auc"],
        ),
    )
    model, data = models[winner]
    test_probabilities = model.predict(data.X_test, verbose=0).ravel()
    report = {
        "tensorflow_version": tf.__version__,
        "threshold": 0.5,
        "selection_rule": "validation recall, then F1, then ROC AUC",
        "models": results,
        "selected_model": winner,
        "selected_model_test": classification_metrics(data.y_test, test_probabilities),
    }
    destination = Path("ml/notebooks/nn/metricas.json")
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
