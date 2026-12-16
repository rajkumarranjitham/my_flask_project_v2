import http.client
import ipaddress
import socket
import ssl
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit


MAX_PAGE_BYTES = 1_000_000
REQUEST_TIMEOUT = 8


class AccessibilityScanError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class _PageAuditParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.has_language = False
        self.has_title = False
        self.missing_alt = 0
        self._labelled_ids = set()
        self._controls = []
        self._label_depth = 0
        self._active_names = []
        self._unnamed_interactive = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)

        if tag == "html":
            self.has_language = bool(attributes.get("lang", "").strip())
        elif tag == "title":
            self.has_title = True
        elif tag == "label":
            self._label_depth += 1
            label_for = attributes.get("for")
            if label_for:
                self._labelled_ids.add(label_for)

        if tag == "img" and "alt" not in attributes:
            self.missing_alt += 1

        if tag in {"input", "select", "textarea"}:
            input_type = attributes.get("type", "").lower()
            if tag != "input" or input_type not in {"hidden", "button", "submit", "reset"}:
                self._controls.append(
                    (
                        attributes.get("id"),
                        self._label_depth > 0,
                        bool(
                            attributes.get("aria-label", "").strip()
                            or attributes.get("aria-labelledby", "").strip()
                        ),
                    )
                )

        if tag in {"a", "button"}:
            has_name = bool(
                attributes.get("aria-label", "").strip()
                or attributes.get("aria-labelledby", "").strip()
            )
            self._active_names.append({"tag": tag, "has_name": has_name})

        if tag == "input" and attributes.get("type", "").lower() in {
            "button",
            "submit",
            "reset",
        }:
            has_name = bool(
                attributes.get("value", "").strip()
                or attributes.get("aria-label", "").strip()
                or attributes.get("aria-labelledby", "").strip()
            )
            if not has_name:
                self._unnamed_interactive += 1

        if tag == "img" and attributes.get("alt", "").strip():
            for item in self._active_names:
                item["has_name"] = True

    def handle_endtag(self, tag):
        if tag == "label" and self._label_depth:
            self._label_depth -= 1

        if tag in {"a", "button"}:
            for index in range(len(self._active_names) - 1, -1, -1):
                if self._active_names[index]["tag"] == tag:
                    item = self._active_names.pop(index)
                    if not item["has_name"]:
                        self._unnamed_interactive += 1
                    break

    def handle_data(self, data):
        if data.strip():
            for item in self._active_names:
                item["has_name"] = True

    def findings(self):
        findings = []
        if not self.has_language:
            findings.append("The document has no language set on its <html> element.")
        if not self.has_title:
            findings.append("The document has no <title>.")
        if self.missing_alt:
            findings.append(f"{self.missing_alt} image(s) are missing alt attributes.")

        unlabelled = sum(
            not (wrapped or aria_labelled or (control_id and control_id in self._labelled_ids))
            for control_id, wrapped, aria_labelled in self._controls
        )
        if unlabelled:
            findings.append(f"{unlabelled} form control(s) have no accessible label.")
        if self._unnamed_interactive:
            findings.append(
                f"{self._unnamed_interactive} link or button(s) have no accessible name."
            )
        return findings


def _resolve_public_address(hostname, port):
    try:
        addresses = [ipaddress.ip_address(hostname)]
    except ValueError:
        try:
            records = socket.getaddrinfo(
                hostname,
                port,
                type=socket.SOCK_STREAM,
            )
        except OSError as error:
            raise AccessibilityScanError(
                f"Could not resolve the website host: {error}",
                status_code=502,
            ) from error
        addresses = []
        for record in records:
            address = ipaddress.ip_address(record[4][0].split("%", 1)[0])
            if address not in addresses:
                addresses.append(address)

    if not addresses or any(not address.is_global for address in addresses):
        raise AccessibilityScanError(
            "Only publicly reachable website hosts can be scanned."
        )
    addresses.sort(key=lambda address: address.version != 4)
    return str(addresses[0])


def scan_accessibility_page(url):
    if len(url) > 2048:
        raise AccessibilityScanError("The website URL is too long.")

    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise AccessibilityScanError("Enter a valid public HTTP or HTTPS URL.")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        hostname = parsed.hostname.encode("idna").decode("ascii")
    except (UnicodeError, ValueError) as error:
        raise AccessibilityScanError("Enter a valid website URL.") from error

    address = _resolve_public_address(hostname, port)
    connection = http.client.HTTPConnection(hostname, port, timeout=REQUEST_TIMEOUT)
    sock = None
    try:
        sock = socket.create_connection((address, port), timeout=REQUEST_TIMEOUT)
        if parsed.scheme == "https":
            sock = ssl.create_default_context().wrap_socket(
                sock,
                server_hostname=hostname,
            )
        connection.sock = sock
        sock = None

        authority = f"[{hostname}]" if ":" in hostname else hostname
        if port != (443 if parsed.scheme == "https" else 80):
            authority = f"{authority}:{port}"
        path = quote(parsed.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if parsed.query:
            path += "?" + quote(parsed.query, safe="/?@!$&'()*+,;=:-._~%")

        connection.request(
            "GET",
            path,
            headers={
                "Host": authority,
                "User-Agent": "FlaskAccessibilityCheck/1.0",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Encoding": "identity",
                "Connection": "close",
            },
        )
        response = connection.getresponse()
        if 300 <= response.status < 400:
            raise AccessibilityScanError(
                "The website redirected the request. Submit its final page URL."
            )
        if not 200 <= response.status < 300:
            raise AccessibilityScanError(
                f"The website returned HTTP {response.status}.",
                status_code=502,
            )

        content_type = response.getheader("Content-Type", "").split(";", 1)[0].lower()
        if content_type not in {"text/html", "application/xhtml+xml"}:
            raise AccessibilityScanError(
                "The URL did not return an HTML page."
            )
        content = response.read(MAX_PAGE_BYTES + 1)
        if len(content) > MAX_PAGE_BYTES:
            raise AccessibilityScanError(
                "The HTML page is larger than the 1 MB scan limit."
            )
    except AccessibilityScanError:
        raise
    except (OSError, http.client.HTTPException, ssl.SSLError) as error:
        raise AccessibilityScanError(
            f"Could not fetch the website: {error}",
            status_code=502,
        ) from error
    finally:
        connection.close()
        if sock is not None:
            sock.close()

    parser = _PageAuditParser()
    parser.feed(content.decode("utf-8", errors="replace"))
    return parser.findings()
