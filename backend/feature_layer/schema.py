"""Schema stratului de bază cu raportări (T27).

Codurile și numele câmpurilor sunt contractul cu frontend-ul
(`frontend/src/app/core/report.model.ts`) și cu backend-ul. Orice schimbare
de aici trebuie făcută și acolo.
"""

STATUSES = {
    "NOUA": "Nouă",
    "VALIDATA": "Validată",
    "RESPINSA": "Respinsă",
    "IN_LUCRU": "În lucru",
    "REZOLVATA": "Rezolvată",
}

CATEGORIES = {
    "GROAPA": "Groapă în asfalt",
    "ILUMINAT": "Iluminat public defect",
    "TROTUAR": "Trotuar deteriorat",
    "DESEURI": "Acumulare de deșeuri",
    "ALTELE": "Altele",
}

DEFAULT_STATUS = "NOUA"
# Ce expune view-ul citit de hartă, prin backend (T28). `user_id` nu trebuie să apară aici.
PUBLIC_STATUSES = ("VALIDATA", "IN_LUCRU", "REZOLVATA")
PUBLIC_FIELDS = ("OBJECTID", "category", "status", "description", "created_at")
CAPABILITIES = "Create,Delete,Query,Update,Editing"

WEB_MERCATOR = {"wkid": 102100, "latestWkid": 3857}
# București și împrejurimi, doar ca zonă afișată inițial.
INITIAL_EXTENT = {
    "xmin": 2880000,
    "ymin": 5520000,
    "xmax": 2932000,
    "ymax": 5558000,
    "spatialReference": WEB_MERCATOR,
}


def _domain(name, values):
    return {
        "type": "codedValue",
        "name": name,
        "codedValues": [{"name": label, "code": code} for code, label in values.items()],
    }


def _field(name, alias, field_type="esriFieldTypeString", **extra):
    return {
        "name": name,
        "alias": alias,
        "type": field_type,
        "nullable": False,
        "editable": True,
        "domain": None,
        "defaultValue": None,
        **extra,
    }


FIELDS = [
    _field("OBJECTID", "OBJECTID", "esriFieldTypeOID", editable=False),
    _field("category", "Categorie", length=20, domain=_domain("report_category", CATEGORIES)),
    _field(
        "status",
        "Status",
        length=20,
        domain=_domain("report_status", STATUSES),
        defaultValue=DEFAULT_STATUS,
    ),
    _field("description", "Descriere", length=1000),
    _field("created_at", "Data raportării", "esriFieldTypeDate"),
    # Id-ul din PostgreSQL, ca text: încape și un întreg, și un UUID.
    # Câmp privat: nu trebuie expus în view-ul public (T28).
    _field("user_id", "Id utilizator", length=36),
]


def service_definition(name):
    """Valoarea parametrului `createParameters` pentru createService."""
    return {
        "name": name,
        "serviceDescription": "Raportări CivicMAP (strat de bază privat)",
        "hasStaticData": False,
        "maxRecordCount": 1000,
        "supportedQueryFormats": "JSON",
        "capabilities": CAPABILITIES,
        "spatialReference": WEB_MERCATOR,
        "initialExtent": INITIAL_EXTENT,
        "allowGeometryUpdates": True,
        "units": "esriMeters",
        "xssPreventionInfo": {
            "xssPreventionEnabled": True,
            "xssPreventionRule": "InputOnly",
            "xssInputRule": "rejectInvalid",
        },
    }


def layer_definition():
    """Stratul de puncte trimis la addToDefinition."""
    return {
        "id": 0,
        "name": "Raportari",
        "type": "Feature Layer",
        "geometryType": "esriGeometryPoint",
        "objectIdField": "OBJECTID",
        "displayField": "category",
        "hasAttachments": True,  # fotografia raportării
        "allowGeometryUpdates": True,
        "capabilities": CAPABILITIES,
        "extent": INITIAL_EXTENT,
        "fields": FIELDS,
        # Simbol provizoriu; simbolurile pe status se fac în frontend (T18).
        "drawingInfo": {
            "renderer": {
                "type": "simple",
                "symbol": {
                    "type": "esriSMS",
                    "style": "esriSMSCircle",
                    "color": [211, 47, 47, 255],
                    "size": 9,
                    "outline": {"color": [255, 255, 255, 255], "width": 1},
                },
            }
        },
    }


def schema_problems(layer):
    """Compară stratul citit din ArcGIS cu schema; întoarce lista de diferențe."""
    problems = []
    if layer.get("geometryType") != "esriGeometryPoint":
        problems.append(f"geometryType este {layer.get('geometryType')}, nu esriGeometryPoint")
    if layer.get("hasAttachments") is not True:
        problems.append("atașamentele nu sunt activate")

    actual_capabilities = {c.strip() for c in layer.get("capabilities", "").split(",")}
    missing = set(CAPABILITIES.split(",")) - actual_capabilities
    if missing:
        problems.append(f"lipsesc capabilitățile: {', '.join(sorted(missing))}")

    actual_fields = {field["name"]: field for field in layer.get("fields", [])}
    for expected in FIELDS:
        name = expected["name"]
        actual = actual_fields.get(name)
        if actual is None:
            problems.append(f"lipsește câmpul {name}")
            continue
        for key in ("type", "length", "nullable"):
            if key in expected and actual.get(key) != expected[key]:
                problems.append(f"{name}.{key} este {actual.get(key)!r}, nu {expected[key]!r}")
        if _coded_values(actual) != _coded_values(expected):
            problems.append(f"domeniul câmpului {name} diferă de schemă")
        if expected["defaultValue"] and actual.get("defaultValue") != expected["defaultValue"]:
            problems.append(f"{name} nu are valoarea implicită {expected['defaultValue']}")
    return problems


def _coded_values(field):
    domain = field.get("domain") or {}
    return {value["code"]: value["name"] for value in domain.get("codedValues", [])}
