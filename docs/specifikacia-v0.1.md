# PrivacyLens — špecifikácia v0.1

Prvý projekt tímu PTS-6845. Lokálny analyzátor metadát dokumentov:
ukáže, čo súbor o tebe prezrádza, ohodnotí riziko a vie metadáta vyčistiť.
Všetko offline, súbory neopúšťajú počítač, žiadny účet.

## Čo v0.1 vie

1. **Analýza jedného súboru** — PDF, DOCX, XLSX, JPG/PNG:
   - autor, názov počítača, dátumy vytvorenia a úprav, použitý softvér
   - EXIF z fotiek: GPS súradnice, model fotoaparátu/telefónu
   - sledované zmeny a komentáre vo Worde, skryté hárky v Exceli
2. **Hodnotenie rizika** — nálezy zoradené podľa závažnosti
   (napr. GPS = vysoké, autor = stredné, softvér = nízke).
3. **Čistenie** — uloží kópiu bez metadát, originál nemení.
4. **Hromadný režim** — celý priečinok, report bezpečných a rizikových súborov.

## Technológie

- Python 3.11+, PySide6 GUI (rovnaký stack ako CONVERTOR-APP)
- Parsovanie: pypdf, python-docx/openpyxl (zip + XML), Pillow (EXIF)
- Testy: pytest, vzorkové súbory v `tests/fixtures/`

## Rozdelenie úloh pre tím

| Úloha | Popis |
|---|---|
| Parsery formátov | PDF/DOCX/XLSX/EXIF extrakcia metadát |
| GUI | PySide6 okno, drag & drop, zoznam nálezov |
| Riziká a report | pravidlá závažnosti, export reportu, čistenie |
| Testy a README | vzorkové súbory, testy, dokumentácia |

## Pravidlá projektu

- Lokálne a offline, žiadna telemetria, žiadny online check.
- Podpis „Made by PTS6845" + odkaz na https://pts-6845.github.io/
  v GUI pätičke, README a About.
- MIT licencia.
- Originál súboru sa nikdy nemení — čistenie vždy do novej kópie.

## Ďalšie verzie (návrh)

- v0.2: ďalšie formáty (PPTX, ODT, HEIC), porovnanie pred/po čistení
- v0.3: pravidlá pre školy a firmy (vlastné zoznamy citlivých údajov)
