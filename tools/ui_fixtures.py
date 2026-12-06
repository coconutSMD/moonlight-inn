"""Prepare an existing player's browser before replacing their progress in a UI test."""


def open_fixture_storage(page, game_url):
    page.goto(game_url)
    page.locator("#tabs button").first.wait_for(state="attached")
    # The edition is installed. Leave the game so it cannot autosave over the fixture.
    page.goto(game_url + "manifest.webmanifest")


def advance_until_visible(page, locator, timeout_ms=30000):
    """Advance a paused game clock until a walking scene reaches its destination."""
    for _ in range(timeout_ms // 250):
        if locator.is_visible():
            return
        page.clock.run_for(250)
    assert locator.is_visible(), f"Timed out waiting for {locator}"
