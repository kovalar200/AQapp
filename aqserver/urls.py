from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('create/', views.create_poll, name='create_poll'),
    path('my-polls/', views.my_polls, name='my_polls'),
    path('poll/<int:poll_id>/', views.take_poll, name='take_poll'),
    path('poll/<int:poll_id>/submit/', views.submit_poll, name='submit_poll'),
    path('poll/<int:poll_id>/stats/', views.poll_stats, name='poll_stats'),
    path('poll/<int:poll_id>/export/', views.export_csv, name='export_csv'),
    path('poll/<int:poll_id>/delete/', views.delete_poll, name='delete_poll'),
]