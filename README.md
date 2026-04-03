# Fusion 360 — Batch Export

A free Fusion 360 add-in to batch export bodies from your active design to STL or STEP format.

## Features

- Select bodies manually in the workspace or add all visible at once
- Queue system — review what will be exported before running
- Export each body as an individual STL file with auto-numbered names
- Export all queued bodies as a single STEP file
- Output folder remembered between sessions

## Installation

1. Download the latest release (`FusionBatchExport.zip`)
2. Unzip it — you should get a `FusionBatchExport/` folder
3. Move that folder to your Fusion 360 add-ins directory:
   - **Windows:** `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\`
   - **Mac:** `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`
4. In Fusion 360: **Tools → Add-Ins → Add-Ins tab** → select `FusionBatchExport` → **Run**
5. To load automatically on startup, check **Run on Startup**

## Usage

1. Open a Fusion 360 design
2. Go to **Tools → Add-Ins** and click **Batch Export**
3. Select bodies in the viewport and click **+ Add selected to queue**, or use **Add all visible**
4. Set the output folder and base name
5. Click **▶ Export queue as STL** or **▶ Export queue as STEP**

## Repository Structure

```
Fusion360_BatchExport/
├── FusionBatchExport/            ← add-in (install this folder)
│   ├── FusionBatchExport.py
│   └── FusionBatchExport.manifest
├── FusionBatchExport.zip         ← release asset
├── README.md
├── LICENSE
└── .gitignore
```

## License

MIT — free to use, modify and distribute.
