# Changelog

## 0.1.3 (unreleased)

- The demo fetches a signed CRL over HTTP before authenticating the HTTPS
  landmark service. Only the fixed issuer CRL request uses this exception.
  Proofs still require HTTPS and an independent checkpoint check.
- The site, ACME directory, mirror and distribution service require the
  existing MTC issuer. The dedicated ECDSA transport root has been removed.
  The three services require standalone proofs, exact names and ML-DSA-87.
- A per-profile record rejects CRL rollback and conflicting lists across
  restarts. Online verification still needs a current signed list.
- Windows full setup describes the experimental browser, offers a directory
  under Program Files and distinguishes completion, cancellation and failure.
  The MSI cache, browser build settings and Chromium test-root defaults are
  unchanged.

## [0.1.2](https://github.com/BorealCryptosystems/boreal-chromium/releases/tag/v0.1.2) — 2026-12-21

Boreal remains an experimental browser based on Chromium 161.0.8219.0.
Use it only in an isolated test environment.

### Trust and privacy

- Linux and Windows now enable Chromium's test-only MTC root store by
  default. MTC verification is also enabled by default. A test issuer
  could impersonate an HTTPS site. To opt out of the test roots, set
  `chrome://flags/#test-root-store` to **Disabled** and relaunch.
- Chromium's PKI Metadata Fastpush component supplies MTC landmark data.
  The browser can advertise the corresponding Trust Anchor IDs to sites
  it contacts. Boreal's bundled demo policy has [separate trust and
  opt-out controls](README.md#stop-advertising-the-demo-ids).

### Installers

- The Debian package now uses Chromium's Bullseye amd64 sysroot. This
  removes the previous build host's glibc 2.43 requirement. The packager
  checks the glibc symbols required by the shipped binaries against the
  declared dependency.
- Both installers and the browser now report version 0.1.2. The Windows
  MSI leaves older installations in place. Uninstall the previous MSI
  before installing this one.

### Validation

- The Linux package started and rendered a test page in isolated Debian
  11 (glibc 2.31) and Debian 12 (glibc 2.36) environments. All 72 focused
  network tests and four Debian packaging tests passed.
- On Debian 12, a fresh profile downloaded Fastpush `10.4979.4848` from
  Chromium's update service. The component and publisher signatures were
  verified. After restart, a TLS ClientHello contained all six expected
  landmark IDs and the connection succeeded. This check covered metadata
  use during negotiation. It did not test a server presenting an MTC.
- The Windows MSI passed Authenticode verification and seven administrative
  image tests. Fastpush installation and use on Windows remain unverified.

## [0.1.1](https://github.com/BorealCryptosystems/boreal-chromium/releases/tag/v0.1.1) — 2026-12-20

Updated the release metadata and OpenPGP signing identity. The Windows
and Linux installers were unchanged and displayed Boreal 0.1.
