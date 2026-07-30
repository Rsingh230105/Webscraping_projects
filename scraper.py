import time
import logging

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(format="%(asctime)s [%(levelname)s] %(message)s", level=logging.INFO)
log = logging.getLogger(__name__)

FLIPKART_SEARCH_URL = "https://www.flipkart.com/search?q={query}"

# Search results — confirmed live selectors + fallbacks
_NAME_SELECTORS  = ["div.RG5Slk", "div.KzDlHZ", "a.wjcEIp"]
_PRICE_SELECTORS = ["div.hZ3P6w", "div.Nx9bqj", "div._30jeq3"]
_LINK_SELECTOR   = "a.k7wcnx"

# Product detail page selectors
_PDP_NAME_SELECTORS  = ["span.VU-ZEz", "h1.yhB1nd", "span[class*='title']", "h1"]
_PDP_PRICE_SELECTORS = ["div.Nx9bqj", "div.CEmiEU > div.Nx9bqj", "div[class*='price']"]


def build_driver() -> webdriver.Chrome:
    log.info("Starting Chrome browser...")
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })
    log.info("Browser started.")
    return driver


def _dismiss_login_popup(driver: webdriver.Chrome) -> None:
    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "button._2KpZ6l._2doB4z, button[class*='_2doB4z']")
            )
        )
        btn.click()
        log.info("Login popup dismissed.")
    except (TimeoutException, NoSuchElementException):
        pass


def _scroll_to_load(driver: webdriver.Chrome) -> None:
    """Scroll down so lazy-loaded product cards render."""
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
    time.sleep(1)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(1)


def _first_match(tag: BeautifulSoup, selectors: list[str]) -> str | None:
    for selector in selectors:
        match = tag.select_one(selector)
        if match:
            return match.get_text(strip=True)
    return None


def parse_products(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select("div[data-id]")
    log.info(f"Product cards found in HTML: {len(cards)}")

    products = []
    for card in cards:
        name     = _first_match(card, _NAME_SELECTORS)
        price    = _first_match(card, _PRICE_SELECTORS)
        link_tag = card.select_one(_LINK_SELECTOR) or card.select_one("a[href]")

        if not (name and price and link_tag):
            continue

        href = link_tag["href"]
        link = f"https://www.flipkart.com{href}" if href.startswith("/") else href
        log.info(f"  Scraped: {name[:50]} | {price}")
        products.append({"name": name, "price": price, "link": link})

    return products


def parse_product_page(html: str, url: str) -> list[dict]:
    soup  = BeautifulSoup(html, "lxml")
    name  = _first_match(soup, _PDP_NAME_SELECTORS)
    price = _first_match(soup, _PDP_PRICE_SELECTORS)

    if not (name and price):
        log.warning("Could not extract name or price from product page.")
        return []

    log.info(f"  Scraped: {name[:50]} | {price}")
    return [{"name": name, "price": price, "link": url}]


def scrape_product_page(url: str) -> list[dict]:
    driver = build_driver()
    try:
        log.info(f"Opening product page: {url}")
        driver.get(url)
        _dismiss_login_popup(driver)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "span.VU-ZEz, h1.yhB1nd, h1")
                )
            )
            log.info("Product page loaded.")
        except TimeoutException:
            log.error("Timed out waiting for product page.")
            return []
        return parse_product_page(driver.page_source, url)
    finally:
        driver.quit()


def scrape(query: str) -> list[dict]:
    url    = FLIPKART_SEARCH_URL.format(query=query.replace(" ", "+"))
    driver = build_driver()

    try:
        log.info(f"Opening Flipkart search: {url}")
        driver.get(url)
        _dismiss_login_popup(driver)
        _scroll_to_load(driver)

        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div[data-id]"))
            )
            log.info("Search results page loaded successfully.")
        except TimeoutException:
            log.error("Timed out waiting for product cards. Page may have changed.")
            return []

        return parse_products(driver.page_source)
    finally:
        driver.quit()
