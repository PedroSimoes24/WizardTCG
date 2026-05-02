from config import Config
import os
import time
from dotenv import load_dotenv
import re

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "https://www.cardmarket.com/en"
WISHLIST_URL = BASE_URL + "/Magic/Wants"
BASE_SELLER_URL = BASE_URL + "/Magic/Users"



class Agent:
    def __init__(self, config_file):

        load_dotenv()

        self.config = Config(config_file)
        self.username = os.getenv("CM_USER")
        self.password = os.getenv("CM_PASS")

        self.wishlists = {}
        self.seller_stock = {}

        # Selenium
        self.options = Options()
        self.options.add_argument("--disable-gpu")
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--window-size=1920,1080")

        self.driver = webdriver.Chrome(options=self.options)

    def login(self):

        self.driver.implicitly_wait(5)
        self.driver.get(BASE_URL)

        self.close_cookies()

        username_field = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.NAME, "username"))
        )

        username_field.click()
        username_field.send_keys(self.username)

        password_field = self.driver.find_element(By.NAME, "userPassword")
        password_field.click()
        password_field.send_keys(self.password)

        current_url = self.driver.current_url
        password_field.send_keys(Keys.RETURN)

        WebDriverWait(self.driver, 15).until(EC.url_changes(current_url))
    
    def close_cookies(self):
        cookie_btn = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='AcceptRequiredCookies']"))
        )
        cookie_btn.click()
    
    def map_wishlists(self):

        self.driver.get(WISHLIST_URL)

        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.card-body h3.card-title"))
        )

        wishlist_map = {}
        for card_body in self.driver.find_elements(By.CSS_SELECTOR, "div.card-body"):
            try:
                title = card_body.find_element(By.CSS_SELECTOR, "h3.card-title").text.strip()
                link = card_body.find_element(By.CSS_SELECTOR, "a.card-link-img-top").get_attribute("href")
                wishlist_id = link.rstrip("/").split("/")[-1]
                wishlist_map[title] = wishlist_id
            except Exception:
                continue

        self.wishlists = {k: v for k, v in wishlist_map.items() if k in self.config.wishlists}
        print("Wishlists found:", self.wishlists)
    
    def parse_sellers(self):

        for seller in self.config.sellers:
            self.seller_stock[seller] = []

            print(f"\n\nSeller: {seller}")
            seller_url = BASE_SELLER_URL + f"/{seller}/Offers/Singles"
            
            for wishlist in self.wishlists:
                complete_url = seller_url + f"?idLanguage=1&sortBy=name_asc&idWantslist={self.wishlists[wishlist]}"
                pages = 15
                for x in range(1,pages):

                    if pages + 1 <= x: break

                    page_url = complete_url
                    if x > 1: page_url = complete_url + f"&site={x}"
                    self.driver.get(page_url)

                    try: 
                        if x == 1:
                            span = self.driver.find_element(By.XPATH, "//span[contains(@class,'mx-1') and contains(text(),'Page')]")
                            pages = int(span.text.split(" of ")[-1])
                    except Exception:
                        break

                    cards = self.parse_page()
                    for card in cards:
                        # Remove (V.x) pattern from card name
                        card_name = re.sub(r"\s*\(V\.\d+\)", "", card[0])
                        card_price = float(card[1].replace("€", "").replace(",", ".").strip())

                        self.seller_stock[seller].append((card_name, card_price))
                        print(f"{card_name}: {str(card_price)}")
                    time.sleep(3)


    def parse_page(self):
        cards = []

        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.table-body"))
        )

        rows = self.driver.find_elements(By.CSS_SELECTOR, "div.article-row")
        for row in rows:
            try:
                name = row.find_element(By.CSS_SELECTOR, "div.col-seller a").text.strip()
                price = row.find_element(By.CSS_SELECTOR, "div.price-container span.color-primary").text.strip()
                cards.append((name, price))
            except Exception:
                continue

        return cards

    def filter_cheaper(self):

        for seller, stock in self.seller_stock.items():
            cheapest = {}
            for card in stock:
                card_name, card_price = card
                if card_name not in cheapest or card_price < cheapest[card_name]:
                    cheapest[card_name] = card_price
            # Replace stock with only the cheapest cards
            self.seller_stock[seller] = [(name, price) for name, price in cheapest.items()]

    def write_to_csv(self, output_file):
        with open(output_file, 'w') as file:
            topline = "card x seller," + ",".join(self.seller_stock.keys())
            file.write(topline + "\n")

            cards = set()
            for seller, stock in self.seller_stock.items():
                for card in stock:
                    cards.add(card[0])

            for card in cards:
                # Escape and quote only when writing
                escaped = card.replace('"', '""')
                line = [f'"{escaped}"']
                for seller in self.seller_stock.keys():
                    price = "-"
                    for s_card in self.seller_stock[seller]:
                        if s_card[0] == card:
                            price = str(s_card[1])
                            break
                    line.append(price)
                file.write(",".join(line) + "\n")

        