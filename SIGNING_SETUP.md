# Free Code Signing & Softonic Resubmission Guide (SignPath.io + GitHub Actions)

This repository is pre-configured for **Stream Society** (`MIT License`, hardened `--onedir` + Inno Setup 6 installer, Windows PE version info, UAC `asInvoker` manifest, and GitHub Actions CI).

## 1. Local Installer Build
Run in PowerShell:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Build-Release.ps1
```
Outputs in `release\`:
- `release\StreamSociety\` — Clean `--onedir` build (no PyInstaller `--onefile` `%TEMP%` extraction)
- `release\StreamSociety-Setup-1.0.3.exe` — Inno Setup 6 installer for Softonic submission
- `release\StreamSociety-Portable-1.0.3.exe` — Single-file portable app (no `_internal` folder)
- `release\StreamSociety-win64-1.0.3.zip` — Portable `--onedir` archive (for itch.io)

> **Important**: Any locally built `.exe` on a machine without a trusted CA certificate is unsigned and will still be rejected by Softonic until signed by a verifiable Certificate Authority (CA).

## 2. Sign for Free via SignPath.io (Open Source Tier)
1. **Push this folder to a public GitHub repository** (notice `.gitignore` already keeps `.venv/`, `desktop/profile/`, `desktop/config.json`, and local `.exe` files untracked):
   ```powershell
   git init
   git add .
   git commit -m "Initial Stream Society public release"
   ```
   Create a public repo on GitHub and push `main`.
2. **Apply to SignPath Open Source Foundation**:
   - Visit `https://signpath.org/open-source` (or `signpath.io`) and apply using your public GitHub repository link.
   - SignPath verifies that your project has an OSI-approved license (`LICENSE` -> MIT), builds cleanly on **GitHub-hosted runners** (`windows-latest` in `.github/workflows/release.yml`), and distributes free open-source software.
3. **Configure SignPath + GitHub Secrets/Variables**:
   - Install the **SignPath GitHub App** on your repository.
   - In SignPath dashboard, create a **Project** linked to your GitHub repo, an **Artifact Configuration** covering `.exe` files, and a **Signing Policy** (`release-signing`) restricted to `refs/tags/v*` or trusted triggers.
   - In GitHub **Settings -> Secrets and variables -> Actions**:
     - Add Secret: `SIGNPATH_API_TOKEN`
     - Add Variable: `SIGNPATH_ORG_ID`
     - Add Variable: `SIGNPATH_PROJECT_SLUG`
4. **Build, Sign & Release Automatically**:
   - Tag and push a release:
     ```powershell
     git tag v1.0.3
     git push origin v1.0.3
     ```
   - GitHub Actions builds `StreamSociety-Setup-1.0.3.exe` on `windows-latest`, submits it to SignPath, attaches the CA-signed installer to your GitHub Release, and stores it in the workflow artifacts.
5. **Final Check Before Uploading to Softonic**:
   - Download the signed `StreamSociety-Setup-1.0.3.exe` from your GitHub Release.
   - Verify signature in PowerShell (`Get-AuthenticodeSignature .\StreamSociety-Setup-1.0.3.exe` -> `Status : Valid`).
   - Upload the signed installer to `virustotal.com`; if any niche AV engine still reports a false positive, submit that signed `.exe` to that AV vendor's false-positive portal first, then upload the signed installer to Softonic.

## 3. Alternative Local Signing (If Using Azure Trusted Signing / Certum / Commercial Cert)
Install Windows SDK Signing Tools if needed, then sign locally:
```powershell
.\Sign-Release.ps1 -Thumbprint "<YOUR_CA_CERT_THUMBPRINT>"
```
