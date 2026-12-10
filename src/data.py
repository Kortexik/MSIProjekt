"""Wczytywanie, czyszczenie, podział i normalizacja danych CIC-IDS2017."""
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

KAGGLE_DATASET = "chethuhn/network-intrusion-dataset"
FILES = ["Tuesday-WorkingHours.pcap_ISCX.csv", "Wednesday-workingHours.pcap_ISCX.csv"]
BENIGN = "BENIGN"
ATTACKS = ["DoS Hulk", "FTP-Patator"]
CLASSES = [BENIGN] + ATTACKS
LABEL = "Label"
RANDOM_STATE = 42


class Split(NamedTuple):
    X: np.ndarray
    y: np.ndarray

    @property
    def benign(self):
        return self.X[self.y == BENIGN]


class Splits(NamedTuple):
    train: Split
    val: Split
    test: Split


def download():
    import kagglehub

    path = kagglehub.dataset_download(KAGGLE_DATASET)
    print("Dane pobrane do:", path)
    return path


def load_raw(data_dir=None):
    """Wczytuje pliki z data_dir; gdy data_dir=None, pobiera zbiór przez kagglehub."""
    if data_dir is None:
        data_dir = download()
    frames = []
    for name in FILES:
        matches = sorted(Path(data_dir).rglob(name))
        if not matches:
            raise FileNotFoundError(f"Brak pliku {name} w {data_dir}")
        df = pd.read_csv(matches[0], encoding="latin-1", low_memory=False)
        df.columns = df.columns.str.strip()
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df[LABEL] = df[LABEL].astype(str).str.strip()
    return df


def prepare(df, sample_frac=1.0):
    """Czyszczenie i opcjonalne stratyfikowane próbkowanie.

    Zwraca dane, raport liczby rekordów po każdym etapie i listę usuniętych kolumn.
    """
    report = [("wczytane (wszystkie klasy)", len(df))]

    df = df[df[LABEL].isin(CLASSES)]
    report.append(("po filtrze klas", len(df)))

    features = df.columns.drop(LABEL)
    X = df[features].apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    mask = X.notna().all(axis=1)
    df = pd.concat([X[mask].astype(np.float32), df.loc[mask, LABEL]], axis=1)
    report.append(("po usunięciu NaN/inf", len(df)))

    df = df.drop_duplicates()
    report.append(("po usunięciu duplikatów", len(df)))

    duplicated = [c for c in df.columns if c.endswith(".1")]
    constant = [c for c in df.columns if c != LABEL and df[c].nunique() <= 1]
    df = df.drop(columns=duplicated + constant)

    if sample_frac < 1.0:
        df = df.groupby(LABEL, group_keys=False).sample(frac=sample_frac,
                                                        random_state=RANDOM_STATE)
        report.append((f"po próbkowaniu ({sample_frac:.0%})", len(df)))

    report = pd.DataFrame(report, columns=["etap", "rekordy"])
    report["odpadło"] = -report["rekordy"].diff().fillna(0).astype(int)
    return df.reset_index(drop=True), report, duplicated + constant


def split(df, test_size=0.3, val_size=0.2):
    """Stratyfikowany podział na train / val / test (val wydzielony z części treningowej)."""
    X = df.drop(columns=LABEL).to_numpy()
    y = df[LABEL].to_numpy()
    X_tmp, X_test, y_tmp, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=RANDOM_STATE
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_tmp, y_tmp, test_size=val_size, stratify=y_tmp, random_state=RANDOM_STATE
    )
    return Splits(Split(X_train, y_train), Split(X_val, y_val), Split(X_test, y_test))


def class_distribution(splits):
    counts = {name: pd.Series(s.y).value_counts() for name, s in splits._asdict().items()}
    return pd.DataFrame(counts).reindex(CLASSES).fillna(0).astype(int)


def normalize(splits):
    """Preprocessor dopasowany wyłącznie na ruchu normalnym ze zbioru treningowego."""
    prep = Preprocessor().fit(splits.train.benign)
    return Splits(*(Split(prep.transform(s.X), s.y) for s in splits))


class Preprocessor:
    """Logarytmiczne ściśnięcie (sign*log1p|x|) + standaryzacja."""

    def fit(self, X):
        self.scaler_ = StandardScaler().fit(self._log(X))
        return self

    def transform(self, X):
        return self.scaler_.transform(self._log(X)).astype(np.float32)

    @staticmethod
    def _log(X):
        X = np.asarray(X, dtype=np.float64)
        return np.sign(X) * np.log1p(np.abs(X))
