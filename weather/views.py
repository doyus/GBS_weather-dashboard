import json
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.views.generic import TemplateView, FormView, CreateView, UpdateView, ListView, View
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q
import requests

from .models import City, UserProfile, SearchHistory, FavoriteCity, WeatherCache, WeatherAlert
from .forms import RegisterForm, UserProfileForm, CitySearchForm, CompareForm, WeatherAlertForm
from .utils import check_weather_alerts, save_weather_history, get_weather_history


WEATHER_CODE_MAP = {
    0: ('晴', '☀️'),
    1: ('晴', '☀️'),
    2: ('多云', '⛅'),
    3: ('阴', '☁️'),
    45: ('雾', '🌫️'),
    48: ('雾凇', '🌫️'),
    51: ('小雨', '🌧️'),
    53: ('小雨', '🌧️'),
    55: ('小雨', '🌧️'),
    56: ('冻雨', '🌧️'),
    57: ('冻雨', '🌧️'),
    61: ('中雨', '🌧️'),
    63: ('中雨', '🌧️'),
    65: ('大雨', '🌧️'),
    66: ('冻雨', '🌧️'),
    67: ('冻雨', '🌧️'),
    71: ('小雪', '🌨️'),
    73: ('中雪', '🌨️'),
    75: ('大雪', '🌨️'),
    77: ('雪粒', '🌨️'),
    80: ('阵雨', '🌦️'),
    81: ('阵雨', '🌦️'),
    82: ('暴雨', '🌧️'),
    85: ('阵雪', '🌨️'),
    86: ('阵雪', '🌨️'),
    95: ('雷暴', '⛈️'),
    96: ('雷暴伴冰雹', '⛈️'),
    99: ('雷暴伴冰雹', '⛈️'),
}


def get_weather_info(code):
    return WEATHER_CODE_MAP.get(code, ('未知', '❓'))





def convert_temperature(celsius, unit='celsius'):
    if unit == 'fahrenheit':
        return celsius * 9 / 5 + 32
    return celsius


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = 'weather/register.html'
    success_url = reverse_lazy('weather:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        UserProfile.objects.create(user=self.object)
        messages.success(self.request, '注册成功，请登录！')
        return response


class CustomLoginView(LoginView):
    template_name = 'weather/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('weather:home')

    def form_valid(self, form):
        messages.success(self.request, f'欢迎回来，{form.get_user().username}！')
        return super().form_valid(form)


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('weather:home')


class HomeView(TemplateView):
    template_name = 'weather/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cities'] = City.objects.all()[:10]
        context['search_form'] = CitySearchForm()

        if self.request.user.is_authenticated:
            # 检查天气预警
            alerts = check_weather_alerts(self.request.user)
            context['weather_alerts'] = alerts

            try:
                profile = self.request.user.userprofile
                if profile.default_city:
                    context['default_city'] = profile.default_city
                    weather_data = fetch_weather_data(profile.default_city)
                    if weather_data:
                        context['weather_data'] = weather_data
                        context['temp_unit'] = profile.temperature_unit
            except UserProfile.DoesNotExist:
                pass

            favorites = FavoriteCity.objects.filter(user=self.request.user).select_related('city')[:5]
            context['favorites'] = [f.city for f in favorites]

        return context


class CitySearchAPIView(View):
    def get(self, request):
        query = request.GET.get('q', '').strip()
        if not query:
            return JsonResponse({'cities': []})

        cities = City.objects.filter(
            Q(name__icontains=query) | Q(pinyin__icontains=query)
        ).values('id', 'name', 'province')[:10]

        return JsonResponse({'cities': list(cities)})


class WeatherDetailView(TemplateView):
    template_name = 'weather/weather_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        city_id = kwargs.get('city_id')
        city = get_object_or_404(City, id=city_id)
        context['city'] = city

        weather_data = fetch_weather_data(city)
        if weather_data:
            # 保存天气历史数据
            save_weather_history(city, weather_data)

            context['weather_data'] = weather_data
            current = weather_data.get('current', {})
            daily = weather_data.get('daily', {})

            weather_code = current.get('weather_code', 0)
            weather_name, weather_icon = get_weather_info(weather_code)
            context['current_weather'] = {
                'temperature': current.get('temperature_2m'),
                'humidity': current.get('relative_humidity_2m'),
                'wind_speed': current.get('wind_speed_10m'),
                'weather_code': weather_code,
                'weather_name': weather_name,
                'weather_icon': weather_icon,
            }

            daily_forecast = []
            for i in range(min(7, len(daily.get('time', [])))):
                date_str = daily['time'][i]
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                code = daily['weather_code'][i]
                name, icon = get_weather_info(code)
                daily_forecast.append({
                    'date': date_str,
                    'weekday': ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][date_obj.weekday()],
                    'temp_max': daily['temperature_2m_max'][i],
                    'temp_min': daily['temperature_2m_min'][i],
                    'weather_code': code,
                    'weather_name': name,
                    'weather_icon': icon,
                })
            context['daily_forecast'] = daily_forecast

        # 获取最近30天的历史数据用于图表
        history = get_weather_history(city, 30)
        context['weather_history'] = history

        if self.request.user.is_authenticated:
            SearchHistory.objects.create(user=self.request.user, city=city)
            context['is_favorite'] = FavoriteCity.objects.filter(
                user=self.request.user, city=city
            ).exists()
            try:
                profile = self.request.user.userprofile
                context['temp_unit'] = profile.temperature_unit
            except UserProfile.DoesNotExist:
                context['temp_unit'] = 'celsius'

        return context


class ToggleFavoriteView(LoginRequiredMixin, View):
    def post(self, request, city_id):
        city = get_object_or_404(City, id=city_id)
        favorite, created = FavoriteCity.objects.get_or_create(
            user=request.user, city=city
        )
        if not created:
            favorite.delete()
            messages.info(request, f'已取消收藏 {city.name}')
            return JsonResponse({'status': 'removed'})
        else:
            messages.success(request, f'已收藏 {city.name}')
            return JsonResponse({'status': 'added'})


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'weather/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        try:
            profile = user.userprofile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=user)

        context['profile'] = profile
        context['form'] = UserProfileForm(instance=profile)
        context['alert_form'] = WeatherAlertForm(user=user)
        context['alerts'] = WeatherAlert.objects.filter(user=user).select_related('city')
        context['cities'] = City.objects.all()
        context['favorites'] = FavoriteCity.objects.filter(user=user).select_related('city')
        context['histories'] = SearchHistory.objects.filter(user=user).select_related('city')[:20]

        return context

    def post(self, request, *args, **kwargs):
        user = request.user
        action = request.POST.get('action')

        if action == 'save_profile':
            try:
                profile = user.userprofile
            except UserProfile.DoesNotExist:
                profile = UserProfile.objects.create(user=user)

            form = UserProfileForm(request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(request, '设置已保存！')
            else:
                messages.error(request, '保存失败，请检查输入。')

        elif action == 'add_alert':
            alert_form = WeatherAlertForm(request.POST, user=user)
            if alert_form.is_valid():
                alert = alert_form.save(commit=False)
                alert.user = user
                alert.save()
                messages.success(request, '预警设置已添加！')
            else:
                messages.error(request, '添加失败，请检查输入。')

        elif action == 'delete_alert':
            alert_id = request.POST.get('alert_id')
            WeatherAlert.objects.filter(user=user, id=alert_id).delete()
            messages.success(request, '预警设置已删除！')

        return redirect('weather:profile')


class ClearHistoryView(LoginRequiredMixin, View):
    def post(self, request):
        SearchHistory.objects.filter(user=request.user).delete()
        messages.success(request, '查询历史已清空！')
        return redirect('weather:profile')


class RemoveFavoriteView(LoginRequiredMixin, View):
    def post(self, request, city_id):
        FavoriteCity.objects.filter(user=request.user, city_id=city_id).delete()
        messages.success(request, '已取消收藏！')
        return redirect('weather:profile')


class CompareView(FormView):
    template_name = 'weather/compare.html'
    form_class = CompareForm
    success_url = reverse_lazy('weather:compare')

    def form_valid(self, form):
        cities = []
        weather_data_list = []

        for field in ['city1', 'city2', 'city3']:
            city = form.cleaned_data.get(field)
            if city:
                cities.append(city)
                data = fetch_weather_data(city)
                if data:
                    current = data.get('current', {})
                    daily = data.get('daily', {})
                    weather_code = current.get('weather_code', 0)
                    weather_name, weather_icon = get_weather_info(weather_code)

                    weather_data_list.append({
                        'city': city,
                        'current_temp': current.get('temperature_2m'),
                        'humidity': current.get('relative_humidity_2m'),
                        'wind_speed': current.get('wind_speed_10m'),
                        'weather_name': weather_name,
                        'weather_icon': weather_icon,
                        'temp_max': daily.get('temperature_2m_max', [None])[0],
                        'temp_min': daily.get('temperature_2m_min', [None])[0],
                    })

        return self.render_to_response(self.get_context_data(
            form=form,
            cities=cities,
            weather_data_list=weather_data_list
        ))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            try:
                context['temp_unit'] = self.request.user.userprofile.temperature_unit
            except UserProfile.DoesNotExist:
                context['temp_unit'] = 'celsius'
        return context
