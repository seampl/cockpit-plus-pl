# BMW Apps PL — iDrive 7

Niezależny zestaw rozszerzeń dla BMW z MGU i iDrive 7. Projekt społecznościowy, niepowiązany z BMW. Aktualizacje mają trafiać przez jedno źródło MGU Store; identyfikatory aplikacji pozostają takie same, aby nie tworzyć podwójnych instalacji.

**Status: przygotowanie do zamkniętych testów. Katalog nie został jeszcze opublikowany.** Pierwszy zestaw będzie udostępniony dopiero po weryfikacji paczek, zależności, zgodności licencji i testach na aucie.

## Aplikacje

| Aplikacja | Funkcje |
|---|---|
| Cockpit+ | Mapa CarPlay na cyfrowych zegarach (FullView), konfigurowalna grafika, prędkość, tryb jazdy, ETA, karta manewrów, media, dane podróży i ciśnienia opon. Współdzieli odczyty temperatur i oblicza orientacyjne chłodzenie turbo. |
| Speed Limit PL | Limity prędkości TomTom (własny klucz) i regionalne dane OSM offline, znaki warunkowe, ostrzeżenia z baz kamer. Głos Zuzanny, wybór sygnału, odległości 300–1000 m i głośności 25–100%. Blitzer Live jest eksperymentalny, wyłączony domyślnie i wymaga uprawnionego dostępu oraz internetu. |
| Cluster Info PL | Cztery odczyty (np. olej, płyn chłodzący, skrzynia, dolot), pobieranie świeżych danych z Cockpit+, orientacyjny turbo timer widoczny domyślnie do 20 km/h. W wersji 1.8.4 opcjonalny odstęp od pojazdu, jeśli samochód dostarcza odpowiednie sygnały. |

## Zanim zainstalujesz

Wymagany działający MGU Store, kompatybilny firmware iDrive 7, cyfrowe zegary i właściwe zależności. Nie wszystkie kombinacje wyposażenia są sprawdzone. Nie instaluj konkurencyjnych patchy CarPlay lub renderera jednocześnie. Wykonaj kopię ustawień. Instalację, aktualizacje i konfigurację wykonuj na postoju. Nie traktuj danych limitów, ostrzeżeń ani turbo timera jako gwarancji; obowiązują rzeczywiste znaki i instrukcje samochodu. Funkcje ostrzegania używaj tylko tam, gdzie jest to dozwolone.

## Instalacja (po opublikowaniu katalogu)

W MGU Store dodaj źródło GitHub `seampl/bmw-apps`, typ **Releases**. Zainstaluj wymagane narzędzia i aplikacje zgodnie z zależnościami katalogu. Nie dodawaj jednocześnie starych forków tych samych aplikacji. Po kolejnych wydaniach odśwież katalog i wybierz Update. Wersje są ustalane w `pins.json`; aktualizacja nie zmienia identyfikatorów pakietów.

## Zgłaszanie błędów

Podaj model/rocznik, wersję oprogramowania MGU, wersje trzech aplikacji i komponentów, źródło nawigacji, warunki dzień/noc oraz kroki odtworzenia. Zdjęcia i logi zbieraj na postoju albo przez pasażera. Usuń z logów klucze API, dane kont, VIN i lokalizacje prywatne. Nie publikuj danych innych osób.

## Aktualizacje i źródła

Kod rozwijany osobno: [Cockpit+](https://github.com/seampl/cockpit-plus-pl), [Speed Limit](https://github.com/seampl/idrive7-custom-apps), [Cluster Info](https://github.com/seampl/idrive7-cluster-info). Bazowe projekty: [polski Cockpit+](https://github.com/bmw-apps/cockpit-plus-pl), [Cluster+](https://github.com/chyiz/idrive7-cluster-plus), [idrive-apps / renderer](https://github.com/robertnisipeanu/idrive-apps), [MGU Store](https://github.com/robertnisipeanu/mgu-store), [Cluster Info](https://github.com/eroobeeroo/idrive7-cluster-info). Zachowujemy oryginalne licencje i informacje o autorach. SDK BMW nie jest dołączane. Dane zewnętrzne i głosy mają odrębne warunki; przed udostępnieniem trzeba potwierdzić możliwość redystrybucji lub wyłączyć zewnętrzne zasoby z publicznej paczki.

Katalog składany jest z ustalonych wersji; brak automatycznego pobierania nieprzetestowanych commitów z main. Zmiana pinów uruchamia build i kontrolę sum SHA-256. Publikacja następuje dopiero po jawnej akceptacji. Wymagania z manifestów są zachowane; brakujące zależności muszą być potwierdzone przed wydaniem. Pierwszy build próbny używa istniejącego wydania Cockpit+ 0.9.37, nie nowej niezweryfikowanej bazy natywnej.

## Uruchomienie repozytorium dystrybucyjnego

Przenieś `README.md`, `pins.json` oraz `build.py` do katalogu głównego nowego repozytorium, a `publish.yml` do `.github/workflows/release.yml`. Push buduje katalog próbny, nie publikuje go. Po sprawdzeniu wersji, praw do zasobów, zależności i testów ustaw odpowiednie flagi w `pins.json`; uruchom workflow z `publish=true`. Wydanie ma własny niezmienny tag, a katalog Store jest przełączany dopiero po wysłaniu wszystkich paczek. Kolejna aktualizacja wymaga podbicia wersji zmienionych aplikacji w ich repozytoriach, aktualizacji pinów i zatwierdzenia wydania.
