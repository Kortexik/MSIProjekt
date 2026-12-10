"""Detektory: Random Forest (3 klasy) i autoencoder (detekcja anomalii).

Wspólny interfejs detektora:
    tune(splits)                       dobór hiperparametrów (zapisywanych w self.params)
    fit(splits)                        trening z self.params
    predict(X) -> (etykiety, wynik)    etykieta inna niż BENIGN = atak; wynik = "atakowość"
    describe() -> str                  opis parametrów do tabeli porównawczej
    report(test, labels, scores, out)  wyniki specyficzne dla modelu; zwraca dodatkowe kolumny
"""
import time

import keras
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, f1_score, roc_auc_score
from sklearn.model_selection import RandomizedSearchCV, train_test_split

import evaluate
from data import BENIGN, CLASSES, RANDOM_STATE

RF_DEFAULT = {"n_estimators": 100, "max_depth": None, "min_samples_leaf": 1,
              "class_weight": "balanced"}
RF_GRID = {
    "n_estimators": [50, 100, 200],
    "max_depth": [None, 30, 15],
    "min_samples_leaf": [1, 2, 5],
    "max_features": ["sqrt", 0.3],
    "class_weight": [None, "balanced"],
}
RF_TUNE_MAX_SAMPLES = 100_000
AE_DEFAULT = {"hidden": 32, "bottleneck": 8, "percentile": 99.0}
AE_GRID = [
    {"hidden": 32, "bottleneck": 8},
    {"hidden": 64, "bottleneck": 16},
    {"hidden": 64, "bottleneck": 4},
    {"hidden": 64, "bottleneck": 2},
    {"hidden": 128, "bottleneck": 4},
]
PERCENTILES = [90.0, 92.5, 95.0, 98.0, 99.0, 99.5, 99.9]


def make_rf(**params):
    return RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE, **params)


class RandomForestDetector:
    name, slug, output_labels = "Random Forest", "rf", CLASSES

    def __init__(self, feature_names):
        self.feature_names = feature_names
        self.params = dict(RF_DEFAULT)

    def tune(self, splits):
        """Losowe przeszukiwanie siatki z 3-krotną CV (macro-F1) na stratyfikowanej próbce."""
        X, y = splits.train
        if len(y) > RF_TUNE_MAX_SAMPLES:
            X, _, y, _ = train_test_split(
                X, y, train_size=RF_TUNE_MAX_SAMPLES, stratify=y, random_state=RANDOM_STATE
            )
        search = RandomizedSearchCV(
            make_rf(), RF_GRID, n_iter=10, scoring="f1_macro", cv=3,
            random_state=RANDOM_STATE, n_jobs=1,
        )
        search.fit(X, y)
        self.params = search.best_params_
        print(f"Najlepsze parametry: {self.params} (CV macro-F1={search.best_score_:.4f})")

    def fit(self, splits):
        self.model_ = make_rf(**self.params).fit(*splits.train)

    def predict(self, X):
        proba = self.model_.predict_proba(X)
        classes = self.model_.classes_
        return classes[proba.argmax(axis=1)], 1.0 - proba[:, list(classes).index(BENIGN)]

    def describe(self):
        return str(self.params)

    def report(self, test, labels, scores, out):
        print(classification_report(test.y, labels, labels=CLASSES, digits=4))
        importances = pd.Series(self.model_.feature_importances_, index=self.feature_names)
        print("Najważniejsze cechy:\n", importances.nlargest(10).to_string())
        return {"F1 macro (3 klasy)": f1_score(test.y, labels, labels=CLASSES, average="macro")}


class AutoencoderDetector:
    """Uczony tylko na ruchu normalnym; atak = błąd rekonstrukcji > próg.

    Próg = percentyl błędu rekonstrukcji ruchu normalnego ze zbioru walidacyjnego.
    """
    name, slug, output_labels = "Autoencoder", "ae", [BENIGN, "atak"]

    def __init__(self, epochs=100, batch_size=512, lr=1e-3):
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.params = dict(AE_DEFAULT)

    def tune(self, splits):
        """Architektura wg ROC-AUC na walidacji, potem percentyl progu wg macro-F1."""
        X_val, y_val = splits.val
        is_attack = y_val != BENIGN
        results, best = [], None
        for arch in AE_GRID:
            print(f"  autoencoder {arch}")
            start = time.perf_counter()
            scores = self._reconstruction_error(self._train(splits, **arch), X_val)
            auc = roc_auc_score(is_attack, scores)
            results.append({**arch, "val_roc_auc": auc,
                            "train_time_s": time.perf_counter() - start})
            if best is None or auc > best[0]:
                best = (auc, arch, scores)
        print(pd.DataFrame(results).to_string(index=False))

        _, arch, scores = best
        f1_by_percentile = {
            p: f1_score(is_attack, scores > np.percentile(scores[~is_attack], p), average="macro")
            for p in PERCENTILES
        }
        print("Macro-F1 (val) wg percentyla progu:", f1_by_percentile)
        self.params = {**arch, "percentile": max(f1_by_percentile, key=f1_by_percentile.get)}

    def fit(self, splits):
        self.model_ = self._train(splits, self.params["hidden"], self.params["bottleneck"])
        benign_errors = self._reconstruction_error(self.model_, splits.val.benign)
        self.threshold_ = float(np.percentile(benign_errors, self.params["percentile"]))

    def predict(self, X):
        scores = self._reconstruction_error(self.model_, X)
        return np.where(scores > self.threshold_, "atak", BENIGN), scores

    def describe(self):
        return f"{self.params}, próg={self.threshold_:.5f}"

    def report(self, test, labels, scores, out):
        evaluate.plot_error_hist(scores, test.y, self.threshold_, out / "ae_error_hist.png")
        return {}

    def _train(self, splits, hidden, bottleneck):
        keras.utils.set_random_seed(RANDOM_STATE)
        X_train, X_val = splits.train.benign, splits.val.benign
        n_features = X_train.shape[1]
        inp = keras.Input(shape=(n_features,))
        x = keras.layers.Dense(hidden, activation="relu")(inp)
        z = keras.layers.Dense(bottleneck, activation="relu")(x)
        x = keras.layers.Dense(hidden, activation="relu")(z)
        output = keras.layers.Dense(n_features, activation="linear")(x)
        model = keras.Model(inp, output)
        model.compile(optimizer=keras.optimizers.Adam(self.lr), loss="mse")
        model.fit(
            X_train, X_train, validation_data=(X_val, X_val),
            epochs=self.epochs, batch_size=self.batch_size, shuffle=True, verbose=2,
            callbacks=[keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)],
        )
        return model

    @staticmethod
    def _reconstruction_error(model, X):
        reconstruction = model.predict(X, batch_size=8192, verbose=0)
        return np.mean(np.square(X - reconstruction), axis=1)
