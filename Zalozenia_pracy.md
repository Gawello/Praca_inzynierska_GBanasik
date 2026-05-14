# Temat pracy dyplomowej

**Projekt i implementacja systemu wizyjnego do nadzoru linii produkcyjnej z wykrywaniem obecności człowieka w strefie niebezpiecznej oraz rozpoznawaniem wybranych komponentów**

---

# Założenia i cele pracy dyplomowej

## Cel pracy

Celem pracy jest zaprojektowanie i implementacja prototypowego systemu wizyjnego przeznaczonego do nadzoru stanowiska lub linii produkcyjnej, umożliwiającego wykrywanie obecności człowieka w zdefiniowanej strefie niebezpiecznej oraz rozpoznawanie wybranych komponentów produkcyjnych z wykorzystaniem algorytmów detekcji obrazu.

System ma charakter demonstracyjny i nie stanowi certyfikowanego systemu bezpieczeństwa maszyn.

---

## Zakres pracy

W ramach pracy przewiduje się realizację następujących zadań:

- Analiza zagadnień związanych z wykorzystaniem systemów wizyjnych w nadzorze procesów przemysłowych oraz bezpieczeństwie stanowisk produkcyjnych.
- Przegląd wybranych metod detekcji obiektów i ludzi w obrazach cyfrowych, ze szczególnym uwzględnieniem algorytmów opartych na sieciach neuronowych.
- Zaprojektowanie architektury systemu wizyjnego obejmującej:
  - moduł akwizycji obrazu,
  - moduł detekcji obiektów,
  - moduł analizy stref niebezpiecznych,
  - moduł podejmowania decyzji i sygnalizacji zdarzeń.
- Implementację systemu w środowisku systemu wbudowanego z wykorzystaniem platformy jednopłytkowej (np. Raspberry Pi lub równoważnej) oraz kamery cyfrowej.
- Opracowanie i wykorzystanie prostego zbioru danych do rozpoznawania wybranych komponentów produkcyjnych, w tym danych generowanych syntetycznie na podstawie modeli 3D.
- Przeprowadzenie testów funkcjonalnych systemu oraz analiza skuteczności detekcji ludzi i komponentów w różnych warunkach pracy.
- Sformułowanie wniosków oraz wskazanie możliwych kierunków dalszego rozwoju systemu.

---

## Metody i narzędzia

Do realizacji pracy planuje się wykorzystać:

- język Python oraz/lub C/C++,
- bibliotekę OpenCV,
- wybrany algorytm detekcji obiektów (np. YOLO),
- system operacyjny Linux,
- platformę sprzętową typu Raspberry Pi lub inny system embedded,
- narzędzia do generowania i augmentacji zbiorów danych obrazowych.

---

## Ograniczenia pracy

- System ma charakter prototypowy i demonstracyjny.
- Praca nie obejmuje certyfikacji systemu ani implementacji zgodnej z obowiązującymi normami bezpieczeństwa maszyn; przedstawione rozwiązanie nie stanowi systemu bezpieczeństwa w rozumieniu norm przemysłowych.
- Analiza działania systemu ogranicza się do wybranych scenariuszy testowych oraz ograniczonej liczby obiektów i komponentów.
- Funkcjonalność rozpoznawania komponentów produkcyjnych stanowi element opcjonalny i rozszerzający zakres pracy. Jej realizacja uzależniona jest od możliwości przygotowania odpowiedniego zbioru danych uczących oraz dopasowania modeli detekcji do specyfiki analizowanych elementów.
