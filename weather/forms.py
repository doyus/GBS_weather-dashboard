from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import UserProfile, City


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label='邮箱', required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        labels = {
            'username': '用户名',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = '密码'
        self.fields['password2'].label = '确认密码'


class UserProfileForm(forms.ModelForm):
    default_city = forms.ModelChoiceField(
        queryset=City.objects.all(),
        label='默认城市',
        required=False,
        empty_label='请选择城市'
    )

    class Meta:
        model = UserProfile
        fields = ['default_city', 'temperature_unit']
        labels = {
            'temperature_unit': '温度单位',
        }


class CitySearchForm(forms.Form):
    city_name = forms.CharField(
        label='城市名称',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '输入城市名称搜索...',
            'autocomplete': 'off'
        })
    )


class CompareForm(forms.Form):
    city1 = forms.ModelChoiceField(
        queryset=City.objects.all(),
        label='城市1',
        empty_label='请选择城市'
    )
    city2 = forms.ModelChoiceField(
        queryset=City.objects.all(),
        label='城市2',
        empty_label='请选择城市'
    )
    city3 = forms.ModelChoiceField(
        queryset=City.objects.all(),
        label='城市3（可选）',
        required=False,
        empty_label='请选择城市'
    )
