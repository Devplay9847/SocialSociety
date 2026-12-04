# Code Signing Policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## Team Roles & Responsibilities

| Role | GitHub Account | Name | Responsibilities |
|---|---|---|---|
| **Committers / Reviewers** | `@Devplay9847` | Devendra Kumar | Authoring, reviewing, and merging source code into protected release branches |
| **Approvers** | `@Devplay9847` | Devendra Kumar | Reviewing build provenance and authorizing release signing requests on SignPath |

All committers, reviewers, and approvers enforce multi-factor authentication (MFA) on both GitHub and SignPath.

## Build & Signing Provenance

Official Windows release binaries and installers (`StreamSociety-Setup-*.exe`) are built transparently from public source on GitHub-hosted Windows runners using [`.github/workflows/release.yml`](.github/workflows/release.yml). Only tagged releases built from verified repository commits are submitted to the SignPath `release-signing` policy.

## Privacy Policy

This program runs locally on your desktop and loads YouTube (`https://www.youtube.com`) inside a local Microsoft Edge WebView2 browser session when you stream or browse videos, and listens strictly on `127.0.0.1:48621` for optional local communication with the companion Chrome extension.

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it (such as navigating to YouTube or opening the optional support link `https://buymeacoffee.com/devendranic`). It collects no telemetry, analytics, or crash reports.

## Source & License

- **Repository**: https://github.com/Devplay9847/SocialSociety
- **License**: [MIT License](LICENSE)
- **Author**: Devendra Kumar
