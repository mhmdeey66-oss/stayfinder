from django.urls import path
from . import views

urlpatterns = [
    path('about/', views.about, name='about'),
    path('support/', views.support, name='support'),
    path('terms/', views.legal, {'page_type': 'terms'}, name='terms'),
    path('privacy/', views.legal, {'page_type': 'privacy'}, name='privacy'),
    path('careers/', views.placeholder, {'page_name': 'Careers'}, name='careers'),
    path('blog/', views.placeholder, {'page_name': 'Blog'}, name='blog'),
    path('partners/', views.placeholder, {'page_name': 'Partners'}, name='partners'),
    path('safety/', views.placeholder, {'page_name': 'Safety'}, name='safety'),
]
