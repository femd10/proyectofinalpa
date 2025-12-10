# scraping_advanced.py
import time
from typing import List
from bs4 import BeautifulSoup
from database import bulk_insert_hotels

# preferimos undetected_chromedriver
try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    has_uc = True
except Exception as e:
    has_uc = False
    print("undetected_chromedriver no disponible:", e)
    # fallback will try selenium standard (user must have chromedriver)
    from selenium import webdriver
    from selenium.webdriver.common.by import By

def _clean_price(text: str):
    if not text:
        return None
    # intenta extraer número
    s = text.replace(",", "").strip()
    num = ""
    for ch in s:
        if ch.isdigit() or ch == ".":
            num += ch
    try:
        return float(num) if num else None
    except:
        return None

def scrape_trivago_headless(limit=40, destination="colombia"):
    """
    Scrapea trivago (por páginas) intentando extraer nombre, precio, rating e imagen.
    Guarda en la BD usando bulk_insert_hotels.
    IMPORTANTE: adapta destino si hace falta.
    """
    hotels = []
    try:
        if has_uc:
            options = uc.ChromeOptions()
            options.headless = True
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--start-maximized")
            options.add_argument("--disable-blink-features=AutomationControlled")
            # user agent opcional
            options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 \
                (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36")
            driver = uc.Chrome(options=options)
        else:
            # Si no hay uc: usar selenium normal (asegúrate de tener chromedriver en PATH)
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.options import Options
            chrome_options = Options()
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)")
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)

        # ejemplo de búsqueda: se puede cambiar la url a una búsqueda por ciudad
        # aqui abrimos trivago y simular búsqueda (si falla, también se hace parsing de la home)
        base = "https://www.trivago.com.co/es-CO/lm/hoteles-colombia?search=200-100;dr-20251216-20251217"
        driver.get(base)
        time.sleep(3)

        # intentar abrir una búsqueda directa (ejemplo: hoteles en una ciudad)
        # usa parámetros simples para la demostración (no garantiza resultados exactos)
        search_url = f"https://www.trivago.com/en-GB/lm/hotels-{destination.replace('Bogota','-')}?search=distance"
        try:
            driver.get(search_url)
            time.sleep(3)
        except:
            pass

        # scroll y paginado simple para cargar resultados
        scrolls = 8
        for _ in range(scrolls):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1.2)

        # parse HTML con BeautifulSoup para estabilidad
        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")

        # selectores: depende del DOM de trivago; se usa selectores 'data-testid' cuando está
        cards = soup.select("[data-testid='item-card']") or soup.select(".flex-grid__item") or []
        if not cards:
            # alternativa: intentar buscar por nombres directamente
            cards = soup.select("[data-testid='item-name']") or []

        for card in cards:
            if len(hotels) >= limit:
                break
            # nombre
            name_tag = card.select_one("[data-testid='item-name'] span") or card.select_one("h3") or card.select_one("span")
            nombre = name_tag.get_text(strip=True) if name_tag else None

            # precio
            price_tag = card.select_one("[data-testid='recommended-price']") or card.select_one(".price")
            precio = _clean_price(price_tag.get_text()) if price_tag else None

            # rating
            rating_tag = card.select_one("[itemprop='ratingValue']") or card.select_one(".rating")
            rating = None
            if rating_tag:
                try:
                    rating = float(rating_tag.get_text(strip=True))
                except:
                    rating = None

            # imagen
            img_tag = card.select_one("img")
            imagen = img_tag.get("data-src") or img_tag.get("src") if img_tag else None

            # website (clickout)
            website = None
            a_tag = card.select_one("a")
            if a_tag and a_tag.get("href"):
                website = a_tag.get("href")
                # si es relativa, completamos
                if website.startswith("/"):
                    website = "https://www.trivago.com" + website

            if nombre:
                hotels.append({
                    "nombre": nombre,
                    "precio": precio,
                    "rating": rating,
                    "imagen": imagen,
                    "website": website
                })
        driver.quit()
    except Exception as e:
        print("Scraper error:", e)
        try:
            driver.quit()
        except:
            pass

    # si no encontramos nada con cards, intentar un fallback sencillo (no implementado masivo)
    if hotels:
        bulk_insert_hotels(hotels)
    return hotels
