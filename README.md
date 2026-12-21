<!--
Copyright 2026 Exordos marketplace contributors.
Licensed under the Apache License, Version 2.0.
-->

# Exordos Penpot

Exordos element wrapper for Penpot.

- Element name: `penpot`
- Farm element version: `2.19.6-rc+20261221191538.b724eb20`
- Release tag: `2.19.6`
- Farm status: `VERIFIED`
- Upstream archive: `https://github.com/penpot/penpot/archive/refs/tags/2.19.5.tar.gz`

The exported wrapping retains the original stamp version `2.19.5`.

The pinned source and Elementizer build plan are recorded in
`exordos/elementizer.json`. The repository contains the Exordos wrapping;
the build fetches the upstream application source.

## Build locally

Run from the repository root with the Exordos CLI and a public SSH key:

```sh
exordos build -i ~/.ssh/id_rsa.pub -f
```

The generated artifacts go under `output/`. The `-f` option rebuilds existing
output.

## Versioning and releases

The Exordos CLI derives the element version from Git. The release tag for this
version is `2.19.6`. For a future release,
tag the intended commit with the corresponding element version and push it.

## GitHub Actions

`.github/workflows/exordos-element.yml` uses the shared Exordos CI workflow.
It runs on pushes to branches other than `master`, on tags, and by manual
dispatch. Tag builds are marked as `latest`. Configure the repository secret
`PUSH_CFG` for publishing.
