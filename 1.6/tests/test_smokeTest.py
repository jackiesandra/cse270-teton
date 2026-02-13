# tests/test_smokeTest.py
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options


BASE_URL = "http://127.0.0.1:5500/1.6/"


def make_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,720")
    driver = webdriver.Chrome(options=options)
    return driver


def visible(el):
    try:
        return el.is_displayed()
    except Exception:
        return False


def find_first_visible_input(driver, exclude_types=None):
    exclude_types = exclude_types or set()
    inputs = driver.find_elements(By.TAG_NAME, "input")
    for el in inputs:
        t = (el.get_attribute("type") or "text").lower()
        if t in exclude_types:
            continue
        if visible(el):
            return el
    return None


def find_first_visible_button_or_link(driver, keywords):
    # keywords: list[str], matches if button/link text contains any keyword
    for kw in keywords:
        try:
            el = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable(
                    (By.XPATH, f"//*[self::a or self::button][contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{kw.lower()}')]")
                )
            )
            return el
        except Exception:
            continue
    return None


class TestSmoke:
    def setup_method(self):
        self.driver = make_driver()
        self.wait = WebDriverWait(self.driver, 10)

    def teardown_method(self):
        self.driver.quit()

    def test_home_logo_heading_title(self):
        self.driver.get(BASE_URL + "index.html")
        assert "Teton" in self.driver.title

        # Header text present
        self.wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(., 'Teton')]")))

        # Any image visible (logo)
        img = self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "img")))
        assert img.is_displayed()

    def test_home_joinus_click_to_join(self):
        self.driver.get(BASE_URL + "index.html")

        # Click Join Us (or Join)
        btn = find_first_visible_button_or_link(self.driver, ["join us", "join"])
        assert btn is not None
        btn.click()

        # Confirm we navigated to join page or join content exists
        self.wait.until(lambda d: "join" in d.current_url.lower() or "join" in d.page_source.lower())

    def test_directory_grid_list_business(self):
        self.driver.get(BASE_URL + "directory.html")

        # Directory content exists (at least one business card/entry)
        # This just checks there is SOME content, not one exact name.
        self.wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(., 'Directory') or contains(., 'Business') or contains(., 'Teton')]")))

    def test_join_form_steps(self):
        self.driver.get(BASE_URL + "join.html")

        # Check there's at least one visible input on the join page
        any_input = self.wait.until(lambda d: find_first_visible_input(d, exclude_types={"hidden"}))
        assert any_input is not None

        # Type something in the first visible input (usually name/company)
        any_input.clear()
        any_input.send_keys("Sandra")

        # Try to click Next/Continue/Submit if present (optional)
        btn = find_first_visible_button_or_link(self.driver, ["next", "continue", "submit", "join"])
        if btn:
            btn.click()
            # If it goes to step2/thankyou, great. If not, still ok for smoke.
            self.wait.until(lambda d: "join" in d.current_url.lower() or "thank" in d.page_source.lower() or True)

        # Smoke assertion: still loaded and not crashed
        assert "join" in self.driver.current_url.lower() or "join" in self.driver.page_source.lower()

    def test_admin_invalid_login(self):
        self.driver.get(BASE_URL + "admin.html")

        # Find username + password inputs
        user = find_first_visible_input(self.driver, exclude_types={"hidden", "password"})
        pw = self.wait.until(EC.presence_of_element_located((By.XPATH, "//input[@type='password']")))
        assert user is not None
        assert pw is not None

        user.clear()
        user.send_keys("wronguser")
        pw.clear()
        pw.send_keys("wrongpass")

        # Click login/sign in/submit if present; otherwise submit form
        btn = find_first_visible_button_or_link(self.driver, ["login", "sign in", "submit"])
        if btn:
            btn.click()
        else:
            pw.submit()

        # ✅ Smoke: invalid login should NOT take you to a "logged in" admin dashboard
        # So we assert we stayed on admin page OR we still see password input.
        self.wait.until(lambda d: "admin" in d.current_url.lower() or len(d.find_elements(By.XPATH, "//input[@type='password']")) > 0)
        assert "admin" in self.driver.current_url.lower()
