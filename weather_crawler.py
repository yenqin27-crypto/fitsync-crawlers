"""
FitSync 階段三：臺大／大安區即時天氣爬蟲
自動抓取臺大周邊 (25.0173, 121.5397) 即時氣溫、降雨機率與濕度，
生成白話運動建議並寫入 Supabase 的 weather_cache 資料表。
"""
import os
import datetime
import requests

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://piatuzlxtxtizrvtesyt.supabase.co")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

# 臺大總校區／大安區經緯度
NTU_LAT = 25.0173
NTU_LON = 121.5397

WMO_CODE_MAP = {
    0: "晴朗無雲", 1: "晴時多雲", 2: "多雲時晴", 3: "陰天",
    45: "起霧", 48: "濃霧", 51: "毛毛雨", 53: "小雨", 55: "陣雨",
    61: "小雨", 63: "中雨", 65: "大雨", 80: "短暫陣雨", 81: "陣雨",
    82: "強陣雨", 95: "雷陣雨", 96: "雷雨"
}

def fetch_ntu_weather():
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={NTU_LAT}&longitude={NTU_LON}"
        f"&current=temperature_2m,relative_humidity_2m,weather_code"
        f"&hourly=precipitation_probability"
        f"&timezone=Asia%2FTaipei&forecast_days=1"
    )
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    curr = data["current"]
    temp_c = round(float(curr["temperature_2m"]), 1)
    humidity = int(curr["relative_humidity_2m"])
    wmo = int(curr["weather_code"])
    condition = WMO_CODE_MAP.get(wmo, "多雲")

    # 取當前小時的降雨機率
    now_hour = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).hour
    rain_list = data.get("hourly", {}).get("precipitation_probability", [20])
    rain_prob = int(rain_list[min(now_hour, len(rain_list) - 1)])

    # 依天氣產生運動建議
    if rain_prob >= 50 or wmo >= 51:
        advice = "降雨機率偏高，建議前往臺大新體、大安運動中心或公館室內健身房訓練！"
    elif temp_c >= 31:
        advice = "戶外氣溫偏高，若去操場或河濱慢跑請多補充水分，或改選室內冷氣場館。"
    elif temp_c <= 15:
        advice = "氣溫偏涼，戶外運動前記得做好 10 分鐘動態暖身並注意保暖！"
    else:
        advice = "天氣涼爽舒適，非常適合去臺大操場、大安森林公園或河濱慢跑！"

    return {
        "location_key": "ntu_daan",
        "temp_c": temp_c,
        "rain_prob": rain_prob,
        "humidity": humidity,
        "condition": condition,
        "advice": advice,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

def upsert_to_supabase(payload):
    if not SUPABASE_SERVICE_KEY:
        raise RuntimeError("請設定環境變數 SUPABASE_SERVICE_KEY（Supabase 的 service_role key）")
    endpoint = f"{SUPABASE_URL}/rest/v1/weather_cache?on_conflict=location_key"
    headers = {
        "apikey": SUPABASE_SERVICE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates"
    }
    r = requests.post(endpoint, json=payload, headers=headers, timeout=15)
    r.raise_for_status()
    print("✅ 天氣快取已更新：", payload)

if __name__ == "__main__":
    weather = fetch_ntu_weather()
    upsert_to_supabase(weather)
