"""Prepare an existing player's browser before replacing their progress in a UI test."""


def clear_fixture_database(page, game_url):
    # Only after leaving the test game. A new localStorage fixture has no serial yet
    # and must not compete with the newer IndexedDB record of the initial visit.
    key = "dev:moonlight-inn-v1" if game_url.endswith("/dev/") else "moonlight-inn-v1"
    page.evaluate("""key => new Promise((resolve,reject)=>{
      const req=indexedDB.deleteDatabase(key + ':records');
      req.onsuccess=()=>resolve();
      req.onerror=req.onblocked=()=>reject(Error('Fixture database still open'));
    })""", key)


def open_fixture_storage(page, game_url):
    page.goto(game_url)
    page.locator("#tabs button").first.wait_for(state="attached")
    # The edition is installed. Leave the game so it cannot autosave over the fixture.
    page.goto(game_url + "manifest.webmanifest")
    clear_fixture_database(page, game_url)


def advance_until_visible(page, locator, timeout_ms=30000):
    """Advance a paused game clock until a walking scene reaches its destination."""
    for _ in range(timeout_ms // 250):
        if locator.is_visible():
            return
        page.clock.run_for(250)
    assert locator.is_visible(), f"Timed out waiting for {locator}"


def open_settings_page(root, name):
    """Pick a page of the settings window. The public edition has one long list until its next release."""
    tab = root.locator(f"#settings-tab-{name}")
    if tab.count():
        tab.click()
