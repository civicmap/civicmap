"""Teste offline: un ArcGIS simulat în memorie, fără rețea și fără cheie."""

import contextlib
import copy
import io
import json
import unittest

import setup_layer
from schema import FIELDS, layer_definition, schema_problems
from setup_layer import ArcGISClient, ArcGISError

KEY = "cheie-secreta"
SERVICE = "https://services.test/org/arcgis/rest/services/reports/FeatureServer"
DENIED = {"error": {"code": 499, "message": "Token Required", "details": []}}


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return copy.deepcopy(self.body)


class FakeArcGIS:
    """Ține locul lui requests.Session."""

    def __init__(self):
        self.item = None
        self.layer = None
        self.features = {}
        self.photos = {}
        self.public = False
        self.fail_on = None
        self.calls = []

    def post(self, url, data, files=None, timeout=None):
        operation = url.rsplit("/", 1)[1]
        self.calls.append(operation)
        if operation == self.fail_on:
            return FakeResponse({"error": {"code": 400, "message": "eșec simulat"}})
        if data.get("token") != KEY and not self.public:
            return FakeResponse(DENIED)
        return FakeResponse(self.answer(url, operation, data, files))

    def answer(self, url, operation, data, files):
        if operation == "self":
            return {"username": "bob"}
        if url.endswith("/content/users/bob"):
            # Serviciul este pe a doua pagină, ca să fie testată și paginarea.
            if data["start"] == 1:
                return {"items": [], "nextStart": 101}
            return {"items": [self.item] if self.item else [], "nextStart": -1}
        if operation == "createService":
            name = json.loads(data["createParameters"])["name"]
            self.item = {"id": "abc", "title": name, "type": "Feature Service",
                         "url": SERVICE, "access": "private"}
            return {"success": True, "serviceurl": SERVICE}
        if operation == "addToDefinition":
            assert "/rest/admin/services/" in url
            self.layer = json.loads(data["addToDefinition"])["layers"][0]
            return {"success": True}
        if url == SERVICE:
            return {"layers": [{"id": 0}] if self.layer else []}
        if url == f"{SERVICE}/0":
            return self.layer
        if operation == "addFeatures":
            self.features[7] = json.loads(data["features"])[0]
            return {"addResults": [{"objectId": 7, "success": True}]}
        if operation == "addAttachment":
            self.photos[7] = files["attachment"]
            return {"addAttachmentResult": {"objectId": 1, "success": True}}
        if operation == "attachments":
            return {"attachmentInfos": [{"id": 1}] if 7 in self.photos else []}
        if operation == "query":
            return {"count": 0, "features": list(self.features.values())}
        if operation == "deleteFeatures":
            del self.features[data["objectIds"]]
            return {"deleteResults": [{"objectId": 7, "success": True}]}
        raise AssertionError(f"Cerere neașteptată: {url}")


class SetupLayerTest(unittest.TestCase):
    def setUp(self):
        self.server = FakeArcGIS()
        self.client = ArcGISClient("https://portal.test/", KEY, session=self.server)

    def create(self):
        with contextlib.redirect_stdout(io.StringIO()):
            setup_layer.create(self.client, "bob", "reports")

    def verify(self):
        return setup_layer.verify(self.client, "bob", "reports")

    def test_create_then_verify(self):
        self.create()
        self.assertEqual(self.verify(), ("abc", f"{SERVICE}/0"))

    def test_create_is_rerunnable(self):
        self.create()
        self.create()
        self.assertEqual(self.server.calls.count("createService"), 1)
        self.assertEqual(self.server.calls.count("addToDefinition"), 1)

    def test_create_resumes_after_interruption(self):
        self.server.fail_on = "addToDefinition"
        with self.assertRaises(ArcGISError):
            self.create()
        self.server.fail_on = None
        self.create()
        self.assertEqual(self.server.calls.count("createService"), 1)
        self.verify()

    def test_verify_rejects_shared_layer(self):
        self.create()
        self.server.item["access"] = "public"
        self.server.public = True
        with self.assertRaisesRegex(ArcGISError, "partajat(.|\n)*fără autentificare"):
            self.verify()

    def test_verify_does_not_treat_other_errors_as_private(self):
        self.create()
        self.server.fail_on = "query"
        with self.assertRaisesRegex(ArcGISError, "eșec simulat"):
            self.verify()

    def test_smoke_test_cleans_up(self):
        self.create()
        setup_layer.smoke_test(self.client, f"{SERVICE}/0")
        self.assertIn(7, self.server.photos)
        self.assertEqual(self.server.features, {})

    def test_smoke_test_cleans_up_after_failure(self):
        self.create()
        self.server.fail_on = "addAttachment"
        with self.assertRaises(ArcGISError):
            setup_layer.smoke_test(self.client, f"{SERVICE}/0")
        self.assertEqual(self.server.features, {})

    def test_errors_do_not_contain_key(self):
        self.server.fail_on = "self"
        with self.assertRaises(ArcGISError) as caught:
            self.client.username()
        self.assertNotIn(KEY, str(caught.exception))


class SchemaTest(unittest.TestCase):
    def test_codes_and_defaults_fit_their_fields(self):
        for field in FIELDS:
            codes = [v["code"] for v in (field["domain"] or {}).get("codedValues", [])]
            self.assertTrue(all(len(code) <= field["length"] for code in codes))
            if field["defaultValue"]:
                self.assertIn(field["defaultValue"], codes)

    def test_reports_differences(self):
        layer = copy.deepcopy(layer_definition())
        self.assertEqual(schema_problems(layer), [])
        layer["hasAttachments"] = False
        layer["capabilities"] = "Query"
        layer["fields"][1]["domain"]["codedValues"].pop()
        layer["fields"][2]["defaultValue"] = None
        layer["fields"][3]["length"] = 10
        layer["fields"].pop()
        self.assertEqual(len(schema_problems(layer)), 6)


if __name__ == "__main__":
    unittest.main()
