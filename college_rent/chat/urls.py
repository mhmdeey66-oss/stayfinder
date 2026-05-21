from django.urls import path
from . import views

urlpatterns = [
    path('', views.inbox, name='inbox'),
    path('<int:user_id>/', views.chat_room, name='chat_room'),
    path('<int:user_id>/send/', views.send_message, name='send_message'),
    path('<int:user_id>/get_messages/', views.get_messages, name='get_messages'),
]
