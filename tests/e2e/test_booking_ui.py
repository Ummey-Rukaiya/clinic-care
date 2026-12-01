"""Selenium end-to-end test of the booking page.

Skipped automatically when selenium or a Chrome driver is not available, so the
rest of the suite still runs. In GitHub Actions Chrome is preinstalled.
"""
import threading
from datetime import datetime

import pytest

selenium = pytest.importorskip("selenium")
from selenium import webdriver                                   # noqa: E402
from selenium.webdriver.common.by import By                      # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait          # noqa: E402
from werkzeug.serving import make_server                         # noqa: E402

from app import create_app                                       # noqa: E402


@pytest.fixture(scope="module")
def live_server():
    app = create_app(":memory:", clock=lambda: datetime(2026, 12, 1, 8, 0))
    c = app.test_client()
    c.post("/api/doctors", json={"name": "Farhana", "specialty": "Cardiology", "fee": 800})
    server = make_server("127.0.0.1", 5055, app)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield "http://127.0.0.1:5055"
    server.shutdown()


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"):
        opts.add_argument(arg)
    try:
        d = webdriver.Chrome(options=opts)
    except Exception as exc:                                     # no driver/browser
        pytest.skip(f"Chrome WebDriver unavailable: {exc}")
    yield d
    d.quit()


def _text_of_result(driver):
    WebDriverWait(driver, 5).until(lambda d: d.find_element(By.ID, "result").text != "")
    return driver.find_element(By.ID, "result").text


def test_register_then_book_through_the_page(live_server, driver):
    driver.get(live_server)
    driver.find_element(By.ID, "p-name").send_keys("Rahim Uddin")
    driver.find_element(By.ID, "p-phone").send_keys("01712345678")
    driver.find_element(By.ID, "p-age").send_keys("30")
    driver.find_element(By.ID, "p-email").send_keys("rahim@example.com")
    driver.find_element(By.ID, "p-submit").click()
    assert "Patient registered with ID 1" in _text_of_result(driver)

    driver.execute_script("document.getElementById('result').textContent = ''")
    driver.find_element(By.ID, "b-patient").send_keys("1")
    driver.find_element(By.ID, "b-doctor").send_keys("1")
    driver.execute_script(
        "document.getElementById('b-start').value = arguments[0]", "2026-12-02T10:00")
    driver.find_element(By.ID, "b-submit").click()
    assert "Appointment booked" in _text_of_result(driver)


def test_swagger_docs_link_is_present(live_server, driver):
    driver.get(live_server)
    assert driver.find_element(By.LINK_TEXT, "API documentation (Swagger UI)")
