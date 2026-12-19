from fitlokal.webprice import guess_category, parse_jsonld_price, parse_shopify_products


def test_jsonld_price_variants():
    h = '<script type="application/ld+json">{"@type":"Product","offers":{"@type":"Offer","price":"199000.00"}}</script>'
    assert parse_jsonld_price(h) == 199000
    g = '<script type="application/ld+json">{"@graph":[{"@type":"Product","offers":[{"price":"250000"},{"price":"230000"}]}]}</script>'
    assert parse_jsonld_price(g) == 230000
    assert parse_jsonld_price("<html>tidak ada</html>") is None
    assert parse_jsonld_price('<script type="application/ld+json">{rusak</script>') is None


def test_shopify_parse():
    payload = {"products": [
        {"title": "Kaos Polos", "handle": "kaos-polos", "product_type": "T-Shirt",
         "options": [{"name": "Size", "position": 1}],
         "variants": [{"price": "159000.00", "available": True, "option1": "XL"},
                      {"price": "159000.00", "available": False, "option1": "S"}]},
        {"title": "Voucher", "handle": "v", "variants": []}]}
    rows = parse_shopify_products(payload, "https://x.id", "X")
    assert len(rows) == 1  # voucher bukan pakaian -> dilewati
    assert rows[0]["price"] == 159000 and rows[0]["sizes"] == ["XL"] and rows[0]["category"] == "atasan"
    assert rows[0]["url"] == "https://x.id/products/kaos-polos"


def test_category_guess():
    assert guess_category("Celana Chino Slim") == "bawahan"
    assert guess_category("Gift Card") is None
