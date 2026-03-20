from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import City, UserProfile, SearchHistory, FavoriteCity, WeatherCache


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = '用户配置'


class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ['name', 'pinyin', 'province', 'latitude', 'longitude']
    list_filter = ['province']
    search_fields = ['name', 'pinyin']


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'searched_at']
    list_filter = ['user', 'city']
    date_hierarchy = 'searched_at'


@admin.register(FavoriteCity)
class FavoriteCityAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'created_at']
    list_filter = ['user', 'city']


@admin.register(WeatherCache)
class WeatherCacheAdmin(admin.ModelAdmin):
    list_display = ['city', 'cached_at']
    list_filter = ['city']
