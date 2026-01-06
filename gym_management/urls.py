from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from gym_app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Authentication
    path('', views.user_login, name='login'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    
    # Dashboards
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('trainer-dashboard/', views.trainer_dashboard, name='trainer_dashboard'),
    path('member-dashboard/', views.member_dashboard, name='member_dashboard'),
    
    # Membership Plans
    path('membership-plans/', views.membership_plans, name='membership_plans'),
    path('create-plan/', views.create_membership_plan, name='create_membership_plan'),
    
    # Payments
    path('make-payment/<int:plan_id>/', views.make_payment, name='make_payment'),
    path('payment-history/', views.payment_history, name='payment_history'),
    
    # Schedules
    path('schedules/', views.view_schedules, name='view_schedules'),
    path('create-schedule/', views.create_schedule, name='create_schedule'),
    path('book-schedule/<int:schedule_id>/', views.book_schedule, name='book_schedule'),
    
    # Workout & Diet Plans
    path('workout-plans/', views.workout_plans, name='workout_plans'),
    path('create-workout-plan/<int:member_user_id>/', views.create_workout_plan, name='create_workout_plan'),
    
    # Messages & Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('messages/', views.messages_inbox, name='messages_inbox'),
    path('send-message/', views.send_message, name='send_message'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)