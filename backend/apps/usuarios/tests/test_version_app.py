def test_la_version_minima_es_publica_y_sale_del_setting(api, settings):
    settings.APP_VERSION_MINIMA = "0.9.0"
    r = api.get("/api/app/version/")
    assert r.status_code == 200
    assert r.json() == {"version_minima": "0.9.0"}
