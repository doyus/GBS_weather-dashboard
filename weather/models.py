import json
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
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    max_temp_threshold = models.FloatField('最高温度阈值', null=True, blank=True, help_text='超过该温度时报警')
    min_temp_threshold = models.FloatField('最低温度阈值', null=True, blank=True, help_text='低于该温度时报警')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '天气预警'
        verbose_name_plural = '天气预警'
        unique_together = ['user', 'city']

    def __str__(self):
        return f"{self.user.username} - {self.city.name}预警设置"


class WeatherHistory(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    date = models.DateField('日期')
    max_temp = models.FloatField('最高温度')
    min_temp = models.FloatField('最低温度')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '天气历史'
        verbose_name_plural = '天气历史'
        unique_together = ['city', 'date']
        ordering = ['-date']

    def __str__(self):
        return f"{self.city.name} - {self.date}"
