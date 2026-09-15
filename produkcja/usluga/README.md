---
name: README
description: Galaz 45 — repozytorium instytucji (sady, prokuratury, komornicy): baza, API 8772 i bieg miesieczny
product: Danaco LEX
version: 1.0.0
date: 05.09.2026
mark: przepakowanie/fala B cz. 1
---

# 45 — Repozytorium instytucji

**Co tu jest:** baza `instytucje.db` (sady, prokuratury, komornicy), API `danaco-instytucje-api`
(10.66.0.2:8772), bieg miesieczny `danaco-instytucje.timer` oraz pobieracze i ladowacze zrodel.

**Uslugi:** `danaco-instytucje-api.service` (ciagla), `danaco-instytucje.service` + `.timer` (miesieczna).

**Dlaczego osobna galaz:** to wlasna usluga sieciowa z wlasna baza — koncepcja z 08:11 jeszcze
jej nie znala. Zgodnie z regula „kazda usluga sieciowa ma wlasne drzewo" dostala numer 45,
miedzy witryna (40) a mostami dla klientow (50). Konsument: sekcja `/instytucje` w witrynie LEX.

**Poprzednie polozenie:** `/srv/danaco/instytucje` (do 05.09.2026 11:00 UTC).

Danaco Core CRS v1.0.0 / © Danaco Holding Group
