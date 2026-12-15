"""Creează și verifică stratul de bază cu raportări din ArcGIS (T27).

    python setup_layer.py check        verifică doar credentialele
    python setup_layer.py create       creează stratul, dacă nu există, apoi îl verifică
    python setup_layer.py verify       verifică schema și că stratul este privat
    python setup_layer.py smoke-test   scrie, citește și șterge o raportare cu fotografie
"""

import argparse
import base64
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from schema import DEFAULT_STATUS, layer_definition, schema_problems, service_definition

TIMEOUT_SECONDS = 30
# PNG de 1x1 pixel, pentru testarea atașamentelor.
TEST_PHOTO = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


class ArcGISError(Exception):
    """Eroare care poate fi afișată utilizatorului (nu conține cheia)."""


class ArcGISRefused(ArcGISError):
    """ArcGIS a răspuns și a refuzat operația (nu este o problemă de rețea)."""


class ArcGISClient:
    def __init__(self, portal_url, api_key, session=None):
        self.sharing_url = f"{portal_url.rstrip('/')}/sharing/rest"
        self._api_key = api_key
        self._session = session or requests.Session()

    def post(self, url, files=None, anonymous=False, **params):
        # POST și la citire: cheia stă în body, nu în URL-uri care ajung în loguri.
        data = {"f": "json", **params}
        if not anonymous:
            data["token"] = self._api_key
        try:
            response = self._session.post(url, data=data, files=files, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            body = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ArcGISError(f"Cererea către {url} a eșuat: {error}") from error

        # ArcGIS răspunde cu HTTP 200 și când operația a eșuat.
        if "error" in body:
            error = body["error"]
            details = " ".join(d for d in error.get("details") or [] if d)
            raise ArcGISRefused(
                f"ArcGIS a refuzat {url}: [{error.get('code')}] {error.get('message')} {details}".strip()
            )
        return body

    def username(self):
        username = self.post(f"{self.sharing_url}/community/self").get("username")
        if not username:
            raise ArcGISError(
                "Cheia este acceptată, dar nu este legată de un utilizator. "
                "Vezi în README ce tip de cheie trebuie creată."
            )
        return username

    def find_service(self, username, name):
        """Caută serviciul în folderul rădăcină al contului."""
        start = 1
        while start > 0:
            page = self.post(
                f"{self.sharing_url}/content/users/{username}", start=start, num=100
            )
            for item in page.get("items", []):
                if item["type"] == "Feature Service" and item["title"] == name:
                    return item
            start = page.get("nextStart", -1)
        return None

    def create_service(self, username, name):
        result = self.post(
            f"{self.sharing_url}/content/users/{username}/createService",
            createParameters=json.dumps(service_definition(name)),
            outputType="featureService",
            snippet="Raportări CivicMAP (strat de bază privat)",
            tags="civicmap",
        )
        if not result.get("success"):
            raise ArcGISError(f"Serviciul nu a fost creat: {result}")
        return result.get("encodedServiceURL") or result["serviceurl"]

    def add_layer(self, service_url):
        admin_url = service_url.replace("/rest/services/", "/rest/admin/services/", 1)
        result = self.post(
            f"{admin_url}/addToDefinition",
            addToDefinition=json.dumps({"layers": [layer_definition()]}),
        )
        if not result.get("success"):
            raise ArcGISError(f"Stratul nu a fost adăugat: {result}")


def create(client, username, name):
    item = client.find_service(username, name)
    if item:
        print(f"Serviciul {name} există deja, nu îl recreez.")
        service_url = item["url"]
    else:
        service_url = client.create_service(username, name)
        print(f"Serviciul {name} a fost creat.")

    # Acoperă și o rulare anterioară întreruptă înainte de adăugarea stratului.
    if not client.post(service_url).get("layers"):
        client.add_layer(service_url)
        print("Stratul, domeniile și atașamentele au fost adăugate.")


def verify(client, username, name):
    """Ridică ArcGISError dacă stratul nu respectă schema sau nu este privat."""
    item = client.find_service(username, name)
    if not item:
        raise ArcGISError(f"Serviciul {name} nu există. Rulează întâi: python setup_layer.py create")

    layer_url = f"{item['url']}/0"
    problems = schema_problems(client.post(layer_url))
    if item.get("access") != "private":
        problems.append(f"elementul este partajat ({item.get('access')}), dar conține user_id")
    if readable_without_key(client, layer_url):
        problems.append("stratul poate fi citit fără autentificare")
    if problems:
        raise ArcGISError("Stratul nu este corect:\n" + "\n".join(f"  - {p}" for p in problems))
    return item["id"], layer_url


def readable_without_key(client, layer_url):
    try:
        client.post(f"{layer_url}/query", anonymous=True, where="1=1", returnCountOnly="true")
    except ArcGISError as error:
        # Doar un refuz de acces dovedește că stratul este privat.
        if re.search(r"\[(401|403|498|499)\]", str(error)):
            return False
        raise
    return True


def smoke_test(client, layer_url):
    """Scrie o raportare cu fotografie, o recitește și o șterge."""
    attributes = {
        "category": "ALTELE",
        "status": DEFAULT_STATUS,
        "description": "Test automat T27, se șterge imediat.",
        "created_at": int(time.time() * 1000),
        "user_id": "test-t27",
    }
    feature = {
        "geometry": {"x": 26.1025, "y": 44.4268, "spatialReference": {"wkid": 4326}},
        "attributes": attributes,
    }
    result = client.post(f"{layer_url}/addFeatures", features=json.dumps([feature]))
    object_id = _object_id(result["addResults"][0])

    try:
        result = client.post(
            f"{layer_url}/{object_id}/addAttachment",
            files={"attachment": ("test.png", TEST_PHOTO, "image/png")},
        )
        _object_id(result["addAttachmentResult"])

        found = client.post(
            f"{layer_url}/query", objectIds=object_id, outFields="*", outSR=4326
        )["features"]
        if len(found) != 1:
            raise ArcGISError(f"Raportarea de test {object_id} nu a putut fi recitită.")
        for name, value in attributes.items():
            if found[0]["attributes"].get(name) != value:
                raise ArcGISError(f"Câmpul {name} s-a întors diferit: {found[0]['attributes']}")
        point = found[0]["geometry"]
        if abs(point["x"] - 26.1025) > 1e-5 or abs(point["y"] - 44.4268) > 1e-5:
            raise ArcGISError(f"Locația s-a întors diferit: {point}")

        photos = client.post(f"{layer_url}/{object_id}/attachments")["attachmentInfos"]
        if len(photos) != 1:
            raise ArcGISError("Fotografia de test nu a fost salvată.")
    finally:
        result = client.post(f"{layer_url}/deleteFeatures", objectIds=object_id)
        _object_id(result["deleteResults"][0])


def _object_id(result):
    if not result.get("success"):
        raise ArcGISError(f"Operația de editare a eșuat: {result.get('error')}")
    return result["objectId"]


def connect():
    """Citește .env și întoarce clientul, utilizatorul și numele stratului de bază."""
    load_dotenv(Path(__file__).with_name(".env"))
    api_key = os.getenv("ARCGIS_API_KEY", "").strip()
    if not api_key:
        raise ArcGISError("Lipsește ARCGIS_API_KEY. Copiază .env.example în .env și completează-l.")
    name = os.getenv("ARCGIS_SERVICE_NAME") or "civicmap_reports"
    client = ArcGISClient(os.getenv("ARCGIS_PORTAL_URL") or "https://www.arcgis.com", api_key)
    username = client.username()
    print(f"Autentificat ca {username}.")
    return client, username, name


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=["check", "create", "verify", "smoke-test"])
    command = parser.parse_args().command

    client, username, name = connect()
    if command == "check":
        return
    if command == "create":
        create(client, username, name)

    item_id, layer_url = verify(client, username, name)
    print("Schema este corectă, iar stratul este privat.")
    if command == "smoke-test":
        smoke_test(client, layer_url)
        print("Scrierea, citirea, fotografia și ștergerea funcționează.")
    print(f"Item ID: {item_id}\nURL strat: {layer_url}")


if __name__ == "__main__":
    try:
        main()
    except ArcGISError as error:
        sys.exit(f"Eroare: {error}")
