"""Creează și verifică view-ul cu raportările publice, peste stratul de bază (T28).

View-ul rămâne privat în ArcGIS: îl citește doar backend-ul, care trimite datele hărții.

    python public_view.py seed         adaugă raportările de test în stratul de bază
    python public_view.py create       creează view-ul, apoi îl verifică
    python public_view.py verify       verifică ce expune view-ul și că este privat
    python public_view.py clear-seed   șterge raportările de test
"""

import argparse
import json
import os
import sys

from schema import FIELDS, INITIAL_EXTENT, PUBLIC_FIELDS, PUBLIC_STATUSES, WEB_MERCATOR
from seed_data import SEED_USER_ID, seed_features
from setup_layer import ArcGISError, ArcGISRefused, connect, readable_without_key
from setup_layer import verify as verify_base

_STATUS_LIST = ", ".join(f"'{status}'" for status in PUBLIC_STATUSES)
PUBLIC_WHERE = f"status IN ({_STATUS_LIST})"
PRIVATE_WHERE = f"status NOT IN ({_STATUS_LIST})"
# Id tehnic aleatoriu, adăugat automat de ArcGIS; nu spune nimic despre utilizator.
SYSTEM_FIELDS = {"GlobalID"}
SUMMARY = "Raportări CivicMAP validate (view pentru hartă, doar citire)"


def create(client, username, name, base_url):
    """Creează view-ul, dacă nu există, și îi aplică filtrul și câmpurile vizibile."""
    item = client.find_service(username, name)
    if item:
        print(f"View-ul {name} există deja, îi reaplic configurația.")
    else:
        _create_service(client, username, name)
        item = client.find_service(username, name)
        if not item:
            raise ArcGISError(f"View-ul {name} a fost creat, dar nu apare încă. Rulează din nou create.")
        print(f"View-ul {name} a fost creat.")

    admin_url = item["url"].replace("/rest/services/", "/rest/admin/services/", 1)
    if not client.post(item["url"]).get("layers"):
        source = {
            "sourceServiceName": base_url.split("/")[-3],  # .../<nume>/FeatureServer/0
            "sourceLayerId": 0,
            "sourceLayerFields": "*",
        }
        layer = {"id": 0, "name": "Raportari", "adminLayerInfo": {"viewLayerDefinition": source}}
        _expect_success(
            client.post(
                f"{admin_url}/addToDefinition", addToDefinition=json.dumps({"layers": [layer]})
            )
        )
    definition = {
        "viewDefinitionQuery": PUBLIC_WHERE,
        "fields": [{"name": f["name"], "visible": f["name"] in PUBLIC_FIELDS} for f in FIELDS],
    }
    _expect_success(
        client.post(f"{admin_url}/0/updateDefinition", updateDefinition=json.dumps(definition))
    )


def _create_service(client, username, name):
    parameters = {
        "name": name,
        "isView": True,
        "sourceSchemaChangesAllowed": True,
        "isUpdatableView": False,
        "serviceDescription": SUMMARY,
        "capabilities": "Query",
        "spatialReference": WEB_MERCATOR,
        "initialExtent": INITIAL_EXTENT,
        "options": {"dataSourceType": "relational"},
    }
    _expect_success(
        client.post(
            f"{client.sharing_url}/content/users/{username}/createService",
            createParameters=json.dumps(parameters),
            isView="true",
            outputType="featureService",
            snippet=SUMMARY,
            tags="civicmap",
        )
    )


def _expect_success(result):
    if not result.get("success"):
        raise ArcGISError(f"ArcGIS nu a confirmat operația: {result}")


def verify(client, username, name, base_url):
    """Ridică ArcGISError dacă view-ul expune prea mult. Întoarce id-ul și URL-ul lui."""
    item = client.find_service(username, name)
    if not item:
        raise ArcGISError(f"View-ul {name} nu există. Rulează întâi: python public_view.py create")
    if not _count(client, base_url, PRIVATE_WHERE):
        raise ArcGISError(
            "Stratul nu are raportări NOUA sau RESPINSA, deci filtrul nu poate fi verificat. "
            "Rulează întâi: python public_view.py seed"
        )
    view_url = f"{item['url']}/0"
    problems = []
    layer = client.post(view_url)
    fields = {field["name"] for field in layer.get("fields", [])}
    if fields - SYSTEM_FIELDS != set(PUBLIC_FIELDS):
        problems.append(f"câmpurile vizibile sunt {sorted(fields)}, nu {sorted(PUBLIC_FIELDS)}")
    if layer.get("capabilities") != "Query":
        problems.append(f"capabilitățile sunt {layer.get('capabilities')!r}, nu 'Query'")
    if layer.get("hasAttachments") is not True:
        problems.append("fotografiile nu sunt disponibile")

    if _count(client, view_url, PRIVATE_WHERE):
        problems.append("raportările NOUA sau RESPINSA sunt vizibile")
    visible = _count(client, view_url, "1=1")
    expected = _count(client, base_url, PUBLIC_WHERE)
    if visible != expected:
        problems.append(f"se văd {visible} raportări, nu {expected}")

    # Un câmp ascuns nu trebuie să poată fi ghicit nici prin filtrare.
    if not _refused(
        client, f"{view_url}/query", where="user_id IS NOT NULL", returnCountOnly="true"
    ):
        problems.append("se poate filtra după user_id")
    # 1=0 nu șterge nimic, nici dacă operația ar fi permisă din greșeală.
    if not _refused(client, f"{view_url}/deleteFeatures", where="1=0"):
        problems.append("view-ul acceptă modificări")
    if item.get("access") != "private":
        problems.append(f"elementul este partajat ({item.get('access')})")
    if readable_without_key(client, view_url):
        problems.append("view-ul poate fi citit fără cheie")

    if problems:
        raise ArcGISError("View-ul nu este corect:\n" + "\n".join(f"  - {p}" for p in problems))
    return item["id"], view_url


def _count(client, layer_url, where):
    result = client.post(f"{layer_url}/query", where=where, returnCountOnly="true")
    return result["count"]


def _refused(client, url, **params):
    try:
        client.post(url, **params)
    except ArcGISRefused:
        return True
    return False


def seed(client, base_url):
    """Înlocuiește raportările de test; întoarce câte au fost adăugate."""
    clear_seed(client, base_url)
    features = seed_features()
    result = client.post(
        f"{base_url}/addFeatures", features=json.dumps(features), rollbackOnFailure="true"
    )
    _expect_edits(result["addResults"], len(features))
    return len(features)


def clear_seed(client, base_url):
    """Șterge doar raportările de test; întoarce câte au fost șterse."""
    found = client.post(
        f"{base_url}/query", where=f"user_id = '{SEED_USER_ID}'", returnIdsOnly="true"
    )
    ids = found.get("objectIds") or []
    if ids:
        result = client.post(f"{base_url}/deleteFeatures", objectIds=",".join(map(str, ids)))
        _expect_edits(result["deleteResults"], len(ids))
    return len(ids)


def _expect_edits(results, expected):
    failed = [result for result in results if not result.get("success")]
    if failed or len(results) != expected:
        raise ArcGISError(f"Editarea a eșuat ({len(results)} din {expected} răspunsuri): {failed}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=["seed", "create", "verify", "clear-seed"])
    command = parser.parse_args().command

    client, username, base_name = connect()
    view_name = os.getenv("ARCGIS_VIEW_NAME") or "civicmap_reports_public"
    _, base_url = verify_base(client, username, base_name)  # stratul de bază trebuie să fie privat

    if command == "seed":
        print(f"Au fost adăugate {seed(client, base_url)} raportări de test.")
        return
    if command == "clear-seed":
        print(f"Au fost șterse {clear_seed(client, base_url)} raportări de test.")
        return
    if command == "create":
        create(client, username, view_name, base_url)
    item_id, view_url = verify(client, username, view_name, base_url)
    print("View-ul este privat, doar pentru citire, fără user_id și fără raportări nevalidate.")
    print(f"Item ID: {item_id}\nURL view: {view_url}")


if __name__ == "__main__":
    try:
        main()
    except ArcGISError as error:
        sys.exit(f"Eroare: {error}")
