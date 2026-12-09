# urls.py
from django.views.generic import RedirectView
from django.urls import path
from . import views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='index'), name='root'),
    path('home/', views.base, name='index'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_user, name='register_user'),
    path('messages/', views.messages_view, name='messages'),
    path('progress_updates/', views.progress_updates_view, name='progress_updates'),
    path('meetings/', views.meetings_view, name='meetings'),
    path('logout/', views.logout_view, name='logout'),
    path('messages/read-all/', views.mark_all_read, name='mark_all_read'),
    path('messages/<int:user_id>/', views.messages_view, name='messages_with'),
    path('files/<int:pk>/', views.attachment_view, name='attachment'),
    path('register/verify/', views.admin_gate, name='admin_gate'),
]
