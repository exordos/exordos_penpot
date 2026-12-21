#!/usr/bin/env bash
# Starts the frontend nginx through the application's own entrypoint.
#
# The entrypoint rewrites /var/www/app/js/config.js on every start: it
# replaces the flags line in place and appends the public URI. In Docker the
# file is recreated from the image on every container start; on a VM the
# service restarts over the same file, so the pristine copy kept by
# install.sh under /etc/nginx/templates is restored here before each
# render. Everything else, including rendering the nginx configuration
# from the templates, is the entrypoint's own job.

set -eu

cp -f /etc/nginx/templates/config.js /var/www/app/js/config.js

exec /bin/bash docker/images/files/nginx-entrypoint.sh "$@"
