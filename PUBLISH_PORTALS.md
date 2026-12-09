# Publishing Stream Society to SourceForge & itch.io

Both SourceForge and itch.io accept free open-source Windows apps without a paid CA code-signing certificate.

---

## Option A — itch.io (`https://itch.io/game/new`)
1. Sign in at `https://itch.io` and open **`https://itch.io/game/new`**.
2. Fill in the page fields:
   - **Title**: `Stream Society`
   - **Project URL**: `stream-society`
   - **Classification**: `Tool` *(or `Other`)*
   - **Kind of project**: `Downloadable`
   - **Pricing**: `No payments` *(Free)*
   - **Cover image**: `desktop\app_logo.png`
3. Under **Uploads -> Upload files**:
   - Upload **`release\StreamSociety-win64-1.0.3.zip`** *(for itch.io app integration—contains `.itch.toml`, `StreamSociety.exe.config`, and `_internal\`)* or **`release\StreamSociety-Portable-1.0.3.exe`** *(single-file portable EXE with zero extra folders)*.
   - Check **Windows** platform.
   - *(Optional)* Also upload **`release\StreamSociety-Setup-1.0.3.exe`** as an installer download (`Check: Windows` / `Executable`).
4. Add a clear note in Description:
   > Open-source Windows app (`MIT License`). Currently unsigned—if Windows Defender SmartScreen shows "Unknown publisher", click **More info -> Run anyway**, or build from source at `https://github.com/Devplay9847/SocialSociety`.

*(If you install itch.io `butler`, you can also push updates directly via `butler push release\StreamSociety <username>/stream-society:windows`.)*

---

## Option B — SourceForge (`https://sourceforge.net/p/import_project/github/`)
### Fast Import From GitHub:
1. Sign in to SourceForge and open **`https://sourceforge.net/p/import_project/github/`**.
2. Authorize GitHub and import **`Devplay9847/SocialSociety`** (imports source history and metadata automatically).
3. Go to your SourceForge project **Files** tab, create folder `v1.0.3`, and upload:
   - **`release\StreamSociety-Setup-1.0.3.exe`** *(single-file Windows installer — recommended default download)*
   - **`release\StreamSociety-Portable-1.0.3.exe`** *(single-file portable app — no `_internal` folder or extra files)*
   - **`release\StreamSociety-win64-1.0.3.zip`** *(portable `--onedir` archive)*
   - **`release\SHA256SUMS.txt`**
