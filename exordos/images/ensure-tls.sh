#!/usr/bin/env bash
# Run as root on the node. Never put a deployment key into the image.
set -euo pipefail
umask 077

dir=${1%/}
domain=$2
group=$3
[[ -d $dir && ! -L $dir && ! -L $dir/server.key && ! -L $dir/server.crt ]] || exit 1
[[ $domain =~ ^penpot[.]([a-zA-Z0-9-]+[.])*[a-zA-Z0-9-]+$ ]] || {
    echo 'Invalid Penpot TLS domain' >&2
    exit 1
}

pair=$dir
if [[ ! -e $dir/server.key && ! -e $dir/server.crt ]]; then
    pair=$(mktemp -d "$dir.new.XXXXXXXX")
    trap 'rm -r -- "$pair"' EXIT
    openssl req -x509 -newkey rsa:3072 -nodes -days 365 -sha256 \
        -subj '/CN=Penpot' -addext "subjectAltName=DNS:$domain" \
        -addext 'basicConstraints=critical,CA:FALSE' \
        -addext 'extendedKeyUsage=serverAuth' \
        -keyout "$pair/server.key" -out "$pair/server.crt"
fi

# An update must not silently change the certificate trusted by the load balancer.
key=$pair/server.key
cert=$pair/server.crt
chgrp "$group" "$key"
chmod 0640 "$key"
chmod 0644 "$cert"
openssl verify -check_ss_sig -purpose sslserver -verify_hostname "$domain" \
    -CAfile "$cert" "$cert"
openssl pkey -in "$key" -pubout | cmp - <(openssl x509 -in "$cert" -pubkey -noout)

if [[ $pair != "$dir" ]]; then
    # A same-filesystem rename publishes both files or leaves the empty directory.
    chmod --reference="$dir" "$pair"
    mv -T -- "$pair" "$dir"
    trap - EXIT
fi
