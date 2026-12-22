# Boreal Chromium 0.1.3

> [!WARNING]
> **Use Boreal only in an isolated test environment.** Boreal 0.1.3 enables
> Chromium's test-only MTC roots by default on Linux and Windows. A test
> issuer may be able to impersonate an HTTPS site and read or change its
> traffic. Keep personal data, passwords and everyday browsing out of Boreal.

Boreal is an experimental desktop build of Chromium for trying **Merkle Tree
Certificates (MTCs)** over TLS. It lets you see which trust anchors the browser
advertised, which certificate the server presented, and how the browser
verified it. The browser displays **Boreal 0.1.3**. Its underlying Chromium
version is **161.0.8219.0**.

This repository distributes [the Chromium patch](boreal-chromium-0.1.3.patch)
and [Windows packaging tools](packaging/windows/). The patch includes the
Linux packager, tests, public demo trust material and a detailed configuration
guide. Apply it to the pinned Chromium source tree described below.

## Download Boreal 0.1.3

| Platform | Installer | OpenPGP signature |
| --- | --- | --- |
| Windows x64 | [Boreal-0.1.3-1-x64.msi](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/0.1.3-1/Boreal-0.1.3-1-x64.msi) | [MSI signature](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/0.1.3-1/Boreal-0.1.3-1-x64.msi.asc) |
| Linux amd64 | [boreal_0.1.3-1_amd64.deb](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/v0.1.3/boreal_0.1.3-1_amd64.deb) | [Debian package signature](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/v0.1.3/boreal_0.1.3-1_amd64.deb.asc) |

Follow the verification instructions for
[Windows](https://github.com/BorealCryptosystems/boreal-chromium/releases/tag/0.1.3-1#verify-your-download)
or [Linux](https://github.com/BorealCryptosystems/boreal-chromium/releases/tag/v0.1.3#verify-your-download)
before installing. The Windows installer also carries a timestamped
Authenticode signature from **12108534 Canada inc.**

Version 0.1.3 supports the public demo's new revocation service. Earlier
builds expect a different transport configuration. See the
[changelog](CHANGELOG.md) for changes and test coverage.

Use a dedicated test profile. Chromium can update individual components, but
you must install new Boreal browser releases yourself.

If Windows Installer reported error 2870, close setup and use the revised
0.1.3-1 MSI above. An existing working 0.1.3 installation needs no update.
On Windows, uninstall any earlier Boreal MSI first. Full setup identifies
the experimental browser and Start menu shortcut, lets you choose a directory
under 64-bit Program Files and reports the outcome. Installation is per
machine and requires administrator approval. Silent installation uses the
default Boreal folder. Windows Installer manages the cached package for
maintenance and removal.

## Chromium MTC settings

`chrome://flags/#verify-mtcs` and `chrome://flags/#test-root-store` both
default to enabled. To exclude Chromium's test-only MTC roots, set
**Enable Test-only MTC Root Store (UNSAFE)** to **Disabled** and relaunch
Boreal. This setting applies to the browser, independently of Boreal's
bundled demo policy. It does not change the operating system's trust store.

Chromium checks for MTC metadata updates automatically. To request a check
manually, open `chrome://components`, find
**PKI Metadata Fastpush** and select **Check for update** if available.
Check the component status after the request. This updates Chromium's
metadata separately from the demo's LDP checkpoints and revocation list.
The component version changes independently of the browser version. See
[the 0.1.2 test results](CHANGELOG.md#validation) for the scope of the checks.

## Try the public demo

1. Start Boreal in a regular profile without MTC command-line options.
2. Click **Home** to open [the MTC demo](https://mtc-demo.borealcryptosystems.com/).
   Existing explicit home page preferences take precedence.
3. Open **MTC diagnostics** from the bookmarks bar or enter
   `chrome://mtc-internals/`. Choose **Standalone**, click **Open demo**,
   then return to **TLS connections** and click **Refresh snapshot**.
4. Repeat with **Landmark-relative**. Compare the verified representation,
   the advertised IDs and the two quorum fields. Select **Automatic** to
   restore normal negotiation. A forced selection rejects the other proof
   and disables the automatic standalone retry. The selection applies to
   new connections to the demo on port 443 in this network context. It
   does not persist across browser restarts or affect other subscribers.

The bookmark is added once per regular profile. Removing it is respected.
Home and bookmark defaults do not change session restore or the new tab page.

### Trust for ACME subscribers

The service uses the ACME directory
[`boreal-mtc-09`](https://acme-mtc-demo.borealcryptosystems.com/acme/boreal-mtc-09/directory).
It validates control of public DNS names with HTTP-01 or DNS-01. An MTC-aware
ACME client must authenticate the directory separately. The browser does not
enrol a site or install the ACME service root into the operating system.

| Identity | Purpose |
| --- | --- |
| `borealcryptosystems-demo-v1 Root CA` | Offline ML-DSA-87 signer of the MTC issuer. It is not a general-purpose browser anchor. |
| `borealcryptosystems-demo-v1 MTC CA` | Pinned ML-DSA-44 MTC issuer. Valid MTC server certificates are accepted for matching subscriber DNS names, including other ACME accounts. |

The MTC issuer subject is the Trust Anchor ID `68084.1.2.1.1.1`. Its
`directoryName` alternative name is a display label. The demo leaf contains
both the common name and DNS SAN. The site authenticates its TLS handshake
with ML-DSA-87. The leaf signature field contains an MTC proof.

The browser does not install the demo issuer in the user or system store.
Incognito and system network contexts do not receive the bundled demo issuer.
This exclusion does not turn off Chromium’s test-only MTC roots.

**Network and privacy implications.** Eligible Trust Anchor IDs (TAIs) can be
sent to any site contacted by a regular profile. An ID can reveal which authority you
use. The distribution service sees the client's network address and, for
proof requests, a range of log entries. These requests bypass proxies
and caches, omit credentials and reject redirects. The demo policy does not
poll the LDP service periodically. Chromium's component updater runs separately.

### Stop advertising the demo IDs

To opt out in one regular profile, save the [public demo issuer](boreal-mtc-09.der).
Its DER SHA-256 fingerprint is
`4bd865e025ca765e9144fb4e69c5998f3e69f8d20ebf2009b7d209efc03b0ea1`.
In `chrome://certificate-manager`, import it under **Custom** → **Distrusted
Certificates** if your administrator allows imports. Restart the profile and
check that the CA and group are no longer eligible in `chrome://mtc-internals`.
This blocks the bundled issuer for all subscribers. Leave the operating system trust store unchanged.
A personal MTC policy also replaces the bundled policy for its entire browser
process.

### Revocation checks

The regular demo profile requires an MTC from the bundled issuer for
`mtc-demo`, `acme-mtc-demo`, `mirror-mtc-demo` and `ldp-mtc-demo` under
`borealcryptosystems.com`. The site supports standalone and landmark-relative
certificates. Each of the three services must present a standalone MTC with
an ML-DSA-87 key, an exact DNS SAN and the required CA and mirror signatures.
There is no separate transport root or conventional certificate fallback for
these names. Other subscribers retain their normal name and trust checks.

For each online verification under this issuer, Boreal sends a GET to
`http://ldp-mtc-demo.borealcryptosystems.com/issuer.crl` on port 80. Only
this internal request uses the fixed HTTP exception. It sends no certificate
serial, credentials or cookies. It rejects redirects and private destinations,
bypasses proxies and the HTTP cache, and requires HTTP 200 with
`application/pkix-crl` and a complete DER CRL of at most 3,144,960 bytes.

Boreal checks the issuer, authority key identifier, extensions, CRL number,
ML-DSA-44 signature, time interval and target serial. The profile stores the
highest authenticated number, `thisUpdate` and the SHA-256 of the signed
`TBSCertList` for this issuer. A new signature over the same content is valid.
An older number or time, conflicting content at the same number, an unreadable
record or a missing record in an initialized issuer directory blocks acceptance.
The record survives restarts. It cannot replace an online check.

An observer can see or block the HTTP request and can replay a still-current
list until this profile has observed a newer one. A new profile or loss of all
local state resets that protection. Time checks depend on the system clock.
A revoked serial, expiry or failed download blocks verification. Existing TLS
connections are not terminated by a subsequent revocation.

Proofs use only `https://ldp-mtc-demo.borealcryptosystems.com/mtc/1/ldp`
with the requested subtree range. The TLS connection uses the validated,
still-current CRL in memory and disables recursive certificate fetches.
A network-disabled standalone retry also needs this verified snapshot.
Boreal separately verifies the LDPA0001 response, checkpoint signatures,
freshness and binding to the requested interval. A trusted TLS connection
alone cannot authenticate a checkpoint.

See [RFC 5280, sections 5 and 8](https://www.rfc-editor.org/rfc/rfc5280#section-5),
[RFC 2585, section 3](https://www.rfc-editor.org/rfc/rfc2585#section-3),
[MTC-09, sections 7, 8 and 12.7](https://datatracker.ietf.org/doc/html/draft-ietf-plants-merkle-tree-certs-09#section-7)
and [LDP-00, section 4](https://datatracker.ietf.org/doc/html/draft-ietf-plants-mtc-ldp-00#section-4).

## What changes in Chromium

Boreal extends Chromium's built-in certificate verifier, TLS sockets and
per-profile network service. The browser still checks the certificate path,
host name, validity and inclusion proof. Advertising an ID does not grant
trust.

- **Standalone.** The CA ID tells a server it can send a self-contained
  [MTC-09](https://datatracker.ietf.org/doc/html/draft-ietf-plants-merkle-tree-certs-09)
  proof. The demo requires ML-DSA-44 cosignatures from both the CA and its
  mirror.
- **Landmark-relative.** A landmark is an authenticated view of part of an
  issuance log. While the configured landmark is current, Boreal also offers
  its group ID through [TLS Trust Anchor Identifiers](https://datatracker.ietf.org/doc/html/draft-ietf-tls-trust-anchor-ids-08).
  The server can select a smaller proof. The bundled interval is a
  consistency pin. Boreal verifies relative proofs under this policy with
  a signed LDP checkpoint. A personal policy can provide trusted local
  subtrees to verify a matching interval without a download.
- **Proof retrieval.** Otherwise, Boreal can fetch a consistency proof for
  the exact source interval from an approved Landmark Distribution Point
  (LDP). A certificate cannot add a trusted signer or authorize a new
  endpoint. The HTTPS connection used to fetch a proof must verify without
  another proof request. A separately verifiable standalone MTC can serve
  that connection, even on the same host.
- **Recovery.** A network outage fetching a missing proof can prompt one
  new TLS connection requesting only the same CA ID, if the server advertised
  that ID in `EncryptedExtensions`. The new certificate must verify
  independently and pass revocation checks. A malformed proof, bad signature,
  name mismatch or revocation does not authorize this retry.

### Wire compatibility

Boreal implements a **proposed amendment** to
[LDP-00](https://datatracker.ietf.org/doc/html/draft-ietf-plants-mtc-ldp-00).
It accepts responses marked `LDPA0001`. Each cosigner timestamps its own
signature, so the CA and mirror can sign asynchronously. All signatures must
refer to the same log view, tree size and root. The verifier checks freshness
for each signature and enforces the configured quorum.

The active-landmark list uses the [C2SP MTC-TLOG](https://c2sp.org/mtc-tlog)
profile. The `ldpBaseURIs` extension uses an explicitly configured experimental
OID. The MTC-09 certificate format is unchanged. A server implementing only
the original LDP-00 response format cannot supply proofs to this client.

## Use your own CA

For ordinary TLS roots, use `chrome://certificate-manager`. Adding a
conventional root does not require an MTC policy. You can run a private MTC
authority independently of the demo CA and its distribution service.

1. Choose a separate user-data directory. Open that profile and import the
   exact MTC CA certificate as a trusted authority in
   `chrome://certificate-manager`. Verify its fingerprint through an
   authenticated channel. A matching subject or CA ID alone is insufficient.
2. Obtain a policy and a signed, complete DER CRL from your operator. The
   policy binds the certificate, log, signer keys, quorum, permitted LDP
   endpoints and any out-of-band landmark. It cannot install a trusted root.
3. Close all processes using that profile. Restart with the same user-data
   directory and both files, then inspect the policy digest, anchor status
   and CRL expiry in `chrome://mtc-internals`.

Linux with the Debian package installed

```sh
boreal --user-data-dir="$HOME/boreal-profile" \
  --mtc-ldp-policy="$HOME/boreal-policy/policy.json" \
  --mtc-crl="$HOME/boreal-policy/current.crl"
```

Windows PowerShell with the x64 MSI installed

```powershell
& "$env:ProgramFiles\Boreal\Application\Borealchromium.exe" `
  --user-data-dir="$env:LOCALAPPDATA\Boreal\Private" `
  --mtc-ldp-policy="$env:USERPROFILE\boreal-policy\policy.json" `
  --mtc-crl="$env:USERPROFILE\boreal-policy\current.crl"
```

The `--mtc-ldp-policy` switch replaces the demo policy and both bundled
roots for the browser process, even if the file is invalid. The browser
does not fetch the demo CRL in this mode. The local CRL verifier currently
requires an **ML-DSA-44 CA**. A single CRL covers only its own issuer.
Replace the list before `nextUpdate` and restart after changing either file.
New revocations remain invisible to this profile until it loads a new list.

Use protected absolute paths. Linux rejects symlinks and group- or
world-writable path components. Windows requires a local fixed drive,
restrictive access controls and no reparse points. See
`docs/mtc_ldp_private_policy.md` in the patched source tree for the complete
path rules, canonical JSON schema, size limits and supported algorithms.
The Debian package also installs it as `/usr/share/doc/boreal/mtc.md`.

## Read the diagnostics

The local page reports the policy fingerprint, signer roles and public key
fingerprints, log and landmark coverage, and TAI eligibility. Connection
details separate configured IDs, observed ClientHello values, server
advertisements and the first certificate entry marker. They include the
received chain when available, the source range, revocation status and TLS
result. The summary identifies the verified proof independently of the
current selector. A relative proof without certificate cosignatures shows
**Not applicable** for that quorum. The checkpoint quorum and each verified
LDPA0001 cosigner timestamp appear separately in UTC and Unix seconds.

Compare the **Leaf DER (bytes)** values in two connections to the same site.
The size includes the received proof after any certificate decompression.
It excludes the rest of the chain, TLS framing, entry extensions and LDP
traffic. Each retained chain entry also has its own DER size.

**TLS key exchange group** and **Server CertificateVerify** show BoringSSL
names and TLS codes for a completed TLS 1.3 handshake. The first describes
key establishment, the second the server signature over the handshake.
Neither is the issuer signature or an LDP cosignature. A resumed connection
without a new certificate does not reuse the previous size or signature
scheme as fresh evidence.

The collector retains up to 16 records in memory for five minutes per
regular network context. A record describes one TLS handshake. A page can
reuse a connection, and a resumed session can reverify a cached certificate
without receiving it again. A compressed certificate message can leave the
marker unobserved. Overrides and ignored errors do not establish a verified
MTC result. QUIC is outside this diagnostic view.

When testing private browsing, open the site in an actual Incognito tab.
In this Chromium revision, the headless command handler for `--dump-dom`
creates a target in the default context, even with `--incognito`. For
automated comparisons, select the intended browser context explicitly.

## Build from source

Use a dedicated Chromium checkout and the matching `depot_tools` setup.
Follow Chromium's `docs/linux/build_instructions.md` or
`docs/windows_build_instructions.md` for dependencies and checkout steps.
On Windows, use the local Visual Studio 2026 C++ toolchain, MFC/ATL and the
Windows SDK versions specified there. Keep Linux and Windows checkouts
separate.

Place this repository in `boreal-chromium/` beside Chromium's `src/`.
From `src/` in a clean checkout, synchronize to the exact base revision
before applying the patch. The following commands assume that revision
is available in your Git checkout.

```sh
git checkout --detach e1cd69c6f42a6f9ee68d8db172f3e56839bd1057
gclient sync --revision src@e1cd69c6f42a6f9ee68d8db172f3e56839bd1057
git apply --check ../boreal-chromium/boreal-chromium-0.1.3.patch
git apply ../boreal-chromium/boreal-chromium-0.1.3.patch
```

Run `gn args out/Boreal` in `src/` and save the following settings for an x64
non-component build.

```gn
target_cpu = "x64"
is_debug = false
is_component_build = false
```

On Linux, use the Debian Bullseye amd64 sysroot supplied by the pinned
Chromium checkout. Add this setting and leave the sysroot paths at their
defaults.

```gn
use_sysroot = true
```

If you previously built against host libraries, use a fresh output directory.
The sysroot sets the build target. At runtime, Boreal uses the system's glibc.

On Windows, add the following settings.

```gn
symbol_level = 0
blink_symbol_level = 0
v8_symbol_level = 0
chrome_pgo_phase = 0
```

Build the browser from `src/` with `autoninja -C out/Boreal chrome`.
Run `out/Boreal/chrome` on Linux or `.\out\Boreal\Borealchromium.exe` on Windows.
Build `net_unittests` and `services_unittests` in the same output directory.
For the focused tests, pass `"--gtest_filter=*Mtc*:*MTC*:CachingCertVerifierTest.*:SSLConfigServiceTest.*"`
to the first executable and `"--gtest_filter=*Mtc*:*MTC*:*CertNetFetcherURLLoader*"`
to the second. Run the network tests with a working loopback interface.

### Packaging

- **Debian amd64.** Run
  `python3 chrome/installer/linux/debian/build_boreal.py out/Boreal out/packages`
  from `src/` with GN, Perl, `readelf`, `dpkg` and `dpkg-deb` available.
  The packager uses Chromium's dependency tools and sysroot metadata.
  It checks the distribution versions listed by Chromium and rejects a
  `libc6` dependency that falls below the GLIBC symbol versions required
  by the packaged binaries. To inspect the result, run
  `dpkg-deb -f out/packages/boreal_0.1.3-1_amd64.deb Version Depends`.
  The package installs `/usr/bin/boreal` and relies
  on unprivileged user namespaces for the sandbox. It installs no setuid
  helper and does not change the default browser.
- **Windows x64.** The native MSI defaults to `%ProgramFiles%\Boreal\Application`.
  The full installer lets you edit the parent folder under 64-bit Program
  Files. It stores the path for repair and removal. Run
  `python packaging\windows\test_installer_ui.py` from this repository on
  Windows to check the dialogs, path validation and directory costing without
  installing the browser. Setup adds a Start menu shortcut to
  `Borealchromium.exe`. Use the installed
  shortcut to start Boreal. The MSI does not remove earlier versions.
  Uninstall an older Boreal MSI before installing this version.
  An administrative extraction (`msiexec /a`) is
  for inspecting or staging files. Its destination may lack the read and
  execute permissions that Windows AppContainer requires. Keep the sandbox
  enabled and use the standard installation directory.
  Use Python 3.11 or later and an unused staging directory. The staging tool
  reads `gen/chrome_component.runtime_deps` from the build output. From `src/`, run
  `python ..\boreal-chromium\packaging\windows\boreal_payload.py out\Boreal out\BorealStage`.
  This creates `payload/` and `unsigned.json`. The MSI builder requires a
  separately signed payload and an independently verified `verified.json`
  mapping the same relative paths to their final SHA-256 digests. Signing
  credentials and a signing service are outside this repository. Only after
  signing and verification, run
  `python ..\boreal-chromium\packaging\windows\build_boreal_msi_native.py out\BorealStage`.
  The resulting `Boreal-0.1.3-x64.msi` requires separate signing and validation.
  The published filename `Boreal-0.1.3-1-x64.msi` includes the packaging
  revision. The MSI ProductVersion and browser version remain 0.1.3.
  `check_boreal_admin_image.py` compares an extracted administrative image
  against the verified manifest. Packaging support alone does not establish
  Windows runtime compatibility.

## Maintenance and licensing

The bundled policy expires at **2027-12-31 23:59:59 UTC**. Landmark 6
expires at **2027-03-20 14:31:10 UTC**. At that point, Boreal stops offering
its group ID. A server can still send a standalone certificate if the CA ID
remains eligible. Updating bundled keys, roots or
landmarks requires rebuilding or switching to an explicit policy.

Track Chromium security updates separately. Rebase the patch onto an updated
upstream revision and repeat the browser, network and packaging checks before
distributing an updated build. The MSI does not install an update service.

Chromium's BSD-style license and third-party licenses continue to apply.
Retain the upstream `LICENSE`, applicable notices and file-level attributions
when redistributing source or binaries. Download `THIRD-PARTY-NOTICES.txt` and
`SBOM.spdx.json` from the release page. These builds display a sample page
at `chrome://credits`.
