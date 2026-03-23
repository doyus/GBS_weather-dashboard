import json
from datetime import date
from django.db import models
from django.contrib.auth.models import User


class City(models.Model):
    name = models.CharField('城市名称', max_length=50)
    pinyin = models.CharField('拼音', max_length=100)
    province = models.CharField('省份', max_length=50)
    latitude = models.FloatField('纬度')
    longitude = models.FloatField('经度')

    class Meta:
        verbose_name = '城市'
        verbose_name_plural = '城市库'
        ordering = ['pinyin']

    def __str__(self):
        return f"{self.name}({self.province})"


class UserProfile(models.Model):
    TEMP_UNIT_CHOICES = [
        ('celsius', '摄氏度'),
        ('fahrenheit', '华氏度'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    default_city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='默认城市')
    temperature_unit = models.CharField('温度单位', max_length=20, choices=TEMP_UNIT_CHOICES, default='celsius')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '用户配置'
        verbose_name_plural = '用户配置'

    def __str__(self):
        return f"{self.user.username}的配置"


class SearchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    searched_at = models.DateTimeField('查询时间', auto_now_add=True)

    class Meta:
        verbose_name = '查询历史'
        verbose_name_plural = '查询历史'
        ordering = ['-searched_at']

    def __str__(self):
        return f"{self.user.username} - {self.city.name} - {self.searched_at}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        histories = SearchHistory.objects.filter(user=self.user).order_by('-searched_at')
        if histories.count() > 20:
            for history in histories[20:]:
                history.delete()


class FavoriteCity(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    created_at = models.DateTimeField('收藏时间', auto_now_add=True)

    class Meta:
        verbose_name = '收藏城市'
        verbose_name_plural = '收藏城市'
        unique_together = ['user', 'city']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.city.name}"


class WeatherCache(models.Model):
    city = models.OneToOneField(City, on_delete=models.CASCADE, verbose_name='城市')
    weather_data = models.TextField('天气数据')
    cached_at = models.DateTimeField('缓存时间', auto_now=True)

    class Meta:
        verbose_name = '天气缓存'
        verbose_name_plural = '天气缓存'

    def __str__(self):
        return f"{self.city.name} - {self.cached_at}"

    def get_weather_data(self):
        import json
        return json.loads(self.weather_data)

    def set_weather_data(self, data):
        import json
        self.weather_data = json.dumps(data)


class WeatherAlert(models.Model):
    ALERT_TYPE_CHOICES = [
        ('high_temp', '高温预警'),
        ('low_temp', '低温预警'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    alert_type = models.CharField('预警类型', max_length=20, choices=ALERT_TYPE_CHOICES, default='high_temp')
    threshold = models.FloatField('阈值温度(°C)')
    enabled = models.BooleanField('是否启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '天气预警'
        verbose_name_plural = '天气预警'
        unique_together = ['user', 'city', 'alert_type']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.city.name} - {self.get_alert_type_display()}({self.threshold}°C)"


class TemperatureHistory(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    date = models.DateField('日期', default=date.today)
    temp_max = models.FloatField('最高温度(°C)')
    temp_min = models.FloatField('最低温度(°C)')
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '温度历史'
        verbose_name_plural = '温度历史'
        unique_together = ['city', 'date']
        ordering = ['-date']

    def __str__(self):
        return f"{self.city.name} - {self.date} - 最高{self.temp_max}°C/最低{self.temp_min}°C"
