import json
from datetime import date, timedelta
from django.utils import timezone
import requests

from .models import WeatherAlert, WeatherHistory, WeatherCache


def fetch_weather_data(city):
    cache_timeout = timedelta(minutes=30)
    try:
        cache = WeatherCache.objects.get(city=city)
        if timezone.now() - cache.cached_at < cache_timeout:
            return json.loads(cache.weather_data)
    except WeatherCache.DoesNotExist:
        pass

    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={city.latitude}&longitude={city.longitude}"
        f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"
        f"&daily=temperature_2m_max,temperature_2m_min,weather_code"
        f"&timezone=Asia/Shanghai&forecast_days=7"
    )

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        WeatherCache.objects.update_or_create(
            city=city,
            defaults={'weather_data': json.dumps(data)}
        )
        return data
    except requests.RequestException:
        if 'cache' in dir():
            return json.loads(cache.weather_data)
        return None


def check_weather_alerts(user):
    """
    检查用户收藏城市的天气是否触发预警阈值
    返回触发预警的城市列表
    """
    if not user.is_authenticated:
        return []

    alerts = []
    weather_alerts = WeatherAlert.objects.filter(user=user).select_related('city')

    for alert in weather_alerts:
        weather_data = fetch_weather_data(alert.city)
        if not weather_data:
            continue

        current = weather_data.get('current', {})
        current_temp = current.get('temperature_2m')

        if current_temp is None:
            continue

        # 检查最高温度阈值
        if alert.max_temp_threshold is not None and current_temp > alert.max_temp_threshold:
            alerts.append({
                'city': alert.city,
                'type': '高温预警',
                'current_temp': current_temp,
                'threshold': alert.max_temp_threshold,
                'message': f"{alert.city.name} 当前温度 {current_temp:.1f}°C，已超过设定阈值 {alert.max_temp_threshold}°C"
            })

        # 检查最低温度阈值
        if alert.min_temp_threshold is not None and current_temp < alert.min_temp_threshold:
            alerts.append({
                'city': alert.city,
                'type': '低温预警',
                'current_temp': current_temp,
                'threshold': alert.min_temp_threshold,
                'message': f"{alert.city.name} 当前温度 {current_temp:.1f}°C，已低于设定阈值 {alert.min_temp_threshold}°C"
            })

    return alerts


def save_weather_history(city, weather_data):
    """
    保存城市天气历史数据（最高/最低温度）
    同一天只保留最新数据
    """
    if not weather_data:
        return

    daily = weather_data.get('daily', {})
    if not daily:
        return

    today = date.today()
    max_temp = daily.get('temperature_2m_max', [None])[0]
    min_temp = daily.get('temperature_2m_min', [None])[0]

    if max_temp is not None and min_temp is not None:
        WeatherHistory.objects.update_or_create(
            city=city,
            date=today,
            defaults={
                'max_temp': max_temp,
                'min_temp': min_temp
            }
        )


def get_weather_history(city, days=30):
    """
    获取城市最近N天的天气历史数据
    """
    history = WeatherHistory.objects.filter(city=city).order_by('-date')[:days]
    return list(reversed(history))