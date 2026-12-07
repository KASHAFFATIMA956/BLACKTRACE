"""Input-safe URL classification with optional VirusTotal reputation data."""
import base64
import ipaddress
import logging
import os
from urllib.parse import urlsplit, urlunsplit

import requests

logger = logging.getLogger(__name__)


def normalize_url(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('Enter a valid URL.')
    candidate = raw.strip()
    if len(candidate) > 2048 or any(ord(char) < 32 or ord(char) == 127 for char in candidate):
        raise ValueError('URL is too long or contains invalid characters.')
    if '://' not in candidate:
        candidate = 'https://' + candidate
    try:
        parts = urlsplit(candidate)
        hostname = parts.hostname
        port = parts.port  # triggers ValueError on invalid port
        if parts.scheme.lower() not in {'http', 'https'} or not hostname:
            raise ValueError('Only HTTP and HTTPS URLs are supported.')
        if parts.username is not None or parts.password is not None:
            raise ValueError('URLs with embedded credentials are not supported.')
        host = hostname.encode('idna').decode('ascii').lower()
        if len(host) > 253 or not host or any(len(p) > 63 or not p for p in host.split('.')):
            raise ValueError('Invalid hostname.')
        try:
            ipaddress.ip_address(host.strip('[]'))
        except ValueError:
            if '.' not in host or any(not (ch.isalnum() or ch == '-') for ch in host.replace('.', '')):
                raise ValueError('Enter a valid public domain or IP address.')
        if port is not None and not (1 <= port <= 65535):
            raise ValueError('Invalid port.')
        netloc = ('[' + host + ']' if ':' in host else host) + ((':' + str(port)) if port else '')
        return urlunsplit((parts.scheme.lower(), netloc, parts.path or '/', parts.query, ''))
    except (UnicodeError, ValueError) as exc:
        raise ValueError(str(exc) or 'Invalid URL format.') from exc


def check_virustotal(url: str):
    key = os.getenv('VIRUSTOTAL_API_KEY')
    if not key:
        return {'status': 'not_configured'}
    url_id = base64.urlsafe_b64encode(url.encode('utf-8')).decode('ascii').rstrip('=')
    try:
        resp = requests.get(f'https://www.virustotal.com/api/v3/urls/{url_id}', headers={'x-apikey': key}, timeout=3)
        if resp.status_code == 200:
            stats = resp.json()['data']['attributes']['last_analysis_stats']
            return {'status': 'available', 'malicious': int(stats.get('malicious', 0)), 'suspicious': int(stats.get('suspicious', 0))}
        return {'status': 'unavailable'}
    except (requests.RequestException, KeyError, ValueError, TypeError):
        logger.warning('Optional reputation lookup unavailable')
        return {'status': 'unavailable'}


def analyze_url(url: str) -> dict:
    url = normalize_url(url)
    from models.ensemble import ensemble_predict
    pred = ensemble_predict(url)
    vt = check_virustotal(url)
    explanation = []
    try:
        from backend.feature_signals import generate_feature_signals
        explanation = generate_feature_signals(url)
    except Exception:
        logger.exception('Explanation unavailable; classification preserved')
    return {**pred, 'threat_matrix': explanation, 'reputation': vt,
            'disclaimer': 'Statistical risk assessment, not a guarantee of website safety. Do not enter credentials on suspicious pages.'}
