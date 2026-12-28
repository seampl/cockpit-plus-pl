# BMW Mic Explorer 0.1.0 • BMW MGU iDrive 7

Wersja diagnostyczna. Brak rozpoznawania słów i połączeń sieciowych. Narzędzie nie przełącza tras mikrofonów ani nie wyłącza asystenta BMW. Wykrycie nazwy profilu nie potwierdza jeszcze dostępu do sygnału.

## Instalacja na postoju

W MGU Store wybierz Sources → seampl/cockpit-plus-pl → Releases. Po odświeżeniu wybierz BMW Mic Explorer. Alternatywnie użyj kanału Branch i gałęzi test/mic-explorer-010. Wybierz jedno źródło instalacji.

## Instalacja z USB

Rozpakuj ZIP. Skopiuj folder mgu-repo do katalogu głównego pendrive’a. Po podłączeniu w MGU Store wybierz Sources, All sources, BMW Mic Explorer i instalację wraz z BMW Mic Explorer Service. Wymagane są także mgu-deploy 0.7.11, mgu-python 1.0.2, mgu-render 0.6.11 oraz mgu-inputgate 1.0.0 lub nowsze z dotychczasowych źródeł. Jeżeli Store zgłasza oczekujący restart, wykonaj go na postoju.

## Pierwszy test

1. Zaparkuj, wybierz P, zakończ rozmowy, zamknij Siri i wycisz muzykę. Uzyskaj zgodę osób w aucie.
2. Wybierz Wykryj. Profil 26 oznacza dwa kanały mikrofonowe i sześć odniesienia, 21 dwa i jeden, 16 jeden i sześć, 11 jeden i jeden. VN to profil notatek głosowych. Przycisk Profil przełącza dostępne warianty. Zmiana kasuje poprzednią próbkę.
3. Nagraj / Stop rejestruje maksymalnie 3 sekundy. Powiedz „Wyszukaj koncert w Łodzi”. Drugi nacisk przerywa i usuwa próbkę. Wskaźniki pokazują RMS w dBFS, potem najwyższą wartość z kolejnych bloków. A i B nie mają jeszcze przypisanych stron kabiny.
4. Ustaw niską głośność i wybierz Odsłuch. Sprawdź zrozumiałość mowy. Spróbuj osobno z obu foteli. Gdy nie ma dźwięku, sprawdź kolejny profil. Podczas rozmów i działania Siri nie rozpoczynaj testu.
5. Oddzielnie naciśnij przycisk głosowy na kierownicy. Może uruchomić oryginalnego asystenta. Aplikacja tylko liczy sygnały PTT otrzymane podczas wyświetlania. Nie rozpoczyna w ten sposób nagrania.
6. Zrób zdjęcie ekranu z QR po każdym profilu. Raport ME01 zawiera kolejno listę profili, wybrany profil, maksymalne poziomy A/B, licznik PTT i kod stanu. Nie zawiera dźwięku, identyfikatora auta ani adresu internetowego.

Próbka pozostaje w RAM aplikacji do 60 sekund po rejestracji, podczas odsłuchu powstaje tymczasowy WAV w /dev/shm. Normalne zakończenie odtwarzania usuwa plik. Po awarii procesu plik może pozostać do restartu. Wyjście z widoku, ruch lub utrata aktualnego odczytu prędkości przerywa test. Wyczyść usuwa próbkę i wynik z interfejsu.

Brak profilu lub FileNotFoundError oznacza konieczność weryfikacji SmartX. EACCES, closed albo ENOENT wymagają sprawdzenia usługi i uprawnień. open-16 może oznaczać zajęty mikrofon. quiet oznacza słaby sygnał. Nie zmieniaj w ciemno tras audio. Odinstalowanie w Store w kolejności aplikacja, potem usługa.

## Źródła i licencja

GPL-3.0-or-later. Zestaw wykorzystuje kit z vendor/ridetube, obsługę Overlay na podstawie seampl/idrive7-custom-apps (4617197065657db8b0f206b06495ba441109e571) oraz nazwy profili SmartX z marilykinson-glitch/bmw-voice. Kod i testy w katalogu mic na gałęzi test/mic-explorer-010 repozytorium seampl/cockpit-plus-pl. Kompilację opisuje .github/workflows/mic-explorer.yml.
