# Verificador de precios

Script de consola que consulta el precio de un producto de Amazon y envia una
notificacion por correo cuando el precio es menor al precio objetivo.

## Requisitos

- Python 3
- Dependencias de `requirements.txt`

Instala las dependencias con:

```bash
python -m pip install -r requirements.txt
```

## Uso

Puedes pasar la URL y el precio objetivo como argumentos:

```bash
python price_checker.py "https://www.amazon.com/dp/PRODUCTO" 100
```

O ejecutarlo sin argumentos para introducirlos cuando se soliciten:

```bash
python price_checker.py
```

El precio objetivo debe ser mayor que cero. El script muestra el precio
encontrado y envia un correo si este es menor al objetivo.

## Configuracion del correo

Para enviar alertas, crea un archivo `.env` en la raiz del proyecto con estas
variables:

```dotenv
EMAIL=tu_correo@gmail.com
PASSWORD=tu_clave_de_aplicacion
RECIPIENT_EMAIL=destinatario@example.com
```

`RECIPIENT_EMAIL` es opcional; si no se define, la alerta se envia a `EMAIL`.
Para Gmail, usa una clave de aplicacion en lugar de la contrasena habitual.
No compartas ni subas el archivo `.env` ni tus credenciales.

## Interfaz grafica

`CTkinterapp.py` es una prueba independiente de CustomTkinter que abre una
ventana vacia; no forma parte del verificador de precios.
