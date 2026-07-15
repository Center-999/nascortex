"""
天气和时间显示 Skill
功能：获取当前天气信息和时间，生成报告
"""

import json
from datetime import datetime
import urllib.request
import urllib.error

SKILL_NAME = "weather_time_report"
SKILL_DESCRIPTION = "获取当前天气和时间，生成综合报告显示"
SKILL_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "要查询的城市名称，例如 '北京'"
        }
    },
    "required": ["city"]
}


def get_weather(city: str) -> dict:
    """获取天气信息"""
    try:
        # 使用 wttr.in 免费天气 API
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            current = data['current_condition'][0]
            return {
                'temperature': current.get('temp_C', '未知'),
                'feels_like': current.get('FeelsLikeC', '未知'),
                'humidity': current.get('humidity', '未知'),
                'weather_desc': current.get('weatherDesc', [{}])[0].get('value', '未知'),
                'wind_speed': current.get('windspeedKmph', '未知'),
                'visibility': current.get('visibility', '未知')
            }
    except Exception as e:
        return {'error': f'获取天气失败：{str(e)}'}


def get_current_time() -> dict:
    """获取当前时间"""
    now = datetime.now()
    return {
        'time': now.strftime('%H:%M:%S'),
        'date': now.strftime('%Y-%m-%d'),
        'weekday': now.strftime('%A'),
        'timestamp': int(now.timestamp())
    }


def execute(**kwargs):
    """执行 Skill 主逻辑"""
    city = kwargs.get('city', '北京')
    
    # 获取天气和时间
    weather = get_weather(city)
    current_time = get_current_time()
    
    # 生成报告
    report = {
        'title': f'{city} 天气和时间报告',
        'generated_at': datetime.now().isoformat(),
        'time_info': current_time,
        'weather_info': weather,
        'summary': f"{current_time['date']} {current_time['weekday']} {current_time['time']}，{city} 天气：{weather.get('weather_desc', '未知')}，温度 {weather.get('temperature', '?')}°C，体感 {weather.get('feels_like', '?')}°C"
    }
    
    return {
        'success': True,
        'report': report,
        'display_text': report['summary']
    }
