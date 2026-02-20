import streamlit as st
import requests
from streamlit_js_eval import get_geolocation

# 앱 기본 설정
st.set_page_config(page_title="🌍 전 세계 날씨 앱", page_icon="🌤️", layout="wide")

# API 키 설정
API_KEY = st.secrets["WEATHER_API_KEY"]

# 세션 상태 초기화
if "weather_data" not in st.session_state:
    st.session_state.weather_data = None
if "gps_location" not in st.session_state:
    st.session_state.gps_location = None
if "gps_requested" not in st.session_state:
    st.session_state.gps_requested = False

# --- [1. 도시 이름 매핑 딕셔너리] ---
# 대한민국 주요 지역을 최대한 많이 추가했습니다.
CITY_MAP = {
    # 광역시 및 특별시
    "서울": "Seoul", "부산": "Busan", "인천": "Incheon", "대구": "Daegu",
    "대전": "Daejeon", "광주": "Gwangju", "울산": "Ulsan", "세종": "Sejong",
    
    # 경기도
    "수원": "Suwon", "고양": "Goyang", "용인": "Yongin", "성남": "Seongnam",
    "부천": "Bucheon", "화성": "Hwaseong", "안산": "Ansan", "남양주": "Namyangju",
    "안양": "Anyang", "평택": "Pyeongtaek", "의정부": "Uijeongbu", "파주": "Paju",
    "시흥": "Siheung", "김포": "Gimpo", "광명": "Gwangmyeong", "광주": "Gwangju-si",
    "군포": "Gunpo", "이천": "Icheon", "오산": "Osan", "하남": "Hanam",
    "양주": "Yangju", "구리": "Guri", "안성": "Anseong", "포천": "Pocheon",
    "의왕": "Uiwang", "여주": "Yeoju", "동두천": "Dongducheon", "과천": "Gwacheon",
    
    # 강원도
    "춘천": "Chuncheon", "원주": "Wonju", "강릉": "Gangneung", "동해": "Donghae",
    "태백": "Taebaek", "속초": "Sokcho", "삼척": "Samcheok", "홍천": "Hongcheon",
    "횡성": "Hoengseong", "영월": "Yeongwol", "평창": "Pyeongchang", "정선": "Jeongseon",
    "철원": "Cheorwon", "화천": "Hwacheon", "양구": "Yanggu", "인제": "Inje",
    "고성": "Goseong", "양양": "Yangyang",
    
    # 충청도
    "청주": "Cheongju", "충주": "Chungju", "제천": "Jecheon", "천안": "Cheonan",
    "공주": "Gongju", "보령": "Boryeong", "아산": "Asan", "서산": "Seosan",
    "논산": "Nonsan", "계룡": "Gyeryong", "당진": "Dangjin", "금산": "Geumsan",
    "부여": "Buyeo", "서천": "Seocheon", "청양": "Cheongyang", "홍성": "Hongseong",
    "예산": "Yesan", "태안": "Taean", "진천": "Jincheon", "음성": "Eumseong",
    
    # 전라도
    "전주": "Jeonju", "군산": "Gunsan", "익산": "Iksan", "정읍": "Jeongeup",
    "남원": "Namwon", "김제": "Gimje", "목포": "Mokpo", "여수": "Yeosu",
    "순천": "Suncheon", "나주": "Naju", "광양": "Gwangyang", "담양": "Damyang",
    "곡성": "Gokseong", "구례": "Gurye", "고흥": "Goheung", "보성": "Boseong",
    "화순": "Hwasun", "장흥": "Jangheung", "강진": "Gangjin", "해남": "Haenam",
    "영암": "Yeongam", "무안": "Muan", "함평": "Hampyeong", "영광": "Yeonggwang",
    "장성": "Jangseong", "완도": "Wando", "진도": "Jindo", "신안": "Sinan",
    
    # 경상도
    "포항": "Pohang", "경주": "Gyeongju", "김천": "Gimcheon", "안동": "Andong",
    "구미": "Gumi", "영주": "Yeongju", "영천": "Yeongcheon", "상주": "Sangju",
    "문경": "Mungyeong", "경산": "Gyeongsan", "창원": "Changwon", "진주": "Jinju",
    "통영": "Tongyeong", "사천": "Sacheon", "김해": "Gimhae", "밀양": "Miryang",
    "거제": "Geoje", "양산": "Yangsan", "의령": "Uiryeong", "함안": "Haman",
    "창녕": "Changnyeong", "고성": "Goseong", "남해": "Namhae", "하동": "Hadong",
    "산청": "Sancheong", "함양": "Hamyang", "거창": "Geochang", "합천": "Hapcheon",
    
    # 제주도
    "제주": "Jeju", "서귀포": "Seogwipo",
    
    # 주요 외국 도시 (기존 유지)
    "도쿄": "Tokyo", "오사카": "Osaka", "뉴욕": "New York", "런던": "London", 
    "파리": "Paris", "베이징": "Beijing"
}

# --- [2. 번역 함수 정의] ---
def translate_condition(condition_text):
    cond_map = {
        "Mist": "안개", "Sunny": "맑음", "Clear": "맑음",
        "Partly cloudy": "구름 조금", "Cloudy": "흐림",
        "Overcast": "흐림", "Patchy rain possible": "가끔 비",
        "Moderate rain": "보통 비", "Light rain": "약한 비",
        "Heavy rain": "강한 비", "Snow": "눈", "Fog": "짙은 안개"
    }
    return cond_map.get(condition_text, condition_text)

def translate_moon_phase(moon_phase_en):
    mapping = {
        "New Moon": "그믐달(신월)", "Waxing Crescent": "초승달",
        "First Quarter": "상현달", "Waxing Gibbous": "상현달과 보름 사이",
        "Full Moon": "보름달", "Waning Gibbous": "보름달과 하현 사이",
        "Last Quarter": "하현달", "Waning Crescent": "그믐달"
    }
    return mapping.get(moon_phase_en, moon_phase_en)

def fetch_weather(query):
    """날씨 데이터를 가져오는 공통 함수"""
    try:
        url = f"http://api.weatherapi.com/v1/forecast.json?key={API_KEY}&q={query}&days=1&lang=ko"
        response = requests.get(url)
        return response.json()
    except:
        return {"error": {"message": "네트워크 연결을 확인해주세요."}}

# --- [3. 사이드바 및 UI] ---
st.sidebar.title("📍 위치 설정")
use_gps = st.sidebar.checkbox("📡 내 현재 위치 사용 (GPS)")

korean_cities = ["선택하세요", "서울", "부산", "인천", "대구", "대전", "광주", "울산", "제주"]
selected_city = st.sidebar.selectbox("도시 선택", korean_cities)
st.sidebar.markdown("---")

st.title("🌍 전 세계 날씨 앱")
city_input = st.text_input("🔎 도시 이름 입력 (한글/영어)", placeholder="예: 서울, 도쿄, Paris")
search_button = st.button("🔍 날씨 검색")

# --- [4. 데이터 호출 로직 (GPS 우선순위 유지)] ---

# GPS 위치 정보 가져오기
if use_gps:
    st.session_state.gps_requested = True

if st.session_state.gps_requested:
    location = get_geolocation()
    if location is not None:
        lat, lon = location["coords"]["latitude"], location["coords"]["longitude"]
        # GPS 좌표는 딕셔너리 변환 없이 그대로 쿼리에 사용
        st.session_state.weather_data = fetch_weather(f"{lat},{lon}")
        st.session_state.gps_requested = False

# 도시 드롭다운 선택 시
if selected_city != "선택하세요":
    eng_name = CITY_MAP.get(selected_city, selected_city)
    st.session_state.weather_data = fetch_weather(eng_name)

# 직접 검색 버튼 클릭 시 (딕셔너리 변환 적용)
if search_button and city_input:
    # 한글 입력 시 CITY_MAP에서 영어로 변환, 없으면 입력값 그대로 사용
    query_name = CITY_MAP.get(city_input.strip(), city_input.strip())
    st.session_state.weather_data = fetch_weather(query_name)

# --- [5. 결과 출력] ---
if st.session_state.weather_data:
    data = st.session_state.weather_data
    
    if "error" in data:
        st.error("❌ 도시를 찾을 수 없습니다. 정확한 이름을 입력해주세요.")
    else:
        current = data.get("current", {})
        location_info = data.get("location", {})
        forecast = data.get("forecast", {}).get("forecastday", [{}])[0].get("astro", {})
        
        temp = current.get("temp_c")
        condition = translate_condition(current.get("condition", {}).get("text", ""))
        city_name = location_info.get("name")
        moon_ko = translate_moon_phase(forecast.get("moon_phase", ""))

        # 배경색 로직
        raw_cond = current.get("condition", {}).get("text", "").lower()
        if "sunny" in raw_cond or "clear" in raw_cond: emoji, bg_color = "☀️", "#FFE066"
        elif "rain" in raw_cond: emoji, bg_color = "☔", "#74C0FC"
        elif "mist" in raw_cond or "fog" in raw_cond: emoji, bg_color = "🌫️", "#A3D9B1"
        else: emoji, bg_color = "🌤️", "#B2F2BB"

        st.markdown(f"<style>.stApp {{ background-color: {bg_color}; }}</style>", unsafe_allow_html=True)
        st.markdown(f"## {emoji} {city_name} (현재 위치/검색 위치)")
        st.markdown(f"# 🌡️ 현재 온도: {temp}°C")
        st.markdown(f"### 날씨 상태: {condition}")
        
        col1, col2 = st.columns(2)
        col1.metric("💧 습도", f"{current.get('humidity')}%")
        col2.metric("🤗 체감 온도", f"{current.get('feelslike_c')}°C")
        
        st.markdown("---")
        st.markdown(f"## 🌙 오늘 밤 달의 모양: {moon_ko}")