# Niezależne wydanie testowe RideTube

Źródło: vendor/ridetube (pełne drzewo v0.7.4). Budujemy kopię roboczą z nowymi numerami wersji aplikacji 0.7.5 i usługi 0.5.16, aby MGU widział aktualizację po wcześniejszej instalacji. Logika aplikacji i zachowanie w ruchu bez zmian. Node.js 22.23.4 to przypięty oryginalny pakiet runtime hostowany w naszym release. MGU Store, systemowy renderer, Python i aktualizacje yt-dlp pozostają zależnościami; nie zmieniamy ich wersji ani nie dołączamy opcjonalnej modyfikacji renderera.

W CI budujemy aplikację bez dystrybucji BMW SDK, kompilujemy dekoder i usługę, wykonujemy testy upstream i testy katalogu. Kopia dotychczasowego katalogu jest artefaktem. Nowe paczki są publikowane w repo Cockpit+ wyłącznie po pomyślnych testach. Katalog seampl/bmw-apps pozostaje bez zmian.
