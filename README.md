# MantOS AssetGrab

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Network_Interceptor-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![Requests](https://img.shields.io/badge/Requests-Threaded_Download-059669?style=for-the-badge&logo=python&logoColor=white)](https://requests.readthedocs.io/)

A Python CLI and Playwright-powered 3D asset extractor that intercepts network responses on interactive web pages to detect and multi-thread download `.glb`, `.gltf`, `.bin`, `.ktx2`, `.draco`, `.fbx`, `.obj`, `.dae`, `.3ds`, and `.ply` files cleanly.

![MantOS AssetGrab Preview](screenshots/preview.png)

---

## Features

| Feature | Description | Status |
|---|---|---|
| Network Asset Sniffer | Launches Chromium via Playwright (`networkidle` + auto-scroll & viewer clicks) and captures `200 OK` 3D model URLs. | Complete |
| Multi-Format Filter | Supports `.glb`, `.gltf`, `.bin`, `.ktx2`, `.draco`, `.fbx`, `.obj`, `.dae`, `.3ds`, and `.ply` (configurable via `config.json`). | Complete |
| Parallel Downloader | Downloads captured assets concurrently via `ThreadPoolExecutor` with duplicate skip and sanitized domain-prefixed filenames. | Complete |
| JSON Export & CLI Flags | Saves all captured URLs to `extracted_urls.json` and supports `--url`, `--config`, `--headless`, and `--output`. | Complete |

---

## Project Structure

```text
MantOS AssetGrab/
├── MantOS_AssetGrab.py                    # CLI & Playwright extractor source
├── LICENSE                                # MIT License
├── README.md
├── requirements.txt
├── MantOS - AssetGrab Setup.exe           # Windows installer
├── assets/
│   └── icons/
│       └── my_icon.ico
└── docs/
    ├── HOW_TO_USE.txt
    └── LICENSE.txt
└── screenshots/
    └── preview.png
```

---

## Getting Started

1. Clone the repository:
   ```bash
   git clone https://github.com/mantrariziya/AssetGrab.git
   cd AssetGrab
   ```
2. Install dependencies & Playwright browser:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
3. Run the extractor:
   ```bash
   python MantOS_AssetGrab.py --url https://example.com --headless --output downloads
   ```
4. Optional (Windows): Install directly via `MantOS - AssetGrab Setup.exe`.

---

## Author

Mantra Riziya

[![Portfolio](https://img.shields.io/badge/Portfolio-mantos.in-22D3EE?style=flat&logo=googlechrome&logoColor=white)](https://mantos.in)
[![GitHub](https://img.shields.io/badge/GitHub-mantrariziya-181717?style=flat&logo=github)](https://github.com/mantrariziya)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-mantra--riziya-0A66C2?style=flat&logo=linkedin)](https://linkedin.com/in/mantra-riziya-7aa1752b6)
[![Email](https://img.shields.io/badge/Email-riziyamantra@gmail.com-D14836?style=flat&logo=gmail)](mailto:riziyamantra@gmail.com)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

