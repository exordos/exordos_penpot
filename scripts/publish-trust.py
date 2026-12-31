#!/usr/bin/env python3
"""Check Core OIDC compatibility before publishing the verified Penpot leaf."""

import argparse
import http.client
import json
import pathlib
import subprocess
import tempfile
import time
import urllib.parse
import uuid


def variable(cli, name):
    rows = json.loads(subprocess.check_output(
        [*cli, "list", "-f", f"name={name}", "-o", "json"], text=True
    ))
    if len(rows) != 1 or rows[0]["name"] != name:
        raise ValueError(f"Expected one installed {name} variable")
    return rows[0]


def certificate(target, host):
    pem = subprocess.check_output([
        "ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
        "--", target, "cat /etc/penpot/tls/server.crt",
    ])
    # Re-encode just the public leaf. Reject extra data, including any key.
    leaf = subprocess.check_output(["openssl", "x509", "-outform", "PEM"], input=pem)
    if pem.strip() != leaf.strip():
        raise ValueError("Expected exactly one PEM certificate")
    with tempfile.TemporaryDirectory() as directory:
        path = pathlib.Path(directory) / "server.crt"
        path.write_bytes(leaf)
        subprocess.run([
            "openssl", "verify", "-check_ss_sig", "-purpose", "sslserver",
            "-verify_hostname", host, "-trusted", path, path,
        ], check=True, stdout=subprocess.DEVNULL)
    return leaf.decode("ascii").strip()


def check_iam(cli, host, origin):
    # A version check cannot distinguish a backport from stock Core.
    providers = json.loads(subprocess.check_output(
        [*cli, "iam", "idps", "list", "-f", "name=Penpot OIDC provider",
         "-o", "json"], text=True
    ))
    if len(providers) != 1 or providers[0]["name"] != "Penpot OIDC provider":
        raise ValueError("Expected one Penpot OIDC provider")
    provider = uuid.UUID(providers[0]["uuid"])
    query = urllib.parse.urlencode({
        "client_id": "penpot-oidc", "redirect_uri": origin + "/api/auth/oidc/callback",
        "response_type": "code", "scope": "openid profile email", "state": "0" * 4096,
    })
    # Core persists state before redirecting. Never follow or print the login URL.
    conn = http.client.HTTPSConnection(host, timeout=10)
    try:
        conn.request("GET", f"/api/core/v1/iam/idp/{provider}/actions/authorize/invoke?{query}")
        response = conn.getresponse()
        location = urllib.parse.urlsplit(response.getheader("Location", ""))
        params = urllib.parse.parse_qs(location.query)
        if (response.status != 307 or location.scheme != "https"
                or location.netloc.lower() != host.lower()
                or not params.get("auth_uuid") or params.get("idp_uuid") != [str(provider)]):
            raise RuntimeError(
                f"IAM preflight failed (HTTP {response.status}). Check the callback "
                "and 4096-character state support in both Core API and database (#822)"
            )
    finally:
        conn.close()


def publish(base, target):
    cli = [*base, "vs", "vv"]
    endpoint = variable(cli, "penpot_endpoint")
    trust = variable(cli, "penpot_trust_pem")
    url = urllib.parse.urlsplit(endpoint["value"])
    if (url.scheme != "https" or not url.hostname or url.port != 8443
            or endpoint["project_id"] != trust["project_id"]):
        raise ValueError("Check the installed Penpot endpoint and project")
    pem = certificate(target, url.hostname)
    check_iam(base, variable(cli, "penpot_iam_host")["value"],
              variable(cli, "penpot_public_uri")["value"])
    if (trust.get("value") or "").strip() == pem:
        return
    ident = str(uuid.UUID(trust["uuid"]))
    subprocess.run([*cli, "set", ident, "--from-file", "-"], input=pem,
                   text=True, check=True, stdout=subprocess.DEVNULL)
    for _ in range(30):
        current = variable(cli, "penpot_trust_pem")
        if current["uuid"] == ident and (current.get("value") or "").strip() == pem:
            return
        time.sleep(2)
    raise RuntimeError("Core did not select the new Penpot trust certificate")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--realm", required=True, help="Configured Exordos CLI realm")
    parser.add_argument("target", help="SSH destination of the verified Penpot node")
    args = parser.parse_args()
    publish(["exordos", "--no-check-updates", "--realm", args.realm],
            args.target)
    print("Verified penpot_trust_pem")
