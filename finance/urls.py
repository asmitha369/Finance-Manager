from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('transactions/', views.transactions, name='transactions'),
    path('delete/<int:id>/', views.delete_transaction, name='delete_transaction'),
    path('set-budget/', views.set_budget, name='set_budget'),
    path('chatbot/', views.chatbot, name='chatbot'),
    path('analytics/', views.analytics, name='analytics'),
    path('bills/', views.bills, name='bills'),
path('bills/paid/<int:id>/', views.mark_bill_paid, name='mark_bill_paid'),
path('bills/delete/<int:id>/', views.delete_bill, name='delete_bill'),
]