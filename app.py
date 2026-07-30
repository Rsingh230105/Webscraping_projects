import sys
import logging

from database import create_table, save_products
from scraper import scrape, scrape_product_page

logging.basicConfig(format="%(asctime)s [%(levelname)s] %(message)s", level=logging.INFO)
log = logging.getLogger(__name__)

DEFAULT_QUERY = "laptop"


def main() -> None:
    arg = " ".join(sys.argv[1:]) or DEFAULT_QUERY

    create_table()

    if arg.startswith("http"):
        log.info(f"Mode: single product page")
        products = scrape_product_page(arg)
    else:
        log.info(f"Mode: search query — '{arg}'")
        products = scrape(arg)

    if not products:
        log.warning("No products found. The page structure may have changed.")
        return

    log.info(f"Processing {len(products)} products...")
    inserted, updated = save_products(products)
    log.info(f"Inserted: {inserted}")
    log.info(f"Updated:  {updated}")
    log.info(f"Skipped:  {len(products) - inserted - updated}")
    log.info("Completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted.")
    except Exception as exc:
        log.error(f"Unexpected error: {exc}", exc_info=True)
        sys.exit(1)
