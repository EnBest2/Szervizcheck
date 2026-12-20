# Szervizcheck – Autós Szerviznyilvántartó (PC + Mobil / Web)

Modern, sötét műhely-tematikájú többjárműves szerviznyilvántartó alkalmazás **Windows asztali program** (`PySide6`) és **mobil/webes PWA** (`GitHub Pages`) kivitelben — **közös, privát GitHub Gist felhő szinkronnal** összekötve.

## Fő funkciók

- **Több autó kezelése**: interaktív felső járműváltó menü (`⌄`), gyors autóváltás, szerkesztés és törlés.
- **Egyedi importálható embléma**: a bal felső kör emblémára kattintva saját márkalogó tölthető fel (PNG, JPG, SVG, WEBP), járművenként vagy alapértelmezettként.
- **Olajcsere & Vezérlés periódusok**: automatikus hátralévő km számítás, figyelmeztető sávok és műszaki vizsga visszaszámláló.
- **Egyéb (1 év)**: az Egyéb fül átláthatóan az elmúlt 1 év bejegyzéseit mutatja, a régebbi tételek az **Adatbázis** fülön maradnak kereshetők.
- **Költségek & Garázs**: éves bontás kategóriánként, kereshető szervizadatbázis, JSON export/import és **Teljes nullázás**.
- **PC ↔ Mobil felhő szinkron**: privát GitHub Gist alapú valós idejű adatszinkron 1 lépéses `SZC1:...` párosítási kóddal (a személyes adatok privátok maradnak).

## Használat

### 1. Web / Mobil (GitHub Pages)
👉 **Élő webes/mobilos app:** [https://enbest2.github.io/Szervizcheck/](https://enbest2.github.io/Szervizcheck/)

Nyisd meg telefonon vagy böngészőben, és mobilon a **Hozzáadás a kezdőképernyőhöz** opcióval appként is kirakhatod.

### 2. Windows Asztali App (Telepítővel)
👉 **Letöltés (Windows telepítő):** [Szervizcheck_Telepito.exe – Legfrissebb Release](https://github.com/EnBest2/Szervizcheck/releases/latest)

Vagy indítsd forráskódból:

```bash
pip install -r requirements.txt
python szervizcheck.py
```

### 3. PC és Mobil összekötése (3 egyszerű lépés)
1. Nyisd meg a [GitHub Personal Access Tokens (Classic)](https://github.com/settings/tokens/new?scopes=gist&description=Szervizcheck%20Szinkron) oldalt, és generálj egy tokent kizárólag a **`gist`** jogosultsággal.
2. A PC-s **Szervizcheck** alkalmazásban nyisd meg a **Beállítások → GitHub Felhő Szinkron** kártyát, illeszd be a tokent, majd kattints az **Új szinkron létrehozása** gombra.
3. Kattints a **Párosítási kód másolása** gombra, majd a mobilos webes verzió **Beállítások** fülén illeszd be a `SZC1:...` kódot és nyomd meg az **Összeköt** gombot!

Innentől minden új autó, km-frissítés, olajcsere vagy embléma automatikusan szinkronizálódik a két eszköz között.
