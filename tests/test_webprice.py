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


def test_crawl_row_rules():
    from fitlokal.crawl import row_from_product, price_idr, infer_colors
    ok = {"@type": "Product", "name": "Kemeja Oxford Black", "offers": {"price": "259000", "priceCurrency": "IDR",
          "availability": "https://schema.org/InStock"}}
    r = row_from_product(ok, "https://x.id/p/1", "X", "2026-12-19")
    assert r["price"] == 259000 and r["category"] == "atasan" and r["colors"] == ["hitam"]
    usd = {"@type": "Product", "name": "Kaos", "offers": {"price": "10", "priceCurrency": "USD"}}
    assert row_from_product(usd, "u", "X") is None  # bukan rupiah -> dilewati
    sold = dict(ok, offers={"price": "100000", "priceCurrency": "IDR", "availability": "https://schema.org/OutOfStock"})
    assert row_from_product(sold, "u", "X") is None
    assert price_idr({"offers": {"price": "0", "priceCurrency": "IDR"}})[0] is None
    assert row_from_product({"@type": "Product", "name": "Gift Card", "offers": {"price": "5000", "priceCurrency": "IDR"}}, "u", "X") is None


def test_category_edge_cases_and_filters():
    from fitlokal.crawl import row_from_product
    assert guess_category("Bodypack Nowise T-Shirt Short Sleeves") == "atasan"
    assert guess_category("Option Short Pant") == "bawahan"
    assert guess_category("Sneakers Ace Loafers") == "alas kaki"
    assert guess_category("Tas Selempang") == "aksesori"
    off = {"price": "199000", "priceCurrency": "IDR"}
    assert row_from_product({"@type": "Product", "name": "WALK! WOMEN&apos;S JOGGER", "offers": off}, "u", "X") is None
    r = row_from_product({"@type": "Product", "name": "MEN&apos;S TEE", "offers": off}, "u", "X")
    assert r and r["name"] == "MEN'S TEE"


def test_sizes_from_html():
    from fitlokal.crawl import sizes_from_html
    eiger = ('{"attributes":{"sku":"1","size":"S","sizeSlug":"S","price":{"x":1},"stock":0}},'
             '{"attributes":{"sku":"2","size":"XL","sizeSlug":"XL","price":{"x":1},"stock":5}}')
    assert sizes_from_html(eiger, "Eiger") == ["XL"]
    bp = ('"availableForSale":true,"id":"a","selectedOptions":[{"name":"Color","value":"Black"},{"name":"Size","value":"2XL"}]'
          '"availableForSale":false,"id":"b","selectedOptions":[{"name":"Color","value":"Black"},{"name":"Size","value":"S"}]')
    assert sizes_from_html(bp, "Bodypack") == ["XXL"]
    assert sizes_from_html('<button data-tryon-size="L"></button><button data-tryon-size="XL"></button>', "KASUAL") == ["L", "XL"]
    assert sizes_from_html("<html>", "Brodo") == []
