"""
Minimal SAML 2.0 Service Provider for the Efren Tech lab ("CRM").
Day 5: receives the SAMLResponse, decodes it, checks the conditions, and
displays what the IdP asserted.
LAB ONLY: it does NOT verify the XML signature yet (Day 6 adds that), so it
must never be used to grant access to anything.
"""
import base64
import html
import os
from datetime import datetime, timedelta, timezone

from defusedxml import ElementTree as ET  # safe against malicious XML
from flask import Flask, request

app = Flask(__name__)
@app.before_request
def trace():
    print(
        f"TRACE method={request.method} url={request.url} "
        f"referer={request.headers.get('Referer')} origin={request.headers.get('Origin')}",
        flush=True,
    )

EXPECTED_AUDIENCE = os.environ.get("SAML_AUDIENCE")
EXPECTED_ACS = os.environ.get("SAML_ACS_URL")
if not EXPECTED_AUDIENCE or not EXPECTED_ACS:
    raise SystemExit("Set SAML_AUDIENCE and SAML_ACS_URL first.")

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saml-assertions.log")
NS = {
    "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
    "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
}
SKEW = timedelta(minutes=2)  # tolerate small clock differences


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def text_of(element):
    return element.text if element is not None else None


def esc(value):
    return html.escape(str(value))


def page(body):
    return (
        "<html><body style='font-family:sans-serif;max-width:900px;margin:2em auto'>"
        + body
        + "</body></html>"
    )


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
        root = ET.fromstring(xml_bytes)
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
            f"<pre>{esc(raw_xml)}</pre>"
        ), 400

    issuer = text_of(root.find("saml:Issuer", NS))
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

    checks = [
        ("Status is Success", status_value.endswith(":Success"), status_value),
        ("Destination matches our ACS URL", root.get("Destination") == EXPECTED_ACS, root.get("Destination")),
        ("Recipient matches our ACS URL", recipient == EXPECTED_ACS, recipient),
        ("Audience matches our entity ID", audience == EXPECTED_AUDIENCE, audience),
        ("Current time is inside the validity window", in_window, f"{not_before} to {not_after}"),
        ("XML signature verified", False, "NOT CHECKED YET (added on Day 6)"),
    ]

    attributes = {}
    for attr in assertion.findall("saml:AttributeStatement/saml:Attribute", NS):
        attributes[attr.get("Name")] = [text_of(v) for v in attr.findall("saml:AttributeValue", NS)]

    authn = assertion.find("saml:AuthnStatement", NS)
    context = text_of(authn.find("saml:AuthnContext/saml:AuthnContextClassRef", NS)) if authn is not None else None

    check_rows = "".join(
        f"<tr><td>{'PASS' if ok else 'FAIL'}</td><td>{esc(label)}</td><td>{esc(detail)}</td></tr>"
        for label, ok, detail in checks
    )
    attr_rows = "".join(
        f"<tr><td>{esc(k)}</td><td>{esc(', '.join(str(x) for x in v))}</td></tr>"
        for k, v in attributes.items()
    )
    body = (
        "<h2>Assertion received</h2>"
        f"<p><b>Issuer:</b> {esc(issuer)}<br><b>NameID (who logged in):</b> {esc(name_id)}"
        f"<br><b>AuthnContext:</b> {esc(context)}</p>"
        f"<h3>Checks</h3><table border=1 cellpadding=6>{check_rows}</table>"
        f"<h3>Attributes</h3><table border=1 cellpadding=6>{attr_rows}</table>"
        f"<h3>Raw XML</h3><pre style='white-space:pre-wrap;word-break:break-all'>{esc(raw_xml)}</pre>"
    )
    return page(body)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)
