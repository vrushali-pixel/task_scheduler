"""What each task type actually does.

A handler takes a Task and returns a short result string, or raises:
- RetryableError: worth trying again later (timeout, 5xx, 429, connection refused)
- PermanentError: trying again will not help (bad URL, 400, 404, blocked address)
"""
import hashlib
import hmac
import ipaddress
import json
import socket
from urllib.parse import urlparse

import requests
from django.conf import settings

WEBHOOK_TIMEOUT_SECONDS = 10
ALLOWED_METHODS = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}


class RetryableError(Exception):
    pass


class PermanentError(Exception):
    pass


# --- SSRF guard -------------------------------------------------------------------------
# The server calls a URL the *user* chose. Without a check, a user could point it at
# http://localhost:6379 (our Redis), http://169.254.169.254 (cloud machine credentials) or
# any internal service, and our server would make that request for them: SSRF
# (Server-Side Request Forgery). So the host must resolve only to public addresses.

def resolve_host(host):
    """All IP addresses a host name resolves to. A function of its own so tests can replace it."""
    return {info[4][0] for info in socket.getaddrinfo(host, None)}


def check_url_is_public(url):
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise PermanentError('URL must start with http:// or https:// and have a host')
    if getattr(settings, 'WEBHOOK_ALLOW_PRIVATE_HOSTS', False):
        return                                      # local development only
    try:
        addresses = resolve_host(parsed.hostname)
    except socket.gaierror as e:
        raise PermanentError(f'Host does not resolve: {parsed.hostname}') from e
    for addr in addresses:
        ip = ipaddress.ip_address(addr)
        if not ip.is_global:                        # private, loopback, link-local, reserved...
            raise PermanentError(f'Blocked address {addr}: webhooks may only call public hosts')


# --- Signing ----------------------------------------------------------------------------
# The receiver needs to know the call really came from us and was not changed on the way.
# We send an HMAC of the body made with a shared secret; the receiver computes the same
# HMAC and compares. (The same idea as Stripe's and GitHub's webhook signatures.)

def sign(body_bytes, timestamp):
    secret = settings.WEBHOOK_SIGNING_SECRET.encode()
    message = f'{timestamp}.'.encode() + body_bytes   # the timestamp stops old calls being replayed
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def run_webhook(task, attempt, now):
    p = task.payload or {}
    url = p.get('url', '')
    method = (p.get('method') or 'POST').upper()
    if method not in ALLOWED_METHODS:
        raise PermanentError(f'Method not allowed: {method}')
    check_url_is_public(url)       # checked again at run time: DNS can change after creation

    body = json.dumps(p.get('body', {}), separators=(',', ':')).encode()
    ts = str(int(now.timestamp()))
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'task-scheduler/1.0',
        # Delivery is at-least-once: if a worker dies after sending but before saving, the
        # call is sent again. The receiver uses this key to ignore the duplicate.
        'Idempotency-Key': f'task-{task.id}',
        'X-Task-Attempt': str(attempt),
        'X-Timestamp': ts,
        'X-Signature': f'sha256={sign(body, ts)}',
    }
    try:
        r = requests.request(method, url, data=body, headers=headers,
                             timeout=WEBHOOK_TIMEOUT_SECONDS, allow_redirects=False)
    except (requests.Timeout, requests.ConnectionError) as e:
        raise RetryableError(f'{type(e).__name__}: {e}') from e

    if r.status_code < 300:
        return f'HTTP {r.status_code}'
    if r.status_code in (408, 429) or r.status_code >= 500:
        raise RetryableError(f'HTTP {r.status_code}')
    # 3xx (redirects are not followed: a redirect could point at an internal host) and other 4xx
    raise PermanentError(f'HTTP {r.status_code}')


def run_noop(task, attempt, now):
    return 'ok'


HANDLERS = {
    'noop': run_noop,
    'webhook': run_webhook,
}


def validate_payload(task_type, payload):
    """Checked when a task is created, so most mistakes are a 400 instead of a failed run."""
    if task_type == 'webhook':
        if not isinstance(payload, dict) or not payload.get('url'):
            raise PermanentError('webhook tasks need payload.url')
        if (payload.get('method') or 'POST').upper() not in ALLOWED_METHODS:
            raise PermanentError(f'payload.method must be one of {sorted(ALLOWED_METHODS)}')
        check_url_is_public(payload['url'])
