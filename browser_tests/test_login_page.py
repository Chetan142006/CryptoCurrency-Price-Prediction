from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def test_login_page_opens():
    driver = webdriver.Chrome()
    try:
        driver.get("http://localhost:3000")
        heading = WebDriverWait(driver, 15).until(
            EC.visibility_of_element_located(
                (By.XPATH, "//h2[contains(., 'Welcome back')]")
            )
        )
        assert heading.is_displayed()
    finally:
        driver.quit()