"""Metryki i wykresy."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score, f1_score, precision_score, recall_score, roc_auc_score, roc_curve,
)

from data import ATTACKS, BENIGN, CLASSES  # noqa: E402


def attack_subsets(y):
    """Podzbiory testu: cały zbiór oraz BENIGN + pojedynczy atak. Etykieta binarna: y != BENIGN."""
    yield "wszystkie ataki", np.full(len(y), True)
    for attack in ATTACKS:
        yield attack, np.isin(y, [BENIGN, attack])


def detection_metrics(y_test, is_attack_pred, scores):
    row = {}
    for subset, mask in attack_subsets(y_test):
        y_true, y_pred = y_test[mask] != BENIGN, is_attack_pred[mask]
        row.update({
            f"{subset}: accuracy": accuracy_score(y_true, y_pred),
            f"{subset}: precision": precision_score(y_true, y_pred, zero_division=0),
            f"{subset}: recall": recall_score(y_true, y_pred, zero_division=0),
            f"{subset}: f1": f1_score(y_true, y_pred, zero_division=0),
            f"{subset}: f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
            f"{subset}: roc_auc": roc_auc_score(y_true, scores[mask]),
        })
    return row


def plot_matrix(matrix, title, path):
    values = matrix.to_numpy()
    fig, ax = plt.subplots(figsize=(1.8 * values.shape[1] + 2.5, 1.2 * values.shape[0] + 1.5))
    ax.imshow(values, cmap="Blues")
    ax.set_xticks(range(values.shape[1]))
    ax.set_xticklabels(matrix.columns)
    ax.set_yticks(range(values.shape[0]))
    ax.set_yticklabels(matrix.index)
    ax.set_xlabel("predykcja")
    ax.set_ylabel("prawdziwa klasa")
    half = values.max() / 2
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            ax.text(j, i, f"{values[i, j]:,}", ha="center", va="center",
                    color="white" if values[i, j] > half else "black")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_roc(y_test, scores_by_model, path):
    subsets = list(attack_subsets(y_test))
    fig, axes = plt.subplots(1, len(subsets), figsize=(6 * len(subsets), 5))
    for ax, (subset, mask) in zip(axes, subsets):
        y_true = y_test[mask] != BENIGN
        for name, scores in scores_by_model.items():
            fpr, tpr, _ = roc_curve(y_true, scores[mask])
            auc = roc_auc_score(y_true, scores[mask])
            ax.plot(fpr, tpr, label=f"{name} (AUC={auc:.4f})")
        ax.plot([0, 1], [0, 1], "k--", lw=0.8)
        ax.set_title(f"ROC: BENIGN vs {subset}")
        ax.set_xlabel("FPR")
        ax.set_ylabel("TPR")
        ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_class_distribution(distribution, path):
    ax = distribution.plot.bar(logy=True, figsize=(8, 5), rot=0)
    ax.set_ylabel("liczba rekordów (skala log)")
    ax.set_title("Rozkład klas w zbiorach")
    ax.figure.tight_layout()
    ax.figure.savefig(path, dpi=150)
    plt.close(ax.figure)


def plot_error_hist(scores, y_test, threshold, path):
    fig, ax = plt.subplots(figsize=(8, 5))
    for cls in CLASSES:
        ax.hist(np.log10(scores[y_test == cls] + 1e-12), bins=100, alpha=0.5,
                density=True, label=cls)
    ax.axvline(np.log10(threshold), color="red", ls="--", label="próg")
    ax.set_xlabel("log10(błąd rekonstrukcji MSE)")
    ax.set_ylabel("gęstość")
    ax.set_title("Autoencoder: rozkład błędu rekonstrukcji (test)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
