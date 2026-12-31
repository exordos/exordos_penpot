# Penpot 2.20.2 on Exordos

The `penpot` element needs Core, DBaaS and S3aaS. It creates a PostgreSQL
database, a single-node RustFS instance with a private bucket and a scoped
service user, and an IAM client and identity provider. The app node uses 6 GiB of RAM
for the JVM, exporter, browser workers, nginx and Redis. Select `penpot_s3_disk_size` before provisioning if the default
20 GiB is insufficient. New objects go to S3. Keep the existing data disk
for Redis, old filesystem objects and the node's TLS identity.

## Configure access

IAM sign-in requires the 4096-character OIDC state limit in both the
Core API and the database schema from [Core #822](https://github.com/exordos/exordos_core/pull/822).
Stock Core through 0.6.9 accepts only 256 characters and rejects Penpot's
authorization request. Install the API change and migration before
enabling access. The manifest minimum alone does not guarantee IAM sign-in.

S3aaS 0.3.1 serves object traffic over HTTP. The frontend certificate
protects only the connection to Penpot. Use a protected network path
between Penpot and storage before placing private assets there.

1. Set `penpot_iam_host` to the DNS name of the platform HTTPS entry point
   serving the sign-in UI at `/` and the Core API at `/api/core/`. The
   default is the internal Core hostname. Use a host reachable by both the
   browser and Penpot, with a certificate trusted by both the browser and
   the Java runtime. This exact hostname is allowed for Penpot's outbound
   requests. Never use an untrusted host here.
2. Set `penpot_public_uri` to the browser's HTTPS origin without a trailing
   slash. It defaults to `penpot_endpoint`. Penpot and the IAM callback
   share this origin. The callback path is `/api/auth/oidc/callback`.
   Local password login remains available. Configure SMTP before relying
   on email verification or invitations.
3. Deploy the main element. Its internal DNS record points directly to the
   node. The node generates a self-signed certificate for `penpot_domain`
   on first boot and reuses it on updates. The nginx service listens on
   HTTPS port 8443. Restrict access to trusted clients and the load balancer.
4. After confirming the SSH host key of this exact node through a trusted
   control channel, run the following post-deploy step on the operator host.
   Use an authenticated Exordos CLI 3.3.16 profile, Python 3 and OpenSSL 3.
   The SSH destination may use a configured jump host.

   ```sh
   python3 scripts/publish-trust.py --realm "$REALM" "$PENPOT_SSH_TARGET"
   ```

   The operator host needs HTTPS access to the configured IAM host and
   permission to list IAM providers. Before publishing trust, the helper
   starts an authorization request with the configured callback and a
   synthetic 4096-character state. It checks the redirect to the same IAM
   host and provider without following it. The unused request expires in
   Core. A failed check leaves the existing trust value untouched. Run the
   check on updates even when the certificate has not changed.

   The helper reads only the public leaf over verified SSH, checks its
   self-signature, validity and DNS name and writes it through the CLI to
   the exported `penpot_trust_pem` variable. It checks read-back. The
   variable has no usable value until this step succeeds. Never source trust
   from an unauthenticated first connection or export the private key.
5. Configure the external load balancer with the user-facing certificate.
   Forward HTTPS to `penpot_endpoint`, trust the exported PEM only for this
   backend and verify the name in `penpot_domain` with SNI. Preserve the
   browser Host and WebSocket upgrade headers. Allow large uploads. The
   optional `penpot_publication` element now creates external DNS and sets
   the browser origin from that record. Its public IP must belong to the
   external load balancer. Neither element configures a Core LB route.

## Upgrade and rotation

Before upgrading, snapshot PostgreSQL and persistent data. For upgrades
from 2.19.x, follow the [upstream upgrade guide](https://github.com/penpot/penpot/blob/2.20.2/operations/2.20.0-unified.md).
A filesystem object remains on its original backend until separately migrated.

Upgrading from 2.20.0 runs migrations 0160–0162 at startup. On large
databases, prebuild the [0160 indexes](https://github.com/penpot/penpot/blob/2.20.2/operations/2.20.0-unified.md#16-profile-deletion-indexes)
concurrently to avoid blocking writes. On busy installations, follow the
[file table procedure](https://github.com/penpot/penpot/blob/2.20.2/operations/2.20.1-file-table.md)
before deployment to control when 0161 takes an exclusive lock on `file`.

The old publication imports the Core LB pool. Plan a maintenance window
to move its consumers and retire that binding before replacing the old
elements. Preserve DNS settings and configure the external load balancer
before switching users. A legacy Realm HTTP route is no longer provisioned.

The node certificate is valid for one year. Monitor expiry. For a planned
rotation, create a separate empty directory under a root-owned parent.
On the node, run
`/usr/local/libexec/elementizer/penpot/ensure-tls.sh DIRECTORY DOMAIN app`
as root, using the internal TLS hostname for `DOMAIN`. Add the new public leaf
to the load balancer's trust alongside the old leaf first. Switch both
files on the persistent volume during maintenance, restart nginx through
the element service, rerun the publishing step and verify the new connection
before retiring old trust. A missing half of the pair or an expired
certificate fails validation. An image update never silently rotates trust.

## Before switching traffic

Build with `exordos build`. Verify HTTPS with the exported PEM and hostname,
check `/readyz` and confirm the IAM callback uses the browser origin. Open a
document in two sessions, upload and retrieve an image and check the private
bucket. Confirm exports and legacy assets work before switching users.
