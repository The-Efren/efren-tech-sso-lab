"""
Minimal SAML 2.0 Service Provider for the Efren Tech SSO lab ("CRM").
Day 6b: verifies the XML signature against Okta's certificate and rejects
the login if ANY check fails (not just the signature).
LAB ONLY.
"""
import base64
import html
import os
from datetime import datetime, timedelta, timezone

from defusedxml import ElementTree as DefusedET
from lxml import etree
from flask import Flask, make_response, request
from signxml import XMLVerifier
from cryptography.x509 import load_pem_x509_certificate
from cryptography.hazmat.backends import default_backend

app = Flask(__name__)

EXPECTED_AUDIENCE = os.environ.get("SAML_AUDIENCE")
EXPECTED_ACS = os.environ.get("SAML_ACS_URL")
CERT_PATH = os.environ.get("OKTA_CERT_PATH", "/workspaces/efren-tech-sso-lab/okta.pem")

if not EXPECTED_AUDIENCE or not EXPECTED_ACS:
    raise SystemExit("Set SAML_AUDIENCE and SAML_ACS_URL first.")

with open(CERT_PATH, "rb") as f:
    _cert_bytes = f.read()
OKTA_CERT = load_pem_x509_certificate(_cert_bytes, default_backend())

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saml-assertions.log")
NS = {
    "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
    "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
}
SKEW = timedelta(minutes=2)


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def text_of(element):
    return element.text if element is not None else None


def esc(value):
    return html.escape(str(value))


def log(line):
    text = f"{datetime.now(timezone.utc).isoformat(timespec='milliseconds')} {line}"
    print(text, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(text + "\n")


def page(body):
    return (
        "<html><body style='font-family:sans-serif;max-width:900px;margin:2em auto'>"
        + body
        + "</body></html>"
    )


def verify_assertion_signature(raw_xml_bytes):
    """
    Returns (True, None) if the Assertion's <ds:Signature> verifies against
    Okta's certificate, or (False, reason) otherwise. We verify the
    Assertion specifically (not just the outer Response) because that's the
    element carrying the identity claims.
    """
    try:
        tree = etree.fromstring(raw_xml_bytes)
        assertion = tree.find(".//{urn:oasis:names:tc:SAML:2.0:assertion}Assertion")
        if assertion is None:
            return False, "No <Assertion> element found"
        XMLVerifier().verify(assertion, x509_cert=OKTA_CERT)
        return True, None
    except Exception as exc:
        return False, str(exc)


@app.before_request
def audit():
    body = request.get_data(as_text=True)
    log(f"REQUEST  {request.method} {request.full_path.rstrip('?')} body_len={len(body or '')}")


@app.get("/")
def home():
    return page("<h2>Efren Tech CRM (SAML SP)</h2><p>Waiting for an assertion at /saml/acs</p>")


@app.get("/saml/acs")
def acs_get():
    return page("<p>The ACS endpoint only accepts POST requests from the IdP.</p>"), 405


@app.post("/saml/acs")
def acs():
    encoded = request.form.get("SAMLResponse", "")
    try:
        xml_bytes = base64.b64decode(encoded, validate=False)
        root = DefusedET.fromstring(xml_bytes)
    except Exception as exc:
        return page(f"<h2>Could not read the SAMLResponse</h2><p>{esc(exc)}</p>"), 400

    raw_xml = xml_bytes.decode("utf-8", errors="replace")
    with open(LOG_FILE, "a") as f:
        f.write(f"----- {datetime.now(timezone.utc).isoformat()} -----\n{raw_xml}\n\n")

    status = root.find("samlp:Status/samlp:StatusCode", NS)
    status_value = status.get("Value") if status is not None else "missing"
    assertion = root.find("saml:Assertion", NS)
    if assertion is None:
        return page(
            f"<h2>No readable assertion</h2><p>Status: {esc(status_value)}</p>"
        ), 400

    name_id = text_of(assertion.find("saml:Subject/saml:NameID", NS))
    confirm = assertion.find("saml:Subject/saml:SubjectConfirmation/saml:SubjectConfirmationData", NS)
    recipient = confirm.get("Recipient") if confirm is not None else None
    conditions = assertion.find("saml:Conditions", NS)
    audience = text_of(
        assertion.find("saml:Conditions/saml:AudienceRestriction/saml:Audience", NS)
    )
    not_before = conditions.get("NotBefore") if conditions is not None else None
    not_after = conditions.get("NotOnOrAfter") if conditions is not None else None

    in_window = False
    if not_before and not_after:
        now = datetime.now(timezone.utc)
        in_window = parse_time(not_before) - SKEW <= now < parse_time(not_after) + SKEW

    sig_ok, sig_detail = verify_assertion_signature(xml_bytes)

    checks = [
        ("Status is Success", status_value.endswith(":Success"), status_value),
        ("Destination matches our ACS URL", root.get("Destination") == EXPECTED_ACS, root.get("Destination")),
        ("Recipient matches our ACS URL", recipient == EXPECTED_ACS, recipient),
        ("Audience matches our entity ID", audience == EXPECTED_AUDIENCE, audience),
        ("Current time is inside the validity window", in_window, f"{not_before} to {not_after}"),
        ("XML signature verified against Okta's certificate", sig_ok, sig_detail or "Signature valid"),
    ]

    all_passed = all(ok for _, ok, _ in checks)

    check_rows = "".join(
        f"<tr><td>{'PASS' if ok else 'FAIL'}</td><td>{esc(label)}</td><td>{esc(detail)}</td></tr>"
        for label, ok, detail in checks
    )

    if not all_passed:
        log(f"REJECTED claimed_identity={name_id} reason=one_or_more_checks_failed")
        body = (
            "<h2 style='color:#b00020'>Assertion REJECTED</h2>"
            "<p>One or more checks failed, so this login is not trusted. "
            "No session was created.</p>"
            f"<h3>Checks</h3><table border=1 cellpadding=6>{check_rows}</table>"
        )
        return page(body), 403

    attributes = {}
    for attr in assertion.findall("saml:AttributeStatement/saml:Attribute", NS):
        attributes[attr.get("Name")] = [text_of(v) for v in attr.findall("saml:AttributeValue", NS)]
    attr_rows = "".join(
        f"<tr><td>{esc(k)}</td><td>{esc(', '.join(str(x) for x in v))}</td></tr>"
        for k, v in attributes.items()
    )

    log(f"ACCEPTED identity={name_id}")
    body = (
        "<h2 style='color:#2e7d32'>Assertion accepted</h2>"
        f"<p><b>NameID:</b> {esc(name_id)}</p>"
        f"<h3>Checks</h3><table border=1 cellpadding=6>{check_rows}</table>"
        f"<h3>Attributes</h3><table border=1 cellpadding=6>{attr_rows}</table>"
    )
    return page(body)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)
