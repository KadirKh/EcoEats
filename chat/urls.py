from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('<int:user_id>/', views.chat, name='chat'),
    path('<int:user_id>/messages/', views.get_messages, name='get_messages'),
]
