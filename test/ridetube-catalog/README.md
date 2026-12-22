# Osobisty test RideTube

Do istniejącego katalogu wydań Cockpit+ dodajemy trzy wpisy opcjonalne: aplikację RideTube 0.7.4, usługę 0.5.15 i Node.js 22.23.4. Pakiety zaznaczone w katalogu wskazują na oryginalne wydanie upstream; nie modyfikujemy binariów, renderera ani dotychczasowych komponentów. Domyślne zachowanie aplikacji podczas ruchu jest bez zmian. Test odtwarzania wykonujemy na postoju.

Aplikacja pochodzi z https://github.com/JustAnotherPU/ridetube (GPL-3.0-or-later). Nie dołączamy opcjonalnej modyfikacji renderera. Catalog w seampl/bmw-apps pozostaje bez zmian. Osobisty katalog jest publiczny; test jest widoczny dla osób, które korzystają ze źródła Cockpit+, a nie dla osób mających tylko BMW Apps PL.

Kopia poprzedniego katalogu jest artefaktem audytu; aktualizacja jest odmówiona, jeśli katalog zmienił się od przypiętego SHA256. Po testach można przywrócić kopię lub ponownie opublikować katalog Cockpit+.
