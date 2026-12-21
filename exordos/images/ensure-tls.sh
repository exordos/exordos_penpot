#!/usr/bin/env bash
# Run as root on the node. Never put a deployment key into the image.
set -euo pipefail
umask 077

dir=$1
domain=$2
group=$3
[[ $domain =~ ^penpot[.]([a-zA-Z0-9-]+[.])*[a-zA-Z0-9-]+$ ]] || {
    echo 'Invalid Penpot TLS domain' >&2
    exit 1
}

key=$dir/server.key
cert=$dir/server.crt
if [[ ! -e $key && ! -e $cert ]]; then
    tmp=$(mktemp -d "$dir/.new.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    openssl req -x509 -newkey rsa:3072 -nodes -days 365 -sha256 \
        -subj '/CN=Penpot' -addext "subjectAltName=DNS:$domain" \
        -addext 'basicConstraints=critical,CA:FALSE' \
        -addext 'extendedKeyUsage=serverAuth' \
        -keyout "$tmp/server.key" -out "$tmp/server.crt"
    mv "$tmp/server.key" "$key"
    mv "$tmp/server.crt" "$cert"
fi

# An update must not silently change the certificate trusted by the load balancer.
chgrp "$group" "$key"
chmod 0640 "$key"
chmod 0644 "$cert"
openssl verify -check_ss_sig -purpose sslserver -verify_hostname "$domain" \
    -CAfile "$cert" "$cert"
openssl pkey -in "$key" -pubout | cmp - <(openssl x509 -in "$cert" -pubkey -noout)
