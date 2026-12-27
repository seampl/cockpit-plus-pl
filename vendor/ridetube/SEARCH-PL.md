# RideTube 0.7.6 – test wyszukiwania

Paczka aplikacji współpracuje z dotychczasową usługą 0.5.15. Nie zmienia zasad wyświetlania obrazu ani systemowej klawiatury.

## Wyszukiwarka

Po wyszukaniu frazy przewiń nad wyniki i wybierz **Dodaj do ulubionych**. Aby usunąć frazę, wyszukaj ją z ulubionych i wybierz **Usuń z ulubionych**. Historia i ulubione mieszczą po 10 fraz. Historia usuwa najstarszą frazę automatycznie. Pełne ulubione wymagają wskazania frazy do usunięcia. Obie listy pozostają w ustawieniach auta.

## Pilot i dyktowanie

Na postoju otwórz **Szukaj → Pilot pasażera** albo **Szukaj głosowo** i włącz pilota. Telefon pasażera połącz z hotspotem BMW. Zeskanuj QR aparatem. Na stronie dotknij pola tekstowego, wybierz mikrofon klawiatury, podyktuj frazę i wyślij. Kafelek mikrofonu otwiera parowanie i instrukcję. Nie uruchamia mikrofonu MGU.

## Siri i polskie dyktowanie przez Skróty

Skonfiguruj na postoju. Zainstaluj Scriptable na iPhonie. W aplikacji utwórz skrypt RideTube i wklej zawartość RideTube.js. Utwórz dwa skróty w aplikacji Skróty.

1. **Paruj RideTube** – dodaj skanowanie kodu QR, następnie pobranie tekstu z wyniku i akcję Scriptable Run Script. Wybierz RideTube, a w polu Parameter podaj tekst skanu wraz z fragmentem po #. Dodaj odczytanie wyniku na głos. Skanuj wyłącznie QR pilota własnego BMW. Zezwól na dostęp do sieci lokalnej. Oczekiwany komunikat „Połączono z RideTube”.
2. **Search RideTube** – dodaj dyktowanie tekstu w języku polskim, następnie Scriptable Run Script z tym samym skryptem i podyktowanym tekstem jako Parameter. Dodaj odczytanie wyniku. Nazwę skrótu dobierz do języka Siri. Uruchom go głosowo. Wyszukiwanie nie uruchamia filmu automatycznie.

Skrypt korzysta z lokalnego HTTP pilota na porcie 8471. Używaj tylko zaufanego hotspotu BMW. Kod daje dostęp do pilota, nie udostępniaj go. Sesja wygasa zgodnie z licznikiem na ekranie. Po wygaśnięciu ponów parowanie. Aby skasować dane z pęku kluczy, przekaż skryptowi tekst reset-session. Podczas używania CarPlay sprawdź, czy telefon ma dostęp do hotspotu i czy Siri pozwala wykonać skrót przy zablokowanym ekranie. Wymaga weryfikacji w aucie.
