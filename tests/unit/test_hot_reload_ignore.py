import os
from unittest import mock

import pytest

import dash


@pytest.fixture(autouse=True)
def _patch_plotlyjs():
    with mock.patch.object(dash.Dash, "_setup_plotlyjs"):
        yield


def test_asset_is_ignored_by_assets_ignore(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*tmp.*",
    )

    assert app._asset_is_ignored(str(assets / "tmp.css"))
    assert app._asset_is_ignored(str(assets / "draft_tmp_v2.js"))
    assert not app._asset_is_ignored(str(assets / "style.css"))


def test_asset_is_ignored_by_assets_path_ignore(tmp_path):
    assets = tmp_path / "assets"
    drafts = assets / "drafts"
    normal = assets / "normal"
    drafts.mkdir(parents=True)
    normal.mkdir(parents=True)

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_path_ignore=["drafts"],
    )

    assert app._asset_is_ignored(str(drafts / "tmp.css"))
    assert app._asset_is_ignored(str(drafts / "style.js"))
    assert not app._asset_is_ignored(str(normal / "style.css"))
    assert not app._asset_is_ignored(str(assets / "root.css"))


def test_asset_is_ignored_combined(tmp_path):
    assets = tmp_path / "assets"
    drafts = assets / "drafts"
    drafts.mkdir(parents=True)

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*tmp.*",
        assets_path_ignore=["drafts"],
    )

    assert app._asset_is_ignored(str(assets / "tmp.css"))
    assert app._asset_is_ignored(str(drafts / "style.css"))
    assert app._asset_is_ignored(str(drafts / "tmp.css"))
    assert not app._asset_is_ignored(str(assets / "style.css"))


def test_on_assets_change_skips_ignored_file(tmp_path):
    assets = tmp_path / "assets"
    drafts = assets / "drafts"
    drafts.mkdir(parents=True)
    ignored = drafts / "tmp.css"
    ignored.write_text("body{}")

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*tmp.*",
    )

    app._on_assets_change(str(ignored), 1234567890, False)

    assert len(app._hot_reload.changed_assets) == 0
    assert app._hot_reload.hard is False
    assert str(ignored) not in app._assets_files


def test_on_assets_change_skips_path_ignored_file(tmp_path):
    assets = tmp_path / "assets"
    drafts = assets / "drafts"
    drafts.mkdir(parents=True)
    ignored = drafts / "style.css"
    ignored.write_text("body{}")

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_path_ignore=["drafts"],
    )

    app._on_assets_change(str(ignored), 1234567890, False)

    assert len(app._hot_reload.changed_assets) == 0
    assert app._hot_reload.hard is False
    assert str(ignored) not in app._assets_files


def test_on_assets_change_processes_non_ignored_css(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    css_file = assets / "style.css"
    css_file.write_text("body { color: blue; }")

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*ignored.*",
    )

    app._on_assets_change(str(css_file), 1234567890, False)

    assert len(app._hot_reload.changed_assets) == 1
    assert app._hot_reload.changed_assets[0]["is_css"] is True
    assert app._hot_reload.hard is True
    assert str(css_file) in app._assets_files


def test_on_assets_change_delete_registered_resource(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    css_file = assets / "style.css"
    css_file.write_text("body { color: blue; }")

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*ignored.*",
    )

    res = app._add_assets_resource("style.css", str(css_file))
    app.css.append_css(res)

    assert str(css_file) in app._assets_files

    app._on_assets_change(str(css_file), -1, True)

    assert str(css_file) not in app._assets_files


def test_walk_assets_directory_respects_ignore(tmp_path):
    assets = tmp_path / "assets"
    drafts = assets / "drafts"
    drafts.mkdir(parents=True)
    (assets / "style.css").write_text("body{}")
    (assets / "app.js").write_text("//ok")
    (drafts / "tmp.css").write_text("body{}")
    (assets / "tmp_skip.js").write_text("//skip")

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        assets_ignore=".*tmp.*",
        assets_path_ignore=["drafts"],
    )
    app._walk_assets_directory()

    registered = [os.path.basename(f) for f in app._assets_files]
    assert "style.css" in registered
    assert "app.js" in registered
    assert "tmp.css" not in registered
    assert "tmp_skip.js" not in registered
