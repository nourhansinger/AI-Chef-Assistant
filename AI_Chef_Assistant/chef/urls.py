from django.urls import path
from . import views

app_name = "chef"

urlpatterns = [
    path("", views.index_view, name="index"),
    
    path("chat/<int:chat_id>/", views.index_view, name="chat_detail"),
    
    path("chat/new/", views.create_chat, name="create_chat"),
    
    path("chat/<int:chat_id>/send/", views.send_message, name="send_message"),
    
    path("chat/<int:chat_id>/delete/", views.delete_chat, name="delete_chat"),
]
