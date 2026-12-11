import os
import re
import smtplib
import sys

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv


load_dotenv()

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*",
    "Accept-Language": "es-MX,es-419;q=0.9,es;q=0.8",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/132.0.0.0 Safari/537.36"
    ),
}


def get_product_url():
    if len(sys.argv) > 1:
        return sys.argv[1].strip()
    return input("URL del producto: ").strip()


def get_target_price():
    if len(sys.argv) > 2:
        return float(sys.argv[2])
    return float(input("Precio objetivo: "))


def extract_price(soup):
    selectors = (
        ".a-offscreen",
        "#priceblock_ourprice",
        "#priceblock_dealprice",
        "#corePrice_feature_div .a-price .a-offscreen",
    )
    for selector in selectors:
        element = soup.select_one(selector)
        if element:
            numbers = re.findall(r"\d[\d,.]*", element.get_text(" ", strip=True))
            if numbers:
                value = numbers[-1].replace(",", "").replace(" ", "")
                return float(value)
    return None


email = os.getenv("EMAIL")
password = os.getenv("PASSWORD")
recipient = os.getenv("RECIPIENT_EMAIL", email)

product_url = get_product_url()
if not product_url.startswith(("http://", "https://")):
    raise ValueError("Introduce una URL valida que comience con http:// o https://")

product_normal_price = get_target_price()
if product_normal_price <= 0:
    raise ValueError("El precio objetivo debe ser mayor que cero")

response = requests.get(product_url, headers=HEADERS, timeout=30)
response.raise_for_status()
html_source = BeautifulSoup(response.text, "html.parser")

title_element = html_source.select_one("#productTitle")
if title_element is None:
    raise RuntimeError(
        "No se pudo encontrar el nombre del producto. "
        "Amazon pudo haber bloqueado la solicitud."
    )
product_name = title_element.get_text(" ", strip=True)

product_price = extract_price(html_source)
if product_price is None:
    raise RuntimeError("No se pudo encontrar el precio del producto.")

print(f"{product_name}: ${product_price:,.2f}")

if product_price < product_normal_price:
    if not email or not password:
        raise RuntimeError("Configura EMAIL y PASSWORD en el archivo .env")
    with smtplib.SMTP("smtp.gmail.com", 587) as connection:
        connection.starttls()
        connection.login(user=email, password=password)
        connection.sendmail(
            from_addr=email,
            to_addrs=recipient,
            msg=(
                f"Subject:Oferta: {product_name}\n\n"
                f"{product_name} ahora cuesta ${product_price:,.2f}.\n"
                f"Precio objetivo: ${product_normal_price:,.2f}\n"
                f"{product_url}"
            ).encode("utf-8"),
        )
    print("Se envio la alerta por correo.")
else:
    print("El precio aun no alcanza el objetivo.")
