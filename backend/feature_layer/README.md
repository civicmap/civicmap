# Feature Layer-ul cu raportări (T27)

Scriptul creează în ArcGIS stratul **privat** în care backend-ul salvează raportările, apoi verifică
dacă schema lui este cea din `schema.py`. Harta publică nu citește acest strat, ci view-ul din T28.

## Schema

Strat de puncte, cu atașamente activate pentru fotografie. Toate câmpurile sunt obligatorii.

| Câmp | Tip | Observații |
| --- | --- | --- |
| `category` | text (20) | domeniu: `GROAPA`, `ILUMINAT`, `TROTUAR`, `DESEURI`, `ALTELE` |
| `status` | text (20) | domeniu: `NOUA` (implicit), `VALIDATA`, `RESPINSA`, `IN_LUCRU`, `REZOLVATA` |
| `description` | text (1000) | |
| `created_at` | dată | milisecunde UTC |
| `user_id` | text (36) | id-ul din PostgreSQL; **nu se expune** în view-ul public |

Observația de la respingere și istoricul statusurilor se păstrează în PostgreSQL.

Backend-ul trebuie să verifice singur categoria, trecerile între statusuri și limita de 5 MB pe
fotografie. Nu vă bazați pe domenii pentru validarea cererilor trimise prin REST.

## Cheia ArcGIS

Din contul ArcGIS, creați un element **API key credentials**:

1. Alegeți **Private application with all owner privileges**, varianta care lucrează în numele contului.
2. Puneți o expirare scurtă (câteva zile).
3. Copiați `.env.example` ca `.env` și completați `ARCGIS_API_KEY`.

Această cheie are toate drepturile contului: folosiți-o doar pentru acest script, nu o puneți în
frontend sau în Git și ștergeți-o după ce stratul este creat. Pentru backend (T08) se creează altă
cheie, cu acces doar la acest strat.

## Rulare

```bash
cd backend/feature_layer
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python setup_layer.py check        # verifică doar cheia, nu modifică nimic
python setup_layer.py create       # creează stratul și îl verifică
python setup_layer.py smoke-test   # scrie, citește și șterge o raportare de test
python setup_layer.py verify       # reverifică oricând schema și accesul
```

`create` poate fi rulat din nou: nu recreează și nu modifică un strat existent. Scriptul caută
serviciul în folderul rădăcină al contului, deci nu îl mutați în alt folder.

Pentru T08 și T28 sunt necesare valorile `Item ID` și `URL strat` afișate la final.

## View-ul cu raportările publice (T28)

`public_view.py` creează peste stratul de bază un view cu exact ce poate apărea pe harta publică:

- doar citire;
- doar raportările `VALIDATA`, `IN_LUCRU` și `REZOLVATA`;
- fără `user_id`;
- cu fotografiile raportărilor validate, deci adminul respinge pozele cu fețe sau numere de
  înmatriculare.

Contul este de tip ArcGIS Location Platform, care
[nu permite partajarea publică](https://location.arcgis.com/help/data-sharing-and-access/) a datelor
găzduite. De aceea view-ul rămâne **privat**: backend-ul îl citește cu cheia lui și trimite raportările
hărții (T17). Cheia nu ajunge în browser.

```bash
python public_view.py seed         # adaugă raportările de test în stratul de bază
python public_view.py create       # creează view-ul și îl verifică
python public_view.py verify       # reverifică oricând ce expune view-ul și că este privat
python public_view.py clear-seed   # șterge doar raportările de test
```

`seed` se rulează primul: fără raportări `NOUA` sau `RESPINSA` în strat nu se poate dovedi că filtrul
le ascunde. Datele de test au `user_id` = `test-t28` și descrierea începe cu `[TEST]`. `seed` poate fi
rulat din nou fără să le dubleze. `create` poate fi și el rulat din nou: reaplică filtrul și câmpurile
vizibile pe view-ul existent.

Pentru hartă, backend-ul folosește `URL view` afișat la final, nu `URL strat`. Cheia lui are nevoie de
acces la ambele elemente: scrie în stratul de bază și citește din view.

## Teste

```bash
python -m unittest
```

Testele folosesc un ArcGIS simulat, deci nu au nevoie de cheie sau de internet.
