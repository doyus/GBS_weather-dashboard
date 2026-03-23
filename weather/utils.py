from datetime import date, timedelta
from .models import WeatherAlert, WeatherHistory


def check_weather_alerts(user, favorites_weather_data):
    """
    检查用户收藏城市的天气预警
    
    Args:
        user: 当前用户
        favorites_weather_data: 列表，包含元组 (city, weather_data)
    
    Returns:
        list: 触发的预警列表，每个元素包含城市名、预警类型、当前温度、阈值
    """
    alerts_triggered = []
    
    # 获取用户所有启用的预警设置
    user_alerts = WeatherAlert.objects.filter(user=user, is_active=True)
    
    for alert in user_alerts:
        for city, weather_data in favorites_weather_data:
            if city.id != alert.city_id:
                continue
            
            if not weather_data or 'current' not in weather_data:
                continue
            
            current_temp = weather_data['current'].get('temperature_2m')
            if current_temp is None:
                continue
            
            # 检查是否触发预警
            if alert.alert_type == 'temp_high' and current_temp > alert.threshold:
                alerts_triggered.append({
                    'city_name': city.name,
                    'alert_type': 'temp_high',
                    'alert_type_display': '高温预警',
                    'current_temp': current_temp,
                    'threshold': alert.threshold,
                    'message': f"{city.name} 当前温度 {current_temp}°C，已超过设定阈值 {alert.threshold}°C"
                })
            elif alert.alert_type == 'temp_low' and current_temp < alert.threshold:
                alerts_triggered.append({
                    'city_name': city.name,
                    'alert_type': 'temp_low',
                    'alert_type_display': '低温预警',
                    'current_temp': current_temp,
                    'threshold': alert.threshold,
                    'message': f"{city.name} 当前温度 {current_temp}°C，已低于设定阈值 {alert.threshold}°C"
                })
    
    return alerts_triggered


def save_weather_history(city, weather_data):
    """
    保存天气历史数据
    同一天只保留最新的数据
    
    Args:
        city: 城市对象
        weather_data: 天气数据字典
    
    Returns:
        WeatherHistory: 保存的历史记录对象，如果保存失败返回 None
    """
    if not weather_data or 'daily' not in weather_data:
        return None
    
    daily = weather_data['daily']
    if not daily.get('time') or not daily.get('temperature_2m_max') or not daily.get('temperature_2m_min'):
        return None
    
    # 获取今天的数据（第一个元素）
    today = date.today()
    temp_max = daily['temperature_2m_max'][0]
    temp_min = daily['temperature_2m_min'][0]
    
    # 使用 update_or_create 确保同一天只保留最新数据
    history, created = WeatherHistory.objects.update_or_create(
        city=city,
        date=today,
        defaults={
            'temp_max': temp_max,
            'temp_min': temp_min
        }
    )
    
    return history


def get_weather_history(city, days=30):
    """
    获取城市最近 N 天的天气历史数据
    
    Args:
        city: 城市对象
        days: 天数，默认 30 天
    
    Returns:
        list: 历史数据列表，按日期升序排列
    """
    start_date = date.today() - timedelta(days=days)
    
    histories = WeatherHistory.objects.filter(
        city=city,
        date__gte=start_date
    ).order_by('date')
    
    return list(histories)
