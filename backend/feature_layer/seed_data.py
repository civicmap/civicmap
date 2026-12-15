"""Raportări inventate din București, pentru hartă și pentru verificarea view-ului (T28)."""

from datetime import datetime, timezone

SEED_USER_ID = "test-t28"  # după el se șterg datele de test

# categorie, status, descriere, longitudine, latitudine, ziua din noiembrie 2026
_REPORTS = [
    ("GROAPA", "VALIDATA", "Groapă adâncă pe banda din dreapta.", 26.0496, 44.4386, 2),
    ("GROAPA", "IN_LUCRU", "Asfalt surpat lângă gura de canal.", 26.1262, 44.4479, 4),
    ("GROAPA", "REZOLVATA", "Groapă în dreptul trecerii de pietoni.", 26.0832, 44.4107, 5),
    ("GROAPA", "NOUA", "Mai multe gropi una după alta.", 26.1541, 44.4213, 24),
    ("ILUMINAT", "VALIDATA", "Stâlp de iluminat stins de o săptămână.", 26.1003, 44.4561, 7),
    ("ILUMINAT", "IN_LUCRU", "Trei stâlpi de iluminat nu funcționează.", 26.0864, 44.4355, 8),
    ("ILUMINAT", "RESPINSA", "Lumina este prea puternică.", 26.0651, 44.4268, 9),
    ("TROTUAR", "VALIDATA", "Bordură ruptă la colțul străzii.", 26.1147, 44.4332, 11),
    ("TROTUAR", "REZOLVATA", "Dale lipsă pe trotuar.", 26.1025, 44.4268, 12),
    ("TROTUAR", "NOUA", "Trotuar ridicat de rădăcinile unui copac.", 26.0718, 44.4497, 25),
    ("DESEURI", "VALIDATA", "Saci de gunoi abandonați lângă parc.", 26.1205, 44.4145, 14),
    ("DESEURI", "IN_LUCRU", "Moloz lăsat pe spațiul verde.", 26.0387, 44.4189, 15),
    ("DESEURI", "RESPINSA", "Raportare fără legătură cu locația.", 26.1389, 44.4398, 16),
    ("ALTELE", "IN_LUCRU", "Indicator rutier căzut.", 26.0789, 44.4521, 18),
    ("ALTELE", "REZOLVATA", "Bancă ruptă în stația de autobuz.", 26.0954, 44.4196, 19),
]


def seed_features():
    return [
        {
            "geometry": {"x": longitude, "y": latitude, "spatialReference": {"wkid": 4326}},
            "attributes": {
                "category": category,
                "status": status,
                "description": f"[TEST] {description}",
                "created_at": int(datetime(2026, 11, day, 10, tzinfo=timezone.utc).timestamp() * 1000),
                "user_id": SEED_USER_ID,
            },
        }
        for category, status, description, longitude, latitude, day in _REPORTS
    ]
