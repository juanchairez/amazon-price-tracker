from email.message import EmailMessage
import os
import re
import smtplib
import sys
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests

PRICE_SELECTORS = (
    "span.a-price span.a-offscreen",
    "#priceblock_ourprice",
    "#priceblock_dealprice",
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
}


def get_inputs() -> tuple[str, float]:
    """Obtiene la URL del producto y el precio objetivo desde argv o input."""
    if len(sys.argv) >= 3:
        url = sys.argv[1].strip()
        raw_target = sys.argv[2].strip()
    else:
        url = input("Ingresa la URL del producto: ").strip()
        raw_target = input("Ingresa el precio objetivo: ").strip()

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("La URL debe comenzar con http:// o https:// y ser válida.")

    try:
        target_price = float(raw_target.replace(",", "."))
    except ValueError as exc:
        raise ValueError("El precio objetivo debe ser un número válido.") from exc

    if target_price <= 0:
        raise ValueError("El precio objetivo debe ser mayor que cero.")

    return url, target_price


def parse_price(price_text: str) -> float:
    """Extrae y convierte un valor numérico de precio desde texto."""
    matches = re.findall(r"\d[\d.,]*", price_text)
    if not matches:
        raise ValueError(f"No se pudo extraer un precio numérico de: {price_text!r}")

    raw_num = matches[-1]
    # Normaliza separadores de miles y decimales de forma conservadora
    if "." in raw_num and "," in raw_num:
        if raw_num.rfind(",") > raw_num.rfind("."):
            normalized = raw_num.replace(".", "").replace(",", ".")
        else:
            normalized = raw_num.replace(",", "")
    elif "," in raw_num:
        parts = raw_num.split(",")
        normalized = raw_num.replace(",", "") if len(parts[-1]) == 3 else raw_num.replace(",", ".")
    else:
        normalized = raw_num

    return float(normalized)


def fetch_product_info(url: str) -> tuple[str, float]:
    """Descarga la página y obtiene título y precio actual del producto."""
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    title_el = soup.select_one("#productTitle")
    if not title_el:
        raise RuntimeError(
            "No se encontró #productTitle. Es posible que haya bloqueo/CAPTCHA o cambio de HTML."
        )
    title = title_el.get_text(strip=True)

    price_text = None
    for selector in PRICE_SELECTORS:
        el = soup.select_one(selector)
        if el and el.get_text(strip=True):
            price_text = el.get_text(strip=True)
            break

    if not price_text:
        raise RuntimeError("No se encontró un selector de precio válido en la página.")

    current_price = parse_price(price_text)
    return title, current_price


def send_price_alert(
    sender_email: str,
    app_password: str,
    recipient_email: str,
    title: str,
    current_price: float,
    target_price: float,
    url: str,
    smtp_server: str = "smtp.gmail.com",
    smtp_port: int = 587,
) -> None:
    """Envía un correo con codificación MIME estándar usando EmailMessage."""
    msg = EmailMessage()
    msg["Subject"] = f"Oferta detectada: {title[:60]}"
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg.set_content(
        f"¡El precio bajó de tu objetivo!\n\n"
        f"Producto: {title}\n"
        f"Precio actual: ${current_price:.2f}\n"
        f"Precio objetivo: ${target_price:.2f}\n"
        f"Enlace: {url}\n"
    )

    with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(msg)


def get_smtp_credentials() -> tuple[str, str, str]:
    """Lee y valida las credenciales SMTP desde variables de entorno."""
    sender = os.environ.get("EMAIL", "").strip()
    password = os.environ.get("PASSWORD", "").strip()
    recipient = os.environ.get("RECIPIENT_EMAIL", "").strip()

    if not sender or not password or not recipient:
        raise EnvironmentError(
            "Faltan variables de entorno requeridas: EMAIL, PASSWORD y RECIPIENT_EMAIL."
        )

    return sender, password, recipient


def main() -> int:
    try:
        url, target_price = get_inputs()
        sender, password, recipient = get_smtp_credentials()
        title, current_price = fetch_product_info(url)
    except (ValueError, EnvironmentError, RuntimeError, requests.RequestException) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Producto: {title}")
    print(f"Precio actual: {current_price:.2f} | Objetivo: {target_price:.2f}")

    if current_price <= target_price:
        try:
            send_price_alert(
                sender_email=sender,
                app_password=password,
                recipient_email=recipient,
                title=title,
                current_price=current_price,
                target_price=target_price,
                url=url,
            )
            print("Alerta enviada por correo.")
        except smtplib.SMTPException as exc:
            print(f"Error al enviar correo SMTP: {exc}", file=sys.stderr)
            return 1
    else:
        print("Aún no alcanza el precio objetivo.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
