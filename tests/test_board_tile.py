"""The in-theaters board tile: its declaration passes the SDK's check, and tile_data builds a list
tile from Rotten Tomatoes' in-theaters page."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from jarvis_command_sdk.board_tiles import tile_data_to_dict

_PATH = Path(__file__).resolve().parents[1] / "commands" / "rotten_tomatoes" / "command.py"
_spec = importlib.util.spec_from_file_location("rt_command", _PATH)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def _item(slug: str, score: str, title: str) -> str:
    # Trimmed from the real page (2026-12): one movie's caption link.
    return f"""
      <a class="js-tile-link" data-ems-id="x" data-qa="discovery-media-list-item-caption"
        data-track="scores" href="/m/{slug}" slot="meta-data">
        <score-pairs-deprecated>
          <score-icon-critics slot="criticsScoreIcon" certified="false" size="1" sentiment="negative"></score-icon-critics>
          <rt-text slot="criticsScore" context="label" size="1"> {score}</rt-text>
          <rt-text slot="audienceScore" context="label" size="1"> </rt-text>
        </score-pairs-deprecated>
        <rt-text size="0.875" data-qa="discovery-media-list-item-title">
          {title}
        </rt-text>
      </a>"""


PAGE = "<html>" + _item("avengers_doomsday", "44%", "Avengers: Doomsday") + _item("cats_and_dogs", "", "Cats &amp; Dogs") + "</html>"


@pytest.fixture
def cmd():
    return mod.RottenTomatoesCommand()


def test_the_declaration_passes_the_sdk_check(cmd):
    tiles = cmd.get_board_tiles()
    assert list(tiles) == ["in_theaters"]
    assert tiles["in_theaters"].shape == "list" and tiles["in_theaters"].refresh_seconds == 21600


def test_the_tile_has_a_preview_for_the_store(cmd):
    preview = cmd.get_tile_preview(cmd.get_board_tiles()["in_theaters"])
    assert preview["rows"][0] == {"title": "The Lantern Keeper", "subtitle": "94% Tomatometer", "icon": "movie-open"}


def test_browse_in_theaters_parses_the_page():
    with patch.object(mod, "_fetch", return_value=PAGE):
        assert mod.browse_in_theaters() == [
            {"title": "Avengers: Doomsday", "tomatometer": 44, "url": "https://www.rottentomatoes.com/m/avengers_doomsday"},
            {"title": "Cats & Dogs", "tomatometer": None, "url": "https://www.rottentomatoes.com/m/cats_and_dogs"},
        ]


def test_tile_data_lists_movies_with_their_score(cmd):
    with patch.object(mod, "_fetch", return_value=PAGE):
        tile = cmd.tile_data("in_theaters", {}, MagicMock())
    d = tile_data_to_dict(cmd.get_board_tiles()["in_theaters"], tile, cmd.command_name, set())
    assert d["rows"] == [
        {"title": "Avengers: Doomsday", "subtitle": "44% Tomatometer", "icon": "movie-open"},
        {"title": "Cats & Dogs", "subtitle": "No Tomatometer yet", "icon": "movie-open"},
    ]


def test_a_page_without_movies_is_the_tiles_error(cmd):
    with patch.object(mod, "_fetch", return_value="<html></html>"):
        with pytest.raises(ValueError, match="No movies"):
            cmd.tile_data("in_theaters", {}, MagicMock())


def test_an_unreachable_site_raises(cmd):
    with patch.object(mod, "_fetch", side_effect=mod.httpx.ConnectError("offline")):
        with pytest.raises(mod.httpx.ConnectError):
            cmd.tile_data("in_theaters", {}, MagicMock())
