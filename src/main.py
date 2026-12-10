"""Wykrywanie DoS Hulk i FTP-Patator: Random Forest vs autoencoder.

Uruchomienie: python src/main.py [--data-dir data] [--out results] [--sample-frac 0.2] [--no-tune]
Bez --data-dir dane są pobierane z Kaggle przez kagglehub.
"""
import argparse
import time
from pathlib import Path

import pandas as pd

import data
import evaluate
from data import BENIGN, CLASSES
from models import AutoencoderDetector, RandomForestDetector


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=None,
                        help="katalog z plikami CSV; domyślnie pobranie przez kagglehub")
    parser.add_argument("--out", default="results")
    parser.add_argument("--sample-frac", type=float, default=1.0,
                        help="stratyfikowana próbka danych po czyszczeniu (przyspiesza demo)")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--no-tune", action="store_true", help="pomiń strojenie parametrów")
    return parser.parse_args()


def timed(fn, *args):
    start = time.perf_counter()
    result = fn(*args)
    return result, time.perf_counter() - start


def prepare_data(data_dir, sample_frac, out):
    print("== Dane ==")
    raw = data.load_raw(data_dir)
    print("Klasy w surowych plikach:\n", raw[data.LABEL].value_counts().to_string())
    df, report, dropped = data.prepare(raw, sample_frac)
    del raw
    print(report.to_string(index=False))
    print(f"Usunięte kolumny ({len(dropped)}): {dropped}")
    report.to_csv(out / "cleaning_report.csv", index=False)

    splits = data.split(df)
    distribution = data.class_distribution(splits)
    print("Rozkład klas:\n", distribution.to_string())
    distribution.to_csv(out / "class_distribution.csv")
    evaluate.plot_class_distribution(distribution, out / "class_distribution.png")
    return data.normalize(splits), list(df.columns.drop(data.LABEL))


def run_model(model, splits, tune, out):
    print(f"\n== {model.name} ==")
    times = {}
    if tune:
        _, times["czas strojenia [s]"] = timed(model.tune, splits)
    _, times["czas treningu [s]"] = timed(model.fit, splits)
    (labels, scores), times["czas predykcji [s]"] = timed(model.predict, splits.test.X)
    print("Parametry:", model.describe())

    y_test = splits.test.y
    matrix = pd.crosstab(pd.Series(y_test, name="prawda"), pd.Series(labels, name="predykcja"))
    matrix = matrix.reindex(index=CLASSES, columns=model.output_labels, fill_value=0)
    print(matrix.to_string())
    evaluate.plot_matrix(matrix, f"{model.name}: macierz pomyłek",
                         out / f"{model.slug}_confusion.png")

    row = {
        "model": model.name,
        **evaluate.detection_metrics(y_test, labels != BENIGN, scores),
        **model.report(splits.test, labels, scores, out),
        **times,
        "parametry": model.describe(),
    }
    return row, scores


def main():
    args = parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    splits, feature_names = prepare_data(args.data_dir, args.sample_frac, out)
    rows, scores_by_model = [], {}
    for model in (RandomForestDetector(feature_names), AutoencoderDetector(epochs=args.epochs)):
        row, scores_by_model[model.name] = run_model(model, splits, not args.no_tune, out)
        rows.append(row)

    evaluate.plot_roc(splits.test.y, scores_by_model, out / "roc.png")
    comparison = pd.DataFrame(rows).set_index("model")
    comparison.to_csv(out / "comparison.csv")
    print("\n== Porównanie (atak vs normalny, zbiór testowy) ==")
    with pd.option_context("display.max_colwidth", 80, "display.float_format", "{:.4f}".format):
        print(comparison.T.to_string())
    print(f"\nWyniki zapisano w {out.resolve()}")


if __name__ == "__main__":
    main()
