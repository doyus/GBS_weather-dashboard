from django.urls import path
from . import views

app_name = 'weather'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/clear-history/', views.ClearHistoryView.as_view(), name='clear_history'),
    path('profile/remove-favorite/<int:city_id>/', views.RemoveFavoriteView.as_view(), name='remove_favorite'),
    path('weather/<int:city_id>/', views.WeatherDetailView.as_view(), name='weather_detail'),
    path('weather/<int:city_id>/favorite/', views.ToggleFavoriteView.as_view(), name='toggle_favorite'),
    path('weather/<int:city_id>/set-alert/', views.SetAlertView.as_view(), name='set_alert'),
    path('weather/alert/<int:alert_id>/delete/', views.DeleteAlertView.as_view(), name='delete_alert'),
    path('compare/', views.CompareView.as_view(), name='compare'),
    path('api/search/', views.CitySearchAPIView.as_view(), name='api_search'),
]
