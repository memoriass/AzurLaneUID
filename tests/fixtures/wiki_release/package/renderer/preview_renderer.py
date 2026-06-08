def render_record_page(
    record,
    entity,
    template="ams_profile",
    screenshot=False,
    asset_url_resolver=None,
):
    assets = record.get("assets") or []
    image_url = ""
    if assets and isinstance(assets[0], dict) and asset_url_resolver:
        image_url = asset_url_resolver(assets[0].get("path", ""))

    return (
        "<html><body data-renderer='fixture-renderer'>"
        f"<h1>{record.get('name')}</h1>"
        f"<p>{entity}</p>"
        f"<img src='{image_url}'>"
        "</body></html>"
    )
