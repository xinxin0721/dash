import os
from unittest.mock import patch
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


def test_api002_assets_path_ignore_nested(dash_duo):
    """assets_path_ignore=["vendor/legacy"] should ignore assets/vendor/legacy/
    but keep assets/vendor/keep/."""
    app = Dash(
        __name__,
        assets_folder="test_assets_nested_ignore_assets",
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
            <div id="nested-normal-target"></div>
            <div id="nested-ignored-target"></div>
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

    # vendor/keep/style.css should be loaded
    assert (
        dash_duo.find_element("#nested-normal-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#nested-normal-target").text == "loaded"

    # vendor/legacy/theme.css should NOT be loaded
    assert (
        dash_duo.find_element("#nested-ignored-target").value_of_css_property(
            "background-color"
        )
        != "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#nested-ignored-target").text != "loaded"


def test_api003_assets_path_ignore_backward_compat(dash_duo):
    """assets_path_ignore=["legacy"] (old single-segment usage) should still
    match any directory named 'legacy' regardless of depth."""
    app = Dash(
        __name__,
        assets_folder="test_assets_backward_compat_assets",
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
            <div id="backward-normal-target"></div>
            <div id="backward-ignored-target"></div>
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

    # deep/active/new.css should be loaded
    assert (
        dash_duo.find_element("#backward-normal-target").value_of_css_property(
            "background-color"
        )
        == "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#backward-normal-target").text == "loaded"

    # deep/legacy/old.css should NOT be loaded
    assert (
        dash_duo.find_element("#backward-ignored-target").value_of_css_property(
            "background-color"
        )
        != "rgba(255, 0, 0, 1)"
    )
    assert dash_duo.find_element("#backward-ignored-target").text != "loaded"


def test_api004_assets_path_ignore_windows_sep(tmp_path):
    """Verify that assets_path_ignore with '/' matches correctly even when
    the internal path representation uses OS separators.  This unit test
    does not require a browser — it inspects the collected CSS resources
    directly."""
    assets_dir = tmp_path / "assets"
    # Create a nested structure: vendor/legacy/ + vendor/keep/
    (assets_dir / "vendor" / "legacy").mkdir(parents=True)
    (assets_dir / "vendor" / "keep").mkdir(parents=True)
    (assets_dir / "vendor" / "legacy" / "theme.css").write_text(
        "#x { color: red; }"
    )
    (assets_dir / "vendor" / "keep" / "style.css").write_text(
        "#y { color: blue; }"
    )

    with patch.object(Dash, "_setup_plotlyjs"):
        app = Dash(
            __name__,
            assets_folder=str(assets_dir),
            assets_path_ignore=["vendor/legacy"],
        )

    app._walk_assets_directory()
    css_resources = app.css.get_all_css()
    asset_paths = [r["asset_path"] for r in css_resources]

    # vendor/keep/style.css should be collected
    assert any("keep/style.css" in p for p in asset_paths), (
        f"Expected keep/style.css in {asset_paths}"
    )
    # vendor/legacy/theme.css should NOT be collected
    assert not any("legacy/theme.css" in p for p in asset_paths), (
        f"legacy/theme.css should be ignored, but found in {asset_paths}"
    )


def test_api005_assets_path_ignore_deep_nested(tmp_path):
    """assets_path_ignore=['a/b/c'] should ignore only the deeply nested
    directory, leaving sibling branches intact."""
    assets_dir = tmp_path / "assets"
    (assets_dir / "a" / "b" / "c").mkdir(parents=True)
    (assets_dir / "a" / "b" / "d").mkdir(parents=True)
    (assets_dir / "a" / "b" / "c" / "deep.css").write_text("#c { color: red; }")
    (assets_dir / "a" / "b" / "d" / "sibling.css").write_text(
        "#d { color: blue; }"
    )
    (assets_dir / "a" / "top.css").write_text("#t { color: green; }")

    with patch.object(Dash, "_setup_plotlyjs"):
        app = Dash(
            __name__,
            assets_folder=str(assets_dir),
            assets_path_ignore=["a/b/c"],
        )

    app._walk_assets_directory()
    css_resources = app.css.get_all_css()
    asset_paths = [r["asset_path"] for r in css_resources]

    # a/b/d/sibling.css and a/top.css should be collected
    assert any("b/d/sibling.css" in p for p in asset_paths), (
        f"Expected b/d/sibling.css in {asset_paths}"
    )
    assert any("top.css" in p for p in asset_paths), (
        f"Expected top.css in {asset_paths}"
    )
    # a/b/c/deep.css should NOT be collected
    assert not any("c/deep.css" in p for p in asset_paths), (
        f"c/deep.css should be ignored, but found in {asset_paths}"
    )
