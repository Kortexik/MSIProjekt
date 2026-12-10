Temat: Wykrywanie ataków DoS Hulk i Brute Force FTP, SSH (?) w ruchu TCP/IP (Scenariusz 2 z regulaminu)
Te dwa ataki są do siebie niepodobne. DoS Hulk zalewa serwer żądaniami, a FTP-Patator po cichu zgaduje hasła. Ciekawe, jak poradzą sobie z nimi różne podejścia: klasyfikator, który uczy się na przykładach ataków, i autoencoder, który zna tylko normalny ruch.
Dane: https://www.kaggle.com/datasets/chethuhn/network-intrusion-dataset
Tuesday-WorkingHours.pcap_ISCX.csv: FTP-Patator (Brute Force FTP)
Wednesday-workingHours.pcap_ISCX.csv: DoS Hulk
Plan:
Dane i obróbka
Z plików zostawiamy tylko klasy BENIGN, DoS Hulk i FTP-Patator.
Czyszczenia, normalizacja, itd.
Dzielimy dane na treningowe i testowe
Pokażemy, ile rekordów odpadło i jak rozkładają się klasy.
Modele
Random Forest, który rozróżnia trzy klasy: ruch normalny, DoS Hulk i FTP-Patator.
Autoencoder w Keras uczony tylko na normalnym ruchu. Jeśli ruch za bardzo odbiega od normy, traktujemy go jako atak.
pytanie czy wiecej?
Testy
Accuracy, F1, precision, recall i macierz pomyłek, krzywe ROC, osobno dla każdego ataku, macro-F1 jeśli jest duża nierównowaga klas.
Stroimy parametry obu modeli.
Mierzymy, ile trwa trening i predykcja.
Finalizacja
Tabela z porównaniem obu modeli, sprawozdanie i prezentacja z demo kodu.
Wnioski, co się lepiej sprawdza.


