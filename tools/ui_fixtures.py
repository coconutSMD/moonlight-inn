"""Prepare an existing player's browser before replacing their progress in a UI test."""


def open_fixture_storage(page, game_url):
    page.goto(game_url)
    page.locator("#tabs button").first.wait_for(state="attached")
    # The edition is installed. Leave the game so it cannot autosave over the fixture.
    page.goto(game_url + "manifest.webmanifest")
