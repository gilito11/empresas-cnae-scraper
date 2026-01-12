"""
Email Scraper - Extrae emails de webs de empresas
"""
import re
import time
from typing import Optional, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Patrón de email
EMAIL_PATTERN = re.compile(
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    re.IGNORECASE
)

# Emails a ignorar (genéricos, ejemplos, etc.)
IGNORE_EMAILS = {
    'example@example.com', 'info@example.com', 'test@test.com',
    'email@email.com', 'correo@correo.com', 'mail@mail.com',
    'usuario@dominio.com', 'name@domain.com', 'your@email.com',
}

# Dominios de email a ignorar
IGNORE_DOMAINS = {
    'sentry.io', 'wixpress.com', 'w3.org', 'schema.org',
    'googleapis.com', 'google.com', 'facebook.com', 'twitter.com',
    'instagram.com', 'linkedin.com', 'youtube.com', 'apple.com',
    'microsoft.com', 'amazon.com', 'cloudflare.com', 'jquery.com',
}


def create_session() -> requests.Session:
    """
    Crea una sesión HTTP con reintentos.
    """
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    })
    return session


def normalize_url(url: str) -> str:
    """
    Normaliza una URL.
    """
    if not url:
        return None

    url = str(url).strip().lower()

    # Quitar www. inicial si existe
    if url.startswith('www.'):
        url = url[4:]

    # Añadir protocolo si no lo tiene
    if not url.startswith('http://') and not url.startswith('https://'):
        url = 'https://www.' + url

    return url


def extract_emails(html: str, domain: str = None) -> List[str]:
    """
    Extrae emails de HTML.
    """
    if not html:
        return []

    emails = EMAIL_PATTERN.findall(html)

    # Filtrar emails
    valid_emails = []
    for email in emails:
        email = email.lower().strip()

        # Ignorar emails genéricos
        if email in IGNORE_EMAILS:
            continue

        # Ignorar dominios de terceros
        email_domain = email.split('@')[1] if '@' in email else ''
        if any(d in email_domain for d in IGNORE_DOMAINS):
            continue

        # Ignorar emails de imagen/archivo
        if email.endswith(('.png', '.jpg', '.gif', '.js', '.css')):
            continue

        # Preferir emails del mismo dominio
        if domain and domain in email_domain:
            valid_emails.insert(0, email)
        else:
            valid_emails.append(email)

    # Eliminar duplicados manteniendo orden
    seen = set()
    unique = []
    for e in valid_emails:
        if e not in seen:
            seen.add(e)
            unique.append(e)

    return unique[:3]  # Máximo 3 emails


def scrape_email(url: str, session: requests.Session = None) -> Optional[str]:
    """
    Intenta obtener email de una web.
    Busca en la página principal y en /contacto, /contact.
    """
    if not url:
        return None

    url = normalize_url(url)
    if not url:
        return None

    if session is None:
        session = create_session()

    # Extraer dominio para filtrar emails
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.replace('www.', '')
    except:
        domain = None

    # URLs a probar
    urls_to_try = [url]

    # Añadir páginas de contacto comunes
    base = url.rstrip('/')
    contact_pages = ['/contacto', '/contact', '/contacta', '/contacte', '/contactar']
    urls_to_try.extend([base + p for p in contact_pages])

    all_emails = []

    for try_url in urls_to_try[:3]:  # Máximo 3 intentos por web
        try:
            response = session.get(try_url, timeout=10, allow_redirects=True)
            if response.status_code == 200:
                emails = extract_emails(response.text, domain)
                all_emails.extend(emails)

                # Si encontramos emails, no seguir buscando
                if emails:
                    break

        except Exception:
            continue

        time.sleep(0.2)  # Rate limit

    # Devolver el mejor email (preferiblemente del dominio)
    if all_emails:
        # Priorizar info@, contacto@, etc.
        priority_prefixes = ['info', 'contacto', 'contact', 'comercial', 'ventas', 'admin']
        for prefix in priority_prefixes:
            for email in all_emails:
                if email.startswith(prefix + '@'):
                    return email

        return all_emails[0]

    return None


def scrape_emails_batch(urls: List[str], max_workers: int = 10, progress_callback=None) -> dict:
    """
    Scrape emails de múltiples URLs en paralelo.
    Returns: dict {url: email}
    """
    results = {}
    session = create_session()

    # Filtrar URLs válidas
    valid_urls = [(i, url) for i, url in enumerate(urls) if url and str(url).strip()]

    total = len(valid_urls)
    completed = 0

    def scrape_one(item):
        idx, url = item
        email = scrape_email(url, session)
        return idx, url, email

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(scrape_one, item): item for item in valid_urls}

        for future in as_completed(futures):
            try:
                idx, url, email = future.result()
                results[url] = email
                completed += 1

                if progress_callback:
                    progress_callback(completed, total, url, email)

            except Exception:
                completed += 1

    return results


if __name__ == '__main__':
    # Test
    test_urls = [
        'www.aceroinox.com',
        'www.grupotargett.com',
        'www.reformasbarcelona.es',
    ]

    def progress(done, total, url, email):
        print(f'[{done}/{total}] {url[:30]}... -> {email or "No encontrado"}')

    results = scrape_emails_batch(test_urls, max_workers=3, progress_callback=progress)

    print('\nResultados:')
    for url, email in results.items():
        print(f'  {url}: {email}')
