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

## Teste

```bash
python -m unittest
```

Testele folosesc un ArcGIS simulat, deci nu au nevoie de cheie sau de internet.
