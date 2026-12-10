Mamy gotowy i uruchomiony cały program: dataset został oczyszczony, a oba modele, Random Forest i autoencoder, są wytrenowane, nastrojone i porównane na zbiorze testowym. Random Forest wykrywa prawie 100% ataków DoS Hulk i FTP-Patator, myli się w kilkudziesięciu przypadkach na 300 tysięcy i dodatkowo rozpoznaje rodzaj ataku. Autoencoder, uczony tylko na normalnym ruchu, wykrywa około 95% ataków, ale ok. 5% normalnego ruchu oznacza jako atak, co przy rzadkim FTP-Patator daje dużo fałszywych alarmów. Zauważyliśmy, że dla Random Forest najważniejszą cechą jest port docelowy, więc wynik bliski 100% może częściowo wynikać z rozpoznawania usługi, a nie samego zachowania ruchu. Czy ma Pan jakieś uwagi do wyników albo czegoś brakuje, bo zostało nam już tylko przygotowanie prezentacji?

Random Forest zna ataki, bo widział ich przykłady, więc rozpoznaje je prawie bezbłędnie. Autoencoder zna tylko normalny ruch i zgłasza wszystko, co odstaje, więc wyłapuje ok. 95% ataków, ale też ok. 5% normalnego ruchu. W zamian mógłby wykryć atak, którego nigdy wcześniej nie widział.

==================

DoS Hulk to głośny atak.

Atakujący zasypuje serwer WWW (port 80) tysiącami żądań HTTP na sekundę.
Każde żądanie jest trochę inne, np. ma losowe adresy i nagłówki, żeby serwer nie mógł odpowiadać z pamięci podręcznej.
Cel: przeciążyć serwer, żeby przestał odpowiadać prawdziwym użytkownikom.
W danych: bardzo dużo połączeń o nietypowych rozmiarach i czasach.
FTP-Patator to cichy atak.

Patator to narzędzie do zgadywania haseł.
Łączy się z serwerem FTP (port 21) i próbuje kolejnych par login–hasło, jedna po drugiej.
Pojedyncze połączenie wygląda jak zwykła nieudana próba logowania, więc trudno je odróżnić od normalnego ruchu.
W danych jest go mało: ok. 6 tys. połączeń na ok. 1 mln.
Wybraliśmy je, bo są skrajnie różne: jeden atak jest masowy i głośny, drugi rzadki i dyskretny.