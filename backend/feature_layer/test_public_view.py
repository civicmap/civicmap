"""Teste offline pentru view-ul cu raportările publice: ArcGIS simulat, cu datele într-un SQLite în memorie."""

import contextlib
import io
import json
import sqlite3
import unittest

import public_view
from schema import CATEGORIES, FIELDS, PUBLIC_FIELDS, STATUSES
from seed_data import SEED_USER_ID, seed_features
from setup_layer import ArcGISClient, ArcGISError
from test_setup_layer import DENIED, KEY, FakeResponse

ROOT = "https://services.test/org/arcgis/rest/services"
BASE = f"{ROOT}/reports/FeatureServer/0"
VIEW = f"{ROOT}/reports_public/FeatureServer"
COLUMNS = ("category", "status", "description", "created_at", "user_id")


class FakeArcGIS:
    """Ține locul lui requests.Session. `ignore` simulează setări neaplicate de ArcGIS."""

    def __init__(self, ignore=()):
        self.ignore = ignore
        self.db = sqlite3.connect(":memory:")
        self.db.execute(f"CREATE TABLE base (OBJECTID INTEGER PRIMARY KEY, {', '.join(COLUMNS)})")
        self.item = None
        self.source = None
        self.where = "1=1"
        self.fields = [field["name"] for field in FIELDS]
        self.capabilities = None
        self.calls = []

    def post(self, url, data, files=None, timeout=None):
        self.calls.append(url.rsplit("/", 1)[1])
        is_view = url.startswith(VIEW)
        public = is_view and self.item and self.item["access"] == "public"
        if data.get("token") != KEY and not public:
            return FakeResponse(DENIED)
        try:
            return FakeResponse(self.answer(url, data, "shown" if is_view else "base"))
        except sqlite3.OperationalError as error:
            return FakeResponse({"error": {"code": 400, "message": str(error)}})

    def answer(self, url, data, table):
        operation = url.rsplit("/", 1)[1]
        if url.endswith("/content/users/bob"):
            return {"items": [self.item] if self.item else [], "nextStart": -1}
        if operation == "createService":
            parameters = json.loads(data["createParameters"])
            assert parameters["isView"] and data["isView"] == "true"
            self.capabilities = parameters["capabilities"]
            self.item = {"id": "v1", "title": parameters["name"], "type": "Feature Service",
                         "url": VIEW, "access": "private"}
            return {"success": True}
        if operation == "addToDefinition":
            layer = json.loads(data["addToDefinition"])["layers"][0]
            self.source = layer["adminLayerInfo"]["viewLayerDefinition"]["sourceServiceName"]
            self.rebuild()
            return {"success": True}
        if operation == "updateDefinition":
            assert "/rest/admin/services/" in url
            definition = json.loads(data["updateDefinition"])
            if "filter" not in self.ignore:
                self.where = definition["viewDefinitionQuery"]
            if "fields" not in self.ignore:
                self.fields = [f["name"] for f in definition["fields"] if f["visible"]]
            self.rebuild()
            return {"success": True}
        if url == VIEW:
            return {"layers": [{"id": 0}] if self.source else []}
        if url == f"{VIEW}/0":
            # ArcGIS adaugă singur GlobalID, pe lângă câmpurile din schemă.
            return {"fields": [{"name": name} for name in [*self.fields, "GlobalID"]],
                    "capabilities": self.capabilities, "hasAttachments": True}
        if operation == "query":
            ids = [r[0] for r in self.db.execute(f"SELECT OBJECTID FROM {table} WHERE {data['where']}")]
            return {"objectIds": ids or None} if "returnIdsOnly" in data else {"count": len(ids)}
        if operation == "addFeatures":
            for feature in json.loads(data["features"]):
                values = [feature["attributes"][column] for column in COLUMNS]
                self.db.execute(f"INSERT INTO base ({', '.join(COLUMNS)}) VALUES (?,?,?,?,?)", values)
            return {"addResults": [{"success": True}] * len(json.loads(data["features"]))}
        if operation == "deleteFeatures":
            if table == "shown" and self.capabilities == "Query":
                return {"error": {"code": 400, "message": "Operation not supported"}}
            ids = data.get("objectIds", "")
            self.db.execute(f"DELETE FROM base WHERE OBJECTID IN ({ids})")
            return {"deleteResults": [{"success": True} for _ in ids.split(",") if _]}
        raise AssertionError(f"Cerere neașteptată: {url}")

    def rebuild(self):
        self.db.execute("DROP VIEW IF EXISTS shown")
        self.db.execute(
            f"CREATE VIEW shown AS SELECT {', '.join(self.fields)} FROM base WHERE {self.where}"
        )


class PublicViewTest(unittest.TestCase):
    def use(self, server):
        self.server = server
        self.addCleanup(server.db.close)
        self.client = ArcGISClient("https://portal.test", KEY, session=server)

    def setUp(self):
        self.use(FakeArcGIS())

    def create(self):
        with contextlib.redirect_stdout(io.StringIO()):
            public_view.create(self.client, "bob", "reports_public", BASE)

    def verify(self):
        return public_view.verify(self.client, "bob", "reports_public", BASE)

    def test_create_then_verify(self):
        public_view.seed(self.client, BASE)
        self.create()
        self.assertEqual(self.verify(), ("v1", f"{VIEW}/0"))
        self.assertEqual(self.server.source, "reports")

    def test_create_is_rerunnable(self):
        public_view.seed(self.client, BASE)
        self.create()
        self.create()
        for operation in ("createService", "addToDefinition"):
            self.assertEqual(self.server.calls.count(operation), 1)

    def test_verify_fails_when_a_setting_was_not_applied(self):
        for setting, message in (("filter", "NOUA sau RESPINSA"), ("fields", "user_id")):
            with self.subTest(setting):
                self.use(FakeArcGIS(ignore=(setting,)))
                public_view.seed(self.client, BASE)
                self.create()
                with self.assertRaisesRegex(ArcGISError, message):
                    self.verify()

    def test_verify_fails_when_filter_cannot_be_proven(self):
        self.create()
        with self.assertRaisesRegex(ArcGISError, "seed"):
            self.verify()

    def test_verify_rejects_editable_view(self):
        public_view.seed(self.client, BASE)
        self.create()
        self.server.capabilities = "Query,Editing"
        with self.assertRaisesRegex(ArcGISError, "capabilitățile(.|\n)*acceptă modificări"):
            self.verify()

    def test_verify_rejects_shared_view(self):
        public_view.seed(self.client, BASE)
        self.create()
        self.server.item["access"] = "public"
        with self.assertRaisesRegex(ArcGISError, "partajat(.|\n)*fără cheie"):
            self.verify()

    def test_seed_replaces_and_clear_keeps_real_reports(self):
        self.server.db.execute("INSERT INTO base VALUES (99, 'GROAPA', 'NOUA', 'reală', 0, '42')")
        public_view.seed(self.client, BASE)
        public_view.seed(self.client, BASE)
        total = self.server.db.execute("SELECT COUNT(*) FROM base").fetchone()[0]
        self.assertEqual(total, len(seed_features()) + 1)
        self.assertEqual(public_view.clear_seed(self.client, BASE), len(seed_features()))
        self.assertEqual(self.server.db.execute("SELECT user_id FROM base").fetchall(), [("42",)])


class SeedDataTest(unittest.TestCase):
    def test_covers_all_codes(self):
        attributes = [feature["attributes"] for feature in seed_features()]
        self.assertEqual({a["category"] for a in attributes}, set(CATEGORIES))
        self.assertEqual({a["status"] for a in attributes}, set(STATUSES))
        self.assertEqual({a["user_id"] for a in attributes}, {SEED_USER_ID})

    def test_user_id_is_not_public(self):
        self.assertNotIn("user_id", PUBLIC_FIELDS)
        self.assertLess(set(PUBLIC_FIELDS), {field["name"] for field in FIELDS})


if __name__ == "__main__":
    unittest.main()
