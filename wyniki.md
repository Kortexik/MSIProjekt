# Wyniki: Random Forest vs autoencoder (kaggle Network Intrusion dataset CIC-IDS2017)

## Dane

| Etap | Rekordy | Odpadło |
|---|---:|---:|
| wczytane (wszystkie klasy) | 1 138 612 | 0 |
| po filtrze klas | 1 111 116 | 27 496 |
| po usunięciu NaN/inf | 1 109 555 | 1 561 |
| po usunięciu duplikatów | 999 895 | 109 660 |

Usunięto też 11 kolumn: jedną zdublowaną (`Fwd Header Length.1`) i 10 o stałej wartości. Zostało 67 cech.

![Rozkład klas](results_full/class_distribution.png)

Rozkład klas w zbiorach treningowym, walidacyjnym i testowym (skala logarytmiczna). Podział zachowuje proporcje klas. Klasy są mocno niezrównoważone: FTP-Patator to ok. 0,6% rekordów, a DoS Hulk ok. 17%.

## Random Forest

![Macierz pomyłek RF](results_full/rf_confusion.png)

Na 299 969 rekordów testowych model pomylił się 74 razy. 33 połączenia normalne uznał za DoS Hulk, przeoczył 40 ataków DoS Hulk i 1 FTP-Patator. Nie pomylił ze sobą dwóch rodzajów ataków. Macro-F1 dla 3 klas wynosi 0,9996.

Najważniejsze cechy dotyczą rozmiaru pakietów: `Bwd Packet Length Std`, `Packet Length Variance` i `Packet Length Std`. Port docelowy nie znalazł się wśród najważniejszych cech, więc model rozpoznaje ataki głównie po zachowaniu ruchu.

Parametry wybrane przez strojenie: 200 drzew, `max_features=0.3`, bez limitu głębokości i bez wag klas.

## Autoencoder

![Macierz pomyłek AE](results_full/ae_confusion.png)

Autoencoder rozróżnia tylko ruch normalny i atak. Wykrył 94,7% ataków DoS Hulk (49 113 z 51 854) i 98,7% FTP-Patator (1 755 z 1 779). Jednocześnie oznaczył jako atak 12 179 normalnych połączeń, czyli 4,9% ruchu normalnego.

![Histogram błędu rekonstrukcji](results_full/ae_error_hist.png)

Rozkład błędu rekonstrukcji (skala log) dla każdej klasy na zbiorze testowym. Czerwona linia to próg. Ataki mają przeważnie wyraźnie większy błąd niż ruch normalny, ale rozkłady częściowo na siebie nachodzą. To z tego nakładania biorą się przeoczenia (atak poniżej progu) i fałszywe alarmy (ruch normalny powyżej progu).

Strojenie na zbiorze walidacyjnym:

| hidden | bottleneck | ROC-AUC (val) |
|---:|---:|---:|
| 32 | 8 | 0,9731 |
| 64 | 16 | 0,9816 |
| **64** | **4** | **0,9863** |

| Percentyl progu | 95 | 98 | 99 | 99,5 | 99,9 |
|---|---:|---:|---:|---:|---:|
| Macro-F1 (val) | **0,920** | 0,915 | 0,906 | 0,770 | 0,684 |

Wybrano najmniejsze ściśnięcie (4 neurony) i próg na 95. percentylu. Niższy próg wykrywa więcej ataków kosztem większej liczby fałszywych alarmów.

## Krzywe ROC

![Krzywe ROC](results_full/roc.png)

Krzywe ROC obu modeli dla wszystkich ataków razem i osobno dla każdego ataku. Pokazują, jak zmienia się wykrywalność ataków (TPR) i odsetek fałszywych alarmów (FPR) przy przesuwaniu progu. Random Forest przylega do lewego górnego rogu (AUC ≈ 1,000). Autoencoder osiąga AUC 0,987 dla DoS Hulk i 0,962 dla FTP-Patator.

## Porównanie (zbiór testowy, atak vs ruch normalny)

| Metryka | Random Forest | Autoencoder |
|---|---:|---:|
| Accuracy | 0,9998 | 0,9502 |
| Precision | 0,9994 | 0,8068 |
| Recall | 0,9992 | 0,9484 |
| F1 | 0,9993 | 0,8719 |
| Macro-F1 | 0,9996 | 0,9205 |
| ROC-AUC | 1,0000 | 0,9861 |
| DoS Hulk: F1 | 0,9993 | 0,8681 |
| FTP-Patator: F1 | 0,9905 | 0,2234 |
| Czas strojenia [s] | 44,9 | 50,1 |
| Czas treningu [s] | 41,5 | 16,9 |
| Czas predykcji [s] | 0,12 | 0,07 |

Niskie F1 autoencodera dla FTP-Patator nie wynika z przeoczeń, bo recall wynosi 98,7%. Wynika z niskiej precision (0,13): ok. 12 tys. fałszywych alarmów przy zaledwie 1 779 prawdziwych atakach FTP.

## Wnioski

- Random Forest uczy się na oznaczonych przykładach ataków. Wykrywa i rozróżnia oba ataki prawie bezbłędnie.
- Autoencoder uczy się tylko na ruchu normalnym. Wykrywa ok. 95% ataków, ale oznacza jako atak ok. 5% ruchu normalnego. Przy rzadkich atakach, takich jak FTP-Patator, większość jego alarmów to fałszywe alarmy.
- Zaletą autoencodera jest to, że nie potrzebuje przykładów ataków, więc może wykryć także atak, którego wcześniej nie widział. Gdy przykłady znanych ataków są dostępne, lepszy jest Random Forest.
- Oba modele przewidują wyniki dla 300 tys. połączeń w ułamku sekundy.
