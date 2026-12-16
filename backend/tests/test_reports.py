import pytest
import requests

GLOBAL_ID = "efc4bcdc-9bba-418a-9f8e-edcca27cb2d1"
KEY = "cheie-secreta"


def feature(**extra):
    return {
        "attributes": {
            "GlobalID": "{" + GLOBAL_ID.upper() + "}",
            "category": "GROAPA",
            "status": "VALIDATA",
            "description": "Groapă adâncă.",
            "created_at": 1793613600000,
            **extra,
        },
        "geometry": {"x": 26.0496, "y": 44.4386},
    }


@pytest.fixture
def arcgis(app, monkeypatch):
    """Ține locul ArcGIS: răspunde pe rând cu paginile din listă."""
    app.config.update(ARCGIS_VIEW_URL="https://arcgis.test/FeatureServer/0", ARCGIS_API_KEY=KEY)
    pages, calls = [], []

    class Response:
        def __init__(self, body):
            self.body = body

        def raise_for_status(self):
            pass

        def json(self):
            return self.body

    def post(url, data, timeout):
        assert KEY not in url
        calls.append(data)
        page = pages.pop(0)
        if isinstance(page, Exception):
            raise page
        return Response(page)

    monkeypatch.setattr(requests, "post", post)
    return pages, calls


def test_lists_reports_without_login_and_without_user_id(client, arcgis):
    pages, calls = arcgis
    pages.append({"features": [feature(user_id="secret")]})
    res = client.get("/api/reports")
    assert res.status_code == 200
    assert res.get_json() == {
        "reports": [
            {
                "id": GLOBAL_ID,
                "category": "GROAPA",
                "status": "VALIDATA",
                "description": "Groapă adâncă.",
                "created_at": 1793613600000,
                "longitude": 26.0496,
                "latitude": 44.4386,
            }
        ]
    }
    assert "user_id" not in calls[0]["outFields"]


def test_reads_all_pages(client, arcgis):
    pages, calls = arcgis
    pages += [
        {"features": [feature(), feature()], "exceededTransferLimit": True},
        {"features": [feature()]},
    ]
    assert len(client.get("/api/reports").get_json()["reports"]) == 3
    assert [call["resultOffset"] for call in calls] == [0, 2]


@pytest.mark.parametrize(
    "answer",
    [
        {"error": {"code": 498, "message": "Invalid Token"}},
        requests.ConnectionError("fără rețea"),
    ],
)
def test_arcgis_failure(client, arcgis, answer):
    arcgis[0].append(answer)
    res = client.get("/api/reports")
    assert res.status_code == 502
    assert KEY not in res.get_data(as_text=True)


def test_missing_configuration(client):
    assert client.get("/api/reports").status_code == 503
