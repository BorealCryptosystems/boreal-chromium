# Boreal Chromium 0.1.2

> [!WARNING]
> **Use Boreal only in an isolated test environment.** Boreal 0.1.2 enables
> Chromium's test-only MTC roots by default on Linux and Windows. A test
> issuer may be able to impersonate an HTTPS site and read or change its
> traffic. Keep personal data, passwords and everyday browsing out of Boreal.

Boreal is an experimental desktop build of Chromium for trying **Merkle Tree
Certificates (MTCs)** over TLS. It lets you see which trust anchors the browser
advertised, which certificate the server presented, and how the browser
verified it. The browser displays **Boreal 0.1.2**. Its underlying Chromium
version is **161.0.8219.0**.

This repository distributes [the Chromium patch](boreal-chromium-0.1.2.patch)
and [Windows packaging tools](packaging/windows/). The patch includes the
Linux packager, tests, public demo trust material and a detailed configuration
guide. Apply it to the pinned Chromium source tree described below.

## Download Boreal 0.1.2

See the [release and signature verification instructions](https://github.com/BorealCryptosystems/boreal-chromium/releases/tag/v0.1.2)
and the [changelog](CHANGELOG.md). Verify the signed checksums before installing.

| Platform | Installer | Compatibility |
| --- | --- | --- |
| Linux amd64 | [boreal_0.1.2-1_amd64.deb](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/v0.1.2/boreal_0.1.2-1_amd64.deb) | Headless startup and page rendering tested on Debian 11 and 12. |
| Windows x64 | [Boreal-0.1.2-x64.msi](https://github.com/BorealCryptosystems/boreal-chromium/releases/download/v0.1.2/Boreal-0.1.2-x64.msi) | Uninstall any earlier Boreal MSI first. The installer requires administrator privileges. |

Use a dedicated test profile. Chromium can update individual components, but
you must install new Boreal browser releases yourself.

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
| `ldp-mtc-demo.borealcryptosystems.com` | Separate HTTPS anchor for this exact distribution host only. |

The MTC issuer subject is the Trust Anchor ID `68084.1.2.1.1.1`. Its
`directoryName` alternative name is a display label. The demo leaf contains
both the common name and DNS SAN. The site authenticates its TLS handshake
with ML-DSA-87. The leaf signature field contains an MTC proof.

The browser does not install the demo roots in the user or system store.
Incognito and system network contexts do not receive the bundled demo roots.
This exclusion does not turn off Chromium’s test-only MTC roots.

**Network and privacy implications.** Eligible Trust Anchor IDs (TAIs) can be
sent to any site contacted by a regular profile. An ID can reveal which authority you
use. The distribution service sees the client's network address and, for
proof requests, a range of log entries. These HTTPS requests bypass proxies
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

For each online verification under this MTC issuer, Boreal downloads the
[complete DER certificate revocation list](https://ldp-mtc-demo.borealcryptosystems.com/issuer.crl)
without transmitting the certificate serial number. It checks the issuer,
signature, validity interval and serial against the list. If the list is
unavailable, stale or invalid, or the certificate is revoked, verification
fails. The verifier keeps the latest verified list in memory and rejects older
versions. Any demo verification with network fetches disabled, including a
standalone retry, needs a still-current list in the same verifier. A later
revocation does not terminate an existing TLS connection.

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
git apply --check ../boreal-chromium/boreal-chromium-0.1.2.patch
git apply ../boreal-chromium/boreal-chromium-0.1.2.patch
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
To run the focused network tests, build `net_unittests` in the same output
directory and run that executable with `--gtest_filter=Mtc*`.

### Packaging

- **Debian amd64.** Run
  `python3 chrome/installer/linux/debian/build_boreal.py out/Boreal out/packages`
  from `src/` with GN, Perl, `readelf`, `dpkg` and `dpkg-deb` available.
  The packager uses Chromium's dependency tools and sysroot metadata.
  It checks the distribution versions listed by Chromium and rejects a
  `libc6` dependency that falls below the GLIBC symbol versions required
  by the packaged binaries. To inspect the result, run
  `dpkg-deb -f out/packages/boreal_0.1.2-1_amd64.deb Version Depends`.
  The package installs `/usr/bin/boreal` and relies
  on unprivileged user namespaces for the sandbox. It installs no setuid
  helper and does not change the default browser.
- **Windows x64.** The native MSI targets `%ProgramFiles%\Boreal\Application`
  and adds a Start menu shortcut to `Borealchromium.exe`. Use the installed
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
  The resulting `Boreal-0.1.2-x64.msi` requires separate signing and validation.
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
