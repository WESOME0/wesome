from .conftest import CLIENT, OWNER


def test_contacts_default_and_owner_edit(client):
    c = client.get("/api/contacts", headers=CLIENT).json()
    assert c["instagram"] == "https://www.instagram.com/yildiz_chemicals/"
    assert c["phones"] == []

    data = {
        "phones": [{"label": "Отдел продаж", "number": "+998 90 123 45 67"}],
        "instagram": "@yildiz_chemicals",
        "telegram": "@yildiz_news",
        "about": {"ru": "Текстильные красители"},
    }
    assert client.put("/api/admin/contacts", json=data, headers=CLIENT).status_code == 403
    r = client.put("/api/admin/contacts", json=data, headers=OWNER)
    assert r.status_code == 200
    assert r.json()["instagram"] == "https://www.instagram.com/yildiz_chemicals/"
    assert r.json()["telegram"] == "https://t.me/yildiz_news"
    assert r.json()["about"] == {"uz": "", "ru": "Текстильные красители", "tr": ""}

    c = client.get("/api/contacts", headers=CLIENT).json()
    assert c["phones"][0]["number"] == "+998 90 123 45 67"
