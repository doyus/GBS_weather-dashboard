from datetime import date
from .models import WeatherAlert, TemperatureHistory


def check_weather_alerts(user):
    alerts_triggered = []
    if not user.is_authenticated:
        return alerts_triggered

    from .views import fetch_weather_data

    enabled_alerts = WeatherAlert.objects.filter(user=user, enabled=True).select_related('city')

    for alert in enabled_alerts:
        weather_data = fetch_weather_data(alert.city)
        if not weather_data:
            continue

        current_temp = weather_data.get('current', {}).get('temperature_2m')
        if current_temp is None:
            continue

        triggered = False
        if alert.alert_type == 'high_temp' and current_temp > alert.threshold:
            triggered = True
            message = f"⚠️ {alert.city.name}当前温度{current_temp:.1f}°C，已超过{alert.threshold}°C阈值！"
        elif alert.alert_type == 'low_temp' and current_temp < alert.threshold:
            triggered = True
            message = f"❄️ {alert.city.name}当前温度{current_temp:.1f}°C，已低于{alert.threshold}°C阈值！"

        if triggered:
            alerts_triggered.append({
                'city_name': alert.city.name,
                'alert_type': alert.get_alert_type_display(),
                'threshold': alert.threshold,
                'current_temp': current_temp,
                'message': message,
            })

    return alerts_triggered


def save_temperature_history(city, weather_data):
    if not weather_data:
        return

    daily = weather_data.get('daily', {})
    times = daily.get('time', [])
    temp_max_list = daily.get('temperature_2m_max', [])
    temp_min_list = daily.get('temperature_2m_min', [])

    if not times:
        return

    today_str = date.today().isoformat()
    for i, day_str in enumerate(times):
        if day_str == today_str:
            temp_max = temp_max_list[i] if i < len(temp_max_list) else None
            temp_min = temp_min_list[i] if i < len(temp_min_list) else None

            if temp_max is not None and temp_min is not None:
                TemperatureHistory.objects.update_or_create(
                    city=city,
                    date=date.today(),
                    defaults={'temp_max': temp_max, 'temp_min': temp_min}
                )
            break


def get_temperature_history(city, days=30):
    from datetime import timedelta
    start_date = date.today() - timedelta(days=days)
    history = TemperatureHistory.objects.filter(
        city=city,
        date__gte=start_date
    ).order_by('date')

    return list(history)
