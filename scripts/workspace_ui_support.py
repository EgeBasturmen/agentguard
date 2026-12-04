"""Visible navigation helpers for isolated browser acceptance tests."""


def view(page, name):
    from playwright.sync_api import expect
    expect(page.locator('body')).to_have_attribute('data-authenticated', 'true')
    link = page.locator('[data-workspace="' + name + '"]')
    if not link.is_visible():
        page.locator('#workspace-menu').click()
    link.click()


def connection(page):
    view(page, 'agents')
    if not page.locator('#connect').is_visible():
        page.locator('#agent-connection-editor > summary').click()


def authoring(page):
    view(page, 'scenarios')
    if not page.locator('#generate').is_visible():
        page.locator('#scenario-create').click()


def comparison(page):
    view(page, 'regression')
    if not page.locator('#compare').is_visible():
        page.locator('details:has(> #compare) > summary').click()
    page.locator('#comparison-disclosure').check()


def access(page):
    if not page.locator('#token').is_visible():
        page.locator('#access-switch').click()
