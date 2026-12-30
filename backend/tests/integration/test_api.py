"""Celá cesta přes HTTP: od založení produktu po odeslání objednávky."""


def create(client, path, body):
    response = client.post(f"/api{path}", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_whole_story_over_http(client):
    category = create(client, "/categories", {"name": "Pro batolata"})
    product = create(
        client,
        "/products",
        {
            "code": "KAC-01",
            "name": "Káča",
            "purchase_price": "60",
            "sale_price": "149.00",
            "min_stock": 5,
            "category_ids": [category["id"]],
        },
    )["product"]
    hradec, garage = client.get("/api/warehouses").json()
    receipt = {
        "warehouse_id": garage["id"],
        "lines": [{"product_id": product["id"], "quantity": 6}],
    }
    assert client.post("/api/stock/receipts", json=receipt).status_code == 204
    customer = create(client, "/customers", {"name": "Eva Nová", "email": "eva@example.com"})

    order_body = {
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 7}],
    }
    refused = client.post("/api/orders", json=order_body)
    assert refused.status_code == 409
    assert refused.json() == {
        "message": "Na objednávku není dost zboží.",
        "shortages": [
            {"product_id": product["id"], "product_name": "Káča", "requested": 7, "available": 6}
        ],
    }

    order_body["items"][0]["quantity"] = 2
    order = create(client, "/orders", order_body)
    assert (order["status"], order["total"]) == ("new", "298.00")
    url = f"/api/orders/{order['id']}"
    assert client.post(f"{url}/pay").json()["status"] == "paid"
    plan = client.get(f"{url}/picking-plan").json()
    assert plan["is_split"] is False
    assert [(row["warehouse_id"], row["suggested"]) for row in plan["rows"]] == [
        (hradec["id"], 0),
        (garage["id"], 2),
    ]
    assert client.post(f"{url}/ship", json={}).json()["status"] == "shipped"

    movements = client.get("/api/stock/movements", params={"order_id": order["id"]}).json()
    assert movements["total"] == 1
    assert movements["items"][0]["warehouse"]["code"] == "GARAZ"
    [reorder] = client.get("/api/products/to-reorder").json()
    assert (reorder["available"], reorder["status"]) == (4, "low")


def test_customer_and_movements_have_no_delete_endpoint(client, customer_id):
    assert client.delete(f"/api/customers/{customer_id}").status_code == 405
    assert client.delete("/api/stock/movements/1").status_code in (404, 405)


def test_errors_are_readable(client):
    assert client.get("/api/products/999").json()["message"] == "Produkt neexistuje."
    invalid = client.post("/api/customers", json={"name": "", "email": "nesmysl"})
    assert invalid.status_code == 422
    assert invalid.json()["message"] == "Neplatné údaje v polích: email, name."
    assert client.get("/api/orders/99999999999").status_code == 422
