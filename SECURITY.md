# Security policy for sknyRF

## Report a vulnerability

Keep technical details private until the maintainers have had a chance to review the report.

1. Sign in to GitHub and open the [Security tab](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/security). If **Report a vulnerability** is available, use it to send a private report.
2. If the button is missing, [open a public issue](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/issues/new) titled **Private security contact requested**. Use only this message in the body — “Please arrange a private channel for a security report.” Wait for a repository maintainer to confirm the channel before sharing details.

Public issues, discussions and pull requests are visible to everyone. Keep reproduction steps, sample files, scan data and logs out of those channels. Never send credentials or private keys.

## Scope and versions

| Component | Where to report problems |
| --- | --- |
| v1 Python simulator and reconstruction of saved scans | Report security issues against the latest code on `main`. Include the commit you tested. |
| v2 live capture with AD9363 and libiio | Report security concerns privately, even while this feature is experimental. Hardware operation is unverified. |
| Older snapshots or modified copies | Identify the revision and any local changes. Separate fixes for older revisions are not guaranteed. |

For ordinary print fit, assembly or simulation questions, use [Discussions](https://github.com/SknyP3t3/SKNY-LABS-Microwave-SAR-Scanner-Rail-sknyRF-/discussions). If a distributed file could compromise a user’s system, follow the private reporting steps above.

## What to include privately

- The affected file, commit or version, operating system, Python version and relevant dependency versions.
- The command or workflow involved, such as `--sim`, `--reconstruct` or `--live`.
- What you expected, what happened and who could be affected.
- Minimal steps to reproduce with synthetic data. Redact device addresses, personal paths and identifiers. Describe potentially harmful attachments before sending them.

Only test with equipment and data you own or have permission to use. A hardware test is unnecessary for reporting a suspected issue.

## Review and disclosure

Use the private thread for follow-up questions and coordination on fixes or disclosure. This project has no guaranteed response or patch timeline. If a report already contains sensitive information, avoid repeating it in public.

## Using the scanner

Run the simulator in a dedicated Python environment without administrator privileges. Use trusted `.npz` files for reconstruction. For experimental live capture, verify that `--uri` points to your own intended device on a trusted network.
