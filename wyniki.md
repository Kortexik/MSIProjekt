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

Autoencoder rozróżnia tylko ruch normalny i atak. Wykrył 85,3% ataków DoS Hulk (44 221 z 51 854), ale tylko 22,4% FTP-Patator (399 z 1 779). Jako atak oznaczył 2 464 normalne połączenia, czyli 1,0% ruchu normalnego.

![Histogram błędu rekonstrukcji](results_full/ae_error_hist.png)

Rozkład błędu rekonstrukcji (skala log) dla każdej klasy na zbiorze testowym. Czerwona linia to próg. Ataki mają przeważnie wyraźnie większy błąd niż ruch normalny, ale rozkłady częściowo na siebie nachodzą. To z tego nakładania biorą się przeoczenia (atak poniżej progu) i fałszywe alarmy (ruch normalny powyżej progu).

Strojenie na zbiorze walidacyjnym (maksymalnie 100 epok, wczesne zatrzymanie po 3 epokach bez poprawy `val_loss`):

| hidden | bottleneck | ROC-AUC (val) | Epoki |
|---:|---:|---:|---:|
| 32 | 8 | 0,9754 | 100 |
| 64 | 16 | 0,9824 | 100 |
| 64 | 4 | 0,9859 | 88 |
| 64 | 2 | 0,9669 | 100 |
| **128** | **4** | **0,9894** | 73 |

| Percentyl progu | 90 | 92,5 | 95 | 98 | 99 | 99,5 | 99,9 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Macro-F1 (val) | 0,874 | 0,896 | 0,916 | 0,931 | **0,932** | 0,924 | 0,692 |

Wybrano sieć 128/4 i próg na 99. percentylu. Ściśnięcie do 2 neuronów okazało się zbyt mocne: sieć traci za dużo informacji także o ruchu normalnym. Najlepszy percentyl leży wewnątrz siatki, więc zakres progów był wystarczający.

Próg wybiera macro-F1 liczony dla wszystkich ataków razem. DoS Hulk to ok. 97% ataków, więc próg jest dobrany głównie pod niego. Dla rzadkiego FTP-Patator próg na 99. percentylu jest zbyt wysoki: większość tych ataków ma błąd rekonstrukcji poniżej progu, mimo że ROC-AUC dla FTP-Patator wynosi 0,985.

## Krzywe ROC

![Krzywe ROC](results_full/roc.png)

Krzywe ROC obu modeli dla wszystkich ataków razem i osobno dla każdego ataku. Pokazują, jak zmienia się wykrywalność ataków (TPR) i odsetek fałszywych alarmów (FPR) przy przesuwaniu progu. Random Forest przylega do lewego górnego rogu (AUC ≈ 1,000). Autoencoder osiąga AUC 0,989 dla DoS Hulk i 0,985 dla FTP-Patator. Oba ataki da się więc dobrze oddzielić od ruchu normalnego przesunięciem progu, a słaby wynik na FTP-Patator wynika z wyboru jednego progu dla obu ataków.

## Porównanie (zbiór testowy, atak vs ruch normalny)

| Metryka | Random Forest | Autoencoder |
|---|---:|---:|
| Accuracy | 0,9998 | 0,9617 |
| Precision | 0,9994 | 0,9477 |
| Recall | 0,9992 | 0,8320 |
| F1 | 0,9993 | 0,8860 |
| Macro-F1 | 0,9996 | 0,9315 |
| ROC-AUC | 1,0000 | 0,9890 |
| DoS Hulk: recall | 0,9992 | 0,8528 |
| DoS Hulk: F1 | 0,9993 | 0,8975 |
| FTP-Patator: recall | 0,9994 | 0,2243 |
| FTP-Patator: F1 | 0,9905 | 0,1719 |
| Czas strojenia [s] | 47,7 | 268,5 |
| Czas treningu [s] | 46,0 | 50,1 |
| Czas predykcji [s] | 0,14 | 0,09 |

Autoencoder ma niskie F1 dla FTP-Patator z dwóch powodów. Wykrywa tylko 22% tych ataków (niski recall), a 2 464 fałszywe alarmy na ruchu normalnym przewyższają liczbę wykrytych ataków FTP (precision 0,14).

## Wnioski

- Random Forest uczy się na oznaczonych przykładach ataków. Wykrywa i rozróżnia oba ataki prawie bezbłędnie.
- Autoencoder uczy się tylko na ruchu normalnym. Przy progu z 1% fałszywych alarmów wykrywa 85% ataków DoS Hulk, ale tylko 22% FTP-Patator. Wysokie ROC-AUC (0,985) pokazuje, że FTP-Patator też odstaje od normy, tylko słabiej niż DoS Hulk. Jeden wspólny próg nie pasuje do obu ataków naraz.
- Wybór progu to kompromis: niższy próg wykrywa więcej ataków, ale daje więcej fałszywych alarmów. Przy 95. percentylu autoencoder wykrywał 95% ataków przy 5% fałszywych alarmów.
- Zaletą autoencodera jest to, że nie potrzebuje przykładów ataków, więc może wykryć także atak, którego wcześniej nie widział. Gdy przykłady znanych ataków są dostępne, lepszy jest Random Forest.
- Oba modele przewidują wyniki dla 300 tys. połączeń w ułamku sekundy.
