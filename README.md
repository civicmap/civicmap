# civicmap

## Branch-uri

Fiecare task are branch-ul lui, pornit din `main`, cu numele `TXY-TASK_NAME`:

- `TXY` este numărul taskului din planificare (de exemplu `T16`);
- `TASK_NAME` este un nume scurt, în PascalCase, fără spații sau diacritice.

Exemple: `T16-AngularSetup`, `T27-FeatLayer`, `T28-PublicView`.

```bash
git switch main
git pull
git switch -c T16-AngularSetup
```
