"""
FitSync 階段三：全家「食在購安心」超商食物爬蟲（Selenium + BeautifulSoup4）
抓取商品名稱、熱量與三大營養素，清洗後批次寫入 Supabase 的 foods 資料表。
"""
import os
import re
import time
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://piatuzlxtxtizrvtesyt.supabase.co")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
TARGET_URL = "https://foodsafety.family.com.tw/Web_FFD_2022"

def infer_category(name: str, protein: float, carbs: float) -> str:
    if any(k in name for k in ["雞胸", "嫩雞", "鮭魚", "鮪魚", "牛肉", "豬肉"]):
        return "肉類／海鮮"
    if any(k in name for k in ["豆漿", "蛋", "豆腐"]):
        return "蛋／豆製品"
    if any(k in name for k in ["優格", "鮮乳", "牛乳", "牛奶"]):
        return "乳品／優格"
    if any(k in name for k in ["便當", "餐盒", "丼", "燴飯", "義大利麵"]):
        return "便當／餐盒"
    if any(k in name for k in ["沙拉", "蔬菜", "花椰菜"]):
        return "蔬菜"
    if any(k in name for k in ["飯糰", "番薯", "地瓜", "吐司", "麵包"]):
        return "主食（飯／麵／地瓜）"
    if any(k in name for k in ["咖啡", "拿鐵", "茶", "飲"]):
        return "飲料／咖啡"
    return "肉類／海鮮" if protein >= 15 else ("主食（飯／麵／地瓜）" if carbs >= 30 else "其他")

def parse_number(text: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)", str(text))
    return float(m.group(1)) if m else 0.0

def crawl_familymart(limit=30):
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=opts)

    items = []
    try:
        driver.get(TARGET_URL)
        time.sleep(4)
        soup = BeautifulSoup(driver.page_source, "html.parser")

        # 依全家頁面卡片結構解析（若官網改版可微調 selector）
        cards = soup.select(".product-card, .item, tr")[:limit]
        for card in cards:
            text = card.get_text(" ", strip=True)
            if "大卡" not in text and "kcal" not in text.lower():
                continue
            name_el = card.select_one("h3, h4, .title, .name, td")
            name = name_el.get_text(strip=True) if name_el else text[:20]
            kcal = parse_number(re.search(r"熱量[^\d]*(\d+(?:\.\d+)?)", text).group(1)) if re.search(r"熱量[^\d]*(\d+(?:\.\d+)?)", text) else 0
            protein = parse_number(re.search(r"蛋白質[^\d]*(\d+(?:\.\d+)?)", text).group(1)) if re.search(r"蛋白質[^\d]*(\d+(?:\.\d+)?)", text) else 0
            fat = parse_number(re.search(r"脂肪[^\d]*(\d+(?:\.\d+)?)", text).group(1)) if re.search(r"脂肪[^\d]*(\d+(?:\.\d+)?)", text) else 0
            carbs = parse_number(re.search(r"碳水化合物[^\d]*(\d+(?:\.\d+)?)", text).group(1)) if re.search(r"碳水化合物[^\d]*(\d+(?:\.\d+)?)", text) else 0

            if name and kcal > 0:
                items.append({
                    "name": name,
                    "source": "全家",
                    "category": infer_category(name, protein, carbs),
                    "calories": kcal,
                    "carbs": carbs,
                    "protein": protein,
                    "fat": fat,
                    "color_tag": "mint" if protein >= 12 else "amber",
                    "is_public": True
                })
    finally:
        driver.quit()
    return items

def sync_foods_to_supabase(items):
    if not items:
        print("⚠️ 本次未解析到新商品，請檢查目標網頁結構是否更新。")
        return
    if not SUPABASE_SERVICE_KEY:
        raise RuntimeError("請設定環境變數 SUPABASE_SERVICE_KEY")
    endpoint = f"{SUPABASE_URL}/rest/v1/foods"
    headers = {
        "apikey": SUPABASE_SERVICE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        "Content-Type": "application/json"
    }
    r = requests.post(endpoint, json=items, headers=headers, timeout=20)
    r.raise_for_status()
    print(f"✅ 已成功同步 {len(items)} 筆全家食物資料至 Supabase！")

if __name__ == "__main__":
    foods = crawl_familymart(limit=30)
    sync_foods_to_supabase(foods)
