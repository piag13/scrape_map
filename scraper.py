import re
import time
import json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


class GoogleMapsExtractor:
    """Trích xuất dữ liệu từ Google Maps tối ưu & sạch"""
    
    # Cấu hình constants
    VIEWPORT = {"width": 1920, "height": 1080}
    SCROLL_COUNT, SCROLL_DELAY = 4, 0.5
    PAGE_LOAD_DELAY, REQUEST_DELAY = 1.0, 1.0
    
    # Selectors (fallback chain)
    RATING_SEL = [
        ".MW4etd", ".fontDisplayLarge",
        "span[aria-label*='sao']", "span[aria-label*='star']",
        "[aria-label*='sao']", "[aria-label*='star']",
        "span.jR8Lae", "span.fontBodyMedium",
    ]
    
    ADDRESS_SEL = [
        "div.W4Efsd:nth-of-type(2) span.W4Efsd",
        "div.W4Efsd span.W4Efsd", "div.W4Efsd",
        "button[data-item-id='address']",
        "[data-item-id='address']",
        "span.fontBodyMedium", "div.fontBodyMedium",
    ]
    
    # Regex patterns
    PATTERNS = {
        "number": r'[\d.]+',
        "rating": r'\d+[,.]\d+',
        "bracket": r'\(\d+\)',
        "price": r'[\d\-\.\s]*[₫$]+',
        "leading": r'^\d+[\-\s]*\d*[\s]*',
        "dot": r'·+',
    }
    
    SHOP_TYPES = r'\s*(Tiệm bánh|Nhà hàng|Cửa hàng|Quán|Spa|Gym|Cà phê|Restaurant|Shop|Store)\s*$'
    
    def __init__(self, headless=False):
        self.headless = headless
        self.results = []
    
    def _get_number(self, text):
        """Trích số từ text"""
        m = re.search(self.PATTERNS["number"], text)
        return m.group(0) if m else ""
    
    def _get_rating(self, elem):
        """Lấy rating từ element"""
        if not elem:
            return ""
        
        # Thử text
        rating = self._get_number(elem.get_text(strip=True))
        if rating:
            return rating
        
        # Thử aria-label
        return self._get_number(elem.get("aria-label", ""))
    
    def _find_rating(self, container):
        """Tìm rating trong container"""
        for sel in self.RATING_SEL:
            rating = self._get_rating(container.select_one(sel))
            if rating:
                return rating
        return ""
    
    def _find_address_from_selectors(self, container):
        """Tìm địa chỉ từ selectors"""
        for sel in self.ADDRESS_SEL:
            elem = container.select_one(sel)
            if not elem:
                continue
            
            # Thử aria-label
            aria = elem.get("aria-label", "")
            if "Địa chỉ" in aria or "Address" in aria:
                addr = aria.replace("Địa chỉ: ", "").replace("Address: ", "").strip()
                if addr:
                    return addr
            
            # Thử text
            text = elem.get_text(strip=True)
            if len(text) > 10 and not re.match(r"^[\d.]+", text):
                return text
        
        return ""
    
    def _find_address_from_all_text(self, container):
        """Tìm địa chỉ từ toàn bộ text container"""
        parts = container.get_text(separator=" | ", strip=True).split(" | ")
        for part in parts:
            if (len(part) > 15 and 
                not re.match(r"^[\d.]+", part) and 
                any(c.isdigit() for c in part)):
                return part
        return ""
    
    def _clean_address(self, addr):
        """Làm sạch địa chỉ"""
        # Loại bỏ numbers & symbols
        for key in ["rating", "bracket", "price", "dot", "leading"]:
            addr = re.sub(self.PATTERNS[key], '', addr)
        
        # Tách từ " - "
        if ' - ' in addr:
            addr = addr.split(' - ', 1)[-1]
        
        # Bỏ tên shop ở đầu nếu không có số trong 20 ký tự đầu
        if not re.search(r'\d', addr[:20]):
            m = re.search(r'\d+', addr)
            if m:
                addr = addr[m.start():]
        
        # Bỏ loại cửa hàng ở cuối
        addr = re.sub(self.SHOP_TYPES, '', addr, flags=re.IGNORECASE)
        
        # Làm sạch whitespace
        return re.sub(r'\s+', ' ', addr).strip('·, ').strip()
    
    def _extract_container(self, container, keyword):
        """Trích xuất thông tin từ container"""
        try:
            rating = self._find_rating(container)
            address = (self._find_address_from_selectors(container) or 
                      self._find_address_from_all_text(container))
            
            if not address:
                return False
            
            address = self._clean_address(address)
            self.results.append({
                "Từ khóa": keyword,
                "Địa chỉ": address,
                "Rating": rating or "N/A"
            })
            
            print(f"  ✓ {address} | {rating or 'N/A'}⭐")
            return True
        except Exception as e:
            print(f"  ✗ Lỗi: {str(e)[:30]}")
            return False
    
    def _scroll_page(self, page):
        """Scroll trang để load kết quả"""
        for _ in range(self.SCROLL_COUNT):
            try:
                page.evaluate(
                    "document.querySelector('.m6QErb[role=\"main\"]')"
                    ".scrollTop += 2000"
                )
                page.wait_for_timeout(int(self.SCROLL_DELAY * 1000))
            except:
                pass
    
    def _close_popup(self, page):
        """Đóng popup xác nhận"""
        try:
            page.click("text=Đồng ý", timeout=2000)
            page.wait_for_timeout(500)
        except:
            pass
    
    def _find_containers(self, soup):
        """Tìm containers chứa kết quả (fallback chain)"""
        return (soup.select('div[role="article"]') or
                soup.select('.Nv2PK') or
                soup.select('a[href*="/place/"]') or
                soup.select('div[class*="result"]'))
    
    def search(self, keyword, max_results=5):
        """Tìm kiếm keyword trên Google Maps"""
        print(f"\n{'='*60}")
        print(f"🔍 {keyword} ({max_results} địa điểm)")
        print(f"{'='*60}")
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=self.headless)
                page = browser.new_page(viewport=self.VIEWPORT)
                
                # Truy cập Maps
                url = f"https://www.google.com/maps/search/{keyword.replace(' ', '+')}"
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(2000)
                
                # Đóng popup & scroll
                self._close_popup(page)
                self._scroll_page(page)
                page.wait_for_timeout(int(self.PAGE_LOAD_DELAY * 1000))
                
                # Parse & extract
                soup = BeautifulSoup(page.content(), "lxml")
                containers = self._find_containers(soup)
                
                print(f"📊 Tìm thấy {len(containers)} kết quả")
                
                count = 0
                for container in containers[:max_results]:
                    if container.name == 'a':
                        parent = container.find_parent('div')
                        if parent:
                            container = parent
                    
                    if self._extract_container(container, keyword):
                        count += 1
                
                print(f"✅ Lấy {count}/{min(len(containers), max_results)}")
                browser.close()
                
        except Exception as e:
            print(f"❌ Lỗi: {str(e)}")
    
    def search_all(self, keywords, max_results=5):
        """Tìm kiếm nhiều keywords"""
        for i, kw in enumerate(keywords, 1):
            self.search(kw, max_results)
            if i < len(keywords):
                time.sleep(self.REQUEST_DELAY)
    
    def save(self, path='results.json'):
        """Lưu kết quả JSON"""
        Path(path).write_text(
            json.dumps(self.results, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
        print(f"\n💾 Lưu {len(self.results)} kết quả → {path}")
    
    def display(self):
        """Hiển thị kết quả"""
        print("\n" + "=" * 70)
        print(f"📍 TỔNG CỘNG: {len(self.results)} địa điểm")
        print("=" * 70 + "\n")
        
        for i, item in enumerate(self.results, 1):
            print(f"{i}. [{item['Từ khóa']}]")
            print(f"   📍 {item['Địa chỉ']}")
            print(f"   ⭐ {item['Rating']}\n")


def main():
    """Chương trình chính"""
    from __init__ import KEYWORDS, RESULTS_PER_KEYWORD, HEADLESS
    
    extractor = GoogleMapsExtractor(headless=HEADLESS)
    extractor.search_all(KEYWORDS, max_results=RESULTS_PER_KEYWORD)
    extractor.display()
    extractor.save()


if __name__ == "__main__":
    main()
