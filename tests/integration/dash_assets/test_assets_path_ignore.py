from dash import Dash, html


def test_api001_assets_path_ignore(dash_duo):
    app = Dash(
        __name__,
        assets_folder="test_assets_path_ignore_assets",
        assets_path_ignore=["should_be_ignored"],
    )
    app.index_string = """<!DOCTYPE html>
    <html>
        <head>
            {%metas%}
            <title>{%title%}</title>
            {%css%}
        </head>
        <body>
            <div id="normal-test-target"></div>
            <div id="ignored-test-target"></div>
            {%app_entry%}
            <footer>
                {%config%}
                {%scripts%}
                {%renderer%}
            </footer>
        </body>
    </html>"""

    app.layout = html.Div()

    dash_duo.start_server(app)

    assert (
        dash_duo.find_element("#normal-test-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )

    assert (
        dash_duo.find_element("#ignored-test-target").value_of_css_property(
            "background-color"
        )
        != "rgba(255, 0, 0, 1)"
    )

    normal_target_content = dash_duo.find_element("#normal-test-target").text
    ignored_target_content = dash_duo.find_element("#ignored-test-target").text

    assert normal_target_content == "loaded"
    assert ignored_target_content != "loaded"


def test_api002_assets_path_ignore_multi_segment(dash_duo):
    """assets_path_ignore=["vendor/legacy"] should ignore vendor/legacy/ but not vendor/active/."""
    app = Dash(
        __name__,
        assets_folder="test_assets_path_ignore_assets",
        assets_path_ignore=["vendor/legacy"],
    )
    app.index_string = """<!DOCTYPE html>
    <html>
        <head>
            {%metas%}
            <title>{%title%}</title>
            {%css%}
        </head>
        <body>
            <div id="normal-test-target"></div>
            <div id="vendor-legacy-target"></div>
            <div id="vendor-active-target"></div>
            {%app_entry%}
            <footer>
                {%config%}
                {%scripts%}
                {%renderer%}
            </footer>
        </body>
    </html>"""

    app.layout = html.Div()

    dash_duo.start_server(app)

    # normal_files/ should be loaded
    assert (
        dash_duo.find_element("#normal-test-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )

    # vendor/legacy/ should be ignored
    assert (
        dash_duo.find_element("#vendor-legacy-target").value_of_css_property(
            "background-color"
        )
        != "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#vendor-legacy-target").text != "loaded"

    # vendor/active/ should be loaded
    assert (
        dash_duo.find_element("#vendor-active-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#vendor-active-target").text == "loaded"


def test_api003_assets_path_ignore_single_segment_nested(dash_duo):
    """assets_path_ignore=["legacy"] should still match a nested directory named legacy."""
    app = Dash(
        __name__,
        assets_folder="test_assets_path_ignore_assets",
        assets_path_ignore=["legacy"],
    )
    app.index_string = """<!DOCTYPE html>
    <html>
        <head>
            {%metas%}
            <title>{%title%}</title>
            {%css%}
        </head>
        <body>
            <div id="normal-test-target"></div>
            <div id="vendor-legacy-target"></div>
            <div id="vendor-active-target"></div>
            {%app_entry%}
            <footer>
                {%config%}
                {%scripts%}
                {%renderer%}
            </footer>
        </body>
    </html>"""

    app.layout = html.Div()

    dash_duo.start_server(app)

    # normal_files/ should be loaded
    assert (
        dash_duo.find_element("#normal-test-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )

    # vendor/legacy/ should be ignored (single-segment "legacy" matches in nested path)
    assert (
        dash_duo.find_element("#vendor-legacy-target").value_of_css_property(
            "background-color"
        )
        != "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#vendor-legacy-target").text != "loaded"

    # vendor/active/ should be loaded
    assert (
        dash_duo.find_element("#vendor-active-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#vendor-active-target").text == "loaded"
