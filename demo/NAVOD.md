# PrivacyLens — demo na krúžok (5 minút)

Všetky súbory sú falošné demo dáta (Jane Tester, GPS = centrum Bratislavy).
Nič osobné, môžeš ukázať komukoľvek.

Demo súbory nie sú v repozitári ako binárky — vygeneruje ich skript
`make_demo_files.py` priamo u teba.

## Príprava (raz)
```powershell
git clone https://github.com/PTS-6845/PrivacyLens
cd PrivacyLens
pip install Pillow
python demo\make_demo_files.py
$env:PYTHONPATH="src"
```

## Ukážka
1. Fotka s GPS — najsilnejší moment:
```powershell
python -m privacylens scan demo\photo.jpg
```
Pointa: fotka prezradí presnú polohu aj autora, hoci na nej nič také nevidno.

2. Dokument so skrytými zmenami a komentárom:
```powershell
python -m privacylens scan demo\sample.docx
```
Pointa: zmazané vety a komentár "do not send this" v súbore stále sú.

3. Excel so skrytými hárkami Salaries a VerySecret:
```powershell
python -m privacylens scan demo\sample.xlsx
```

4. Vyčistenie do bezpečnej kópie (originál sa nemení):
```powershell
python -m privacylens clean demo\sample.docx
python -m privacylens scan demo\sample.clean.docx
```
Pointa: vlastnosti a komentáre sú preč. Sledované zmeny zámerne ostávajú
a nástroj ich ďalej hlási ako HIGH — tie musí autor prijať/zamietnuť sám,
inak by čistenie mohlo dokument pokaziť. Úprimný limit, nie skrytá chyba.

## Jedna veta na záver
Všetko beží lokálne a offline — súbory nikdy neopustia počítač.
Web tímu: https://pts-6845.github.io/

Made by PTS6845 — https://battingchart300.github.io
