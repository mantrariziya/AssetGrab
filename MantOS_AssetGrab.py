import os
import json
import time
import requests
import argparse
import threading
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import List, Dict, Set

@dataclass
class Config:
    target_urls: List[str]
    model_exts: List[str]
    wait_seconds: int
    output_dir: str
    max_workers: int
    headless: bool
    timeout: int
    custom_headers: Dict[str, str]
    
    @classmethod
    def load_from_file(cls, config_path: str):
        with open(config_path, 'r') as f:
            data = json.load(f)
        return cls(**data)
    
    def save_to_file(self, config_path: str):
        with open(config_path, 'w') as f:
            json.dump(self.__dict__, f, indent=2)

DEFAULT_CONFIG = Config(
    target_urls=["https://buildcores.com/"],
    model_exts=[".glb", ".gltf", ".bin", ".ktx2", ".draco", ".fbx", ".obj", ".dae", ".3ds", ".ply"],
    wait_seconds=40,
    output_dir="3d_models",
    max_workers=4,
    headless=False,
    timeout=120,
    custom_headers={}
)

def sanitize_filename(name: str, url: str = "") -> str:
    name = unquote(name.split("?")[0])
    base_name = os.path.basename(name) or "file"
    
    # Add domain prefix if multiple sites
    if url:
        domain = urlparse(url).netloc.replace('www.', '').replace('.', '_')
        base_name = f"{domain}_{base_name}"
    
    # Remove invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        base_name = base_name.replace(char, '_')
    
    return base_name

def download_file(url: str, out_dir: str, config: Config, source_url: str = "") -> bool:
    os.makedirs(out_dir, exist_ok=True)
    fname = sanitize_filename(url, source_url)
    path = os.path.join(out_dir, fname)
    
    # Skip if already exists
    if os.path.exists(path):
        print(f"[Skipped] {fname} (already exists)")
        return True
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Referer': source_url or url
    }
    headers.update(config.custom_headers)
    
    try:
        r = requests.get(url, stream=True, timeout=config.timeout, headers=headers, allow_redirects=True)
        r.raise_for_status()
        
        file_size = int(r.headers.get('content-length', 0))
        if file_size > 0:
            print(f"[Downloading] {fname} ({file_size:,} bytes)")
        
        with open(path, "wb") as f:
            downloaded = 0
            for chunk in r.iter_content(chunk_size=16384):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
        
        print(f"[[OK]] {fname} ({downloaded:,} bytes)")
        return True
    except Exception as e:
        print(f"[[X]] {fname}: {e}")
        return False

class ModelExtractor:
    def __init__(self, config: Config):
        self.config = config
        self.captured_urls: Dict[str, Set[str]] = {}
        self.lock = threading.Lock()
    
    def extract_from_site(self, url: str) -> Set[str]:
        print(f"\n[*] Processing: {url}")
        site_models = set()
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.config.headless,
                args=['--disable-blink-features=AutomationControlled', '--no-sandbox', '--disable-dev-shm-usage']
            )
            
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                viewport={'width': 1920, 'height': 1080},
                ignore_https_errors=True
            )
            
            page = context.new_page()
            
            def handle_response(response):
                try:
                    link = response.url
                    status = response.status
                    
                    if status == 200 and any(link.lower().endswith(ext) for ext in self.config.model_exts):
                        with self.lock:
                            site_models.add(link)
                            print(f"[+] Found: {os.path.basename(link)}")
                except Exception as e:
                    pass
            
            page.on("response", handle_response)
            
            try:
                page.goto(url, wait_until="networkidle", timeout=self.config.timeout * 1000)
                
                # Smart scrolling and interaction
                self._interact_with_page(page)
                
                time.sleep(self.config.wait_seconds)
                
            except Exception as e:
                print(f"[Error] {url}: {e}")
            finally:
                browser.close()
        
        return site_models
    
    def _interact_with_page(self, page):
        """Smart page interaction to trigger lazy loading"""
        try:
            # Scroll to bottom
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)
            
            # Scroll back to top
            page.evaluate("window.scrollTo(0, 0)")
            time.sleep(2)
            
            # Try clicking common 3D viewer buttons
            selectors = ['[class*="3d"]', '[class*="model"]', '[class*="view"]', 'canvas']
            for selector in selectors:
                try:
                    page.click(selector, timeout=1000)
                    time.sleep(1)
                except:
                    continue
                    
        except Exception:
            pass
    
    def extract_all(self) -> Dict[str, Set[str]]:
        for url in self.config.target_urls:
            models = self.extract_from_site(url)
            self.captured_urls[url] = models
        return self.captured_urls
    
    def download_all(self):
        all_urls = []
        for site_url, model_urls in self.captured_urls.items():
            for model_url in model_urls:
                all_urls.append((model_url, site_url))
        
        if not all_urls:
            print("\n[!] No 3D models found!")
            return
        
        print(f"\n[*] Downloading {len(all_urls)} models...")
        
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            futures = []
            for model_url, site_url in all_urls:
                future = executor.submit(download_file, model_url, self.config.output_dir, self.config, site_url)
                futures.append(future)
            
            success_count = sum(1 for future in futures if future.result())
        
        print(f"\n[*] Downloaded {success_count}/{len(all_urls)} files successfully")

def create_default_config():
    config_path = "config.json"
    if not os.path.exists(config_path):
        DEFAULT_CONFIG.save_to_file(config_path)
        print(f"[*] Created default config: {config_path}")
    return config_path

def main():
    parser = argparse.ArgumentParser(description="Advanced 3D Model Extractor")
    parser.add_argument("--config", "-c", help="Config file path", default="config.json")
    parser.add_argument("--url", "-u", help="Single URL to process")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--output", "-o", help="Output directory")
    
    args = parser.parse_args()
    
    # Load or create config
    if not os.path.exists(args.config):
        create_default_config()
    
    config = Config.load_from_file(args.config)
    
    # Override with command line args
    if args.url:
        config.target_urls = [args.url]
    if args.headless:
        config.headless = True
    if args.output:
        config.output_dir = args.output
    
    print(f"[*] 3D Model Extractor v2.0")
    print(f"[*] Target URLs: {len(config.target_urls)}")
    print(f"[*] Model Extensions: {', '.join(config.model_exts)}")
    print(f"[*] Output Directory: {config.output_dir}")
    
    # Create output directory
    os.makedirs(config.output_dir, exist_ok=True)
    
    # Extract models
    extractor = ModelExtractor(config)
    captured_urls = extractor.extract_all()
    
    # Save URLs to JSON
    json_path = os.path.join(config.output_dir, "extracted_urls.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json_data = {url: list(models) for url, models in captured_urls.items()}
        json.dump(json_data, f, indent=2)
    
    total_models = sum(len(models) for models in captured_urls.values())
    print(f"\n[*] Found {total_models} models from {len(config.target_urls)} sites")
    print(f"[*] URLs saved to: {json_path}")
    
    if total_models > 0:
        extractor.download_all()
    
    print("\n[*] Process completed!")

if __name__ == "__main__":
    main()
