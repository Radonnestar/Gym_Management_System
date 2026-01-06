from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from datetime import datetime, timedelta, date
from .models import *
import hashlib
import json


# ==================== HELPER FUNCTIONS ====================

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """Verify password against hash"""
    return hash_password(password) == hashed

def login_required_custom(view_func):
    """Custom login required decorator"""
    def wrapper(request, *args, **kwargs):
        if 'user_id' not in request.session:
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper

# ==================== AUTHENTICATION VIEWS ====================

def user_login(request):
    """User login view"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            user = User.objects.get(email=email)
            if verify_password(password, user.password):
                # Store user info in session
                request.session['user_id'] = user.user_id
                request.session['user_name'] = user.name
                request.session['user_role'] = user.role
                
                # Redirect based on role
                if user.role == 'ADMIN':
                    return redirect('admin_dashboard')
                elif user.role == 'TRAINER':
                    return redirect('trainer_dashboard')
                else:
                    return redirect('member_dashboard')
            else:
                messages.error(request, 'Invalid credentials')
        except User.DoesNotExist:
            messages.error(request, 'User not found')
    
    return render(request, 'login.html')


def logout_view(request):
    if request.method == "POST":
        request.session.flush()
        return redirect('login')

def register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect('register')

  
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect('register')

    
        hashed_password = hashlib.sha256(password.encode()).hexdigest()

    
        full_name = f"{first_name} {last_name}"

        user = User.objects.create(
            role='MEMBER',
            name=full_name,
            email=email,
            password=hashed_password
        )


        Member.objects.create(
            member_id=user
        )

        messages.success(request, "Account created successfully. Please login.")
        return redirect('login')

    return render(request, 'register.html')
# ==================== DASHBOARD VIEWS ====================

@login_required_custom
def admin_dashboard(request):
    """Admin dashboard with analytics"""
    if request.session.get('user_role') != 'ADMIN':
        return redirect('member_dashboard')
    
    # Analytics data
    total_members = Member.objects.count()
    total_trainers = Trainer.objects.count()
    total_revenue = Payment.objects.filter(status='PAID').aggregate(Sum('amount'))['amount__sum'] or 0
    active_plans = MembershipPlan.objects.count()
    
    # Recent payments
    recent_payments = Payment.objects.select_related('member_id__member_id').order_by('-date')[:10]
    
    # Monthly revenue (last 6 months)
    monthly_revenue = []
    today = date.today()
    for i in range(6):
        month_start = (today.replace(day=1) - timedelta(days=30*i))
        month_end = month_start.replace(day=28) + timedelta(days=4)
        
        revenue = Payment.objects.filter(
            status='PAID',
            date__gte=month_start,
            date__lte=month_end
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        monthly_revenue.append({
            'month': month_start.strftime('%B'),
            'revenue': float(revenue)
        })
    
    context = {
        'user_name': request.session.get('user_name'),
        'total_members': total_members,
        'total_trainers': total_trainers,
        'total_revenue': total_revenue,
        'active_plans': active_plans,
        'recent_payments': recent_payments,
        'monthly_revenue': json.dumps(monthly_revenue[::-1]),
    }
    return render(request, 'admin_dashboard.html', context)

@login_required_custom
def trainer_dashboard(request):
    if request.session.get('user_role') != 'TRAINER':
        return redirect('member_dashboard')

    user = User.objects.get(user_id=request.session.get('user_id'))
    trainer = Trainer.objects.get(trainer_id=user)

    # Upcoming schedules
    upcoming_schedules = Schedule.objects.filter(
        trainer_id=trainer,
        date__gte=date.today()
    ).order_by('date', 'time')

    # 🔥 FIX: Get clients from booked schedules
    booked_schedules = Schedule.objects.filter(
        trainer_id=trainer,
        member_id__isnull=False
    ).select_related('member_id__member_id')

    # Unique members
    clients = []
    seen = set()
    for s in booked_schedules:
        if s.member_id.member_id.user_id not in seen:
            clients.append(s.member_id)
            seen.add(s.member_id.member_id.user_id)

    context = {
        'user_name': request.session.get('user_name'),
        'trainer': trainer,
        'upcoming_schedules': upcoming_schedules,
        'clients': clients
    }
    return render(request, 'trainer_dashboard.html', context)



@login_required_custom
def member_dashboard(request):
    if request.session.get('user_role') != 'MEMBER':
        return redirect('login')

    user = User.objects.get(user_id=request.session.get('user_id'))
    member = Member.objects.get(member_id=user)

    # Membership (via Payment)
    current_membership = Payment.objects.filter(
        member_id=member
    ).order_by('-date').first()

    # Schedules
    upcoming_schedules = Schedule.objects.filter(
        member_id=member,
        date__gte=date.today()
    ).order_by('date', 'time')[:5]

    # Workout & Diet
    workout_plans = WorkoutPlan.objects.filter(member_id=member)
    diet_plans = DietPlan.objects.filter(member_id=member)

    # Notifications
    notifications = Notification.objects.filter(
        user_id=user
    ).order_by('-date')[:5]

    context = {
        'user': user,
        'user_name': request.session.get('user_name'),
        'current_membership': current_membership,
        'upcoming_schedules': upcoming_schedules,
        'workout_plans': workout_plans,
        'diet_plans': diet_plans,
        'notifications': notifications,
    }

    return render(request, 'member_dashboard.html', context)




# ==================== MEMBERSHIP PLAN MANAGEMENT ====================

@login_required_custom
def membership_plans(request):
    """View all membership plans"""
    plans = MembershipPlan.objects.all()
    
    context = {
        'plans': plans,
        'user_name': request.session.get('user_name'),
        'user_role': request.session.get('user_role'),
    }
    return render(request, 'membership_plans.html', context)

@login_required_custom
def create_membership_plan(request):
    """Create new membership plan (Admin only)"""
    if request.session.get('user_role') != 'ADMIN':
        messages.error(request, 'Unauthorized access')
        return redirect('member_dashboard')
    
    if request.method == 'POST':
        MembershipPlan.objects.create(
            plan_name=request.POST.get('plan_name'),
            duration=request.POST.get('duration'),
            price=request.POST.get('price')
        )
        messages.success(request, 'Membership plan created successfully')
        return redirect('membership_plans')
    
    return render(request, 'create_membership_plan.html', {
        'user_name': request.session.get('user_name')
    })

# ==================== PAYMENT & BILLING ====================

@login_required_custom
def make_payment(request, plan_id):
    """Process payment for membership plan"""
    plan = get_object_or_404(MembershipPlan, plan_id=plan_id)
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)
    member = Member.objects.get(member_id=user)
    
    if request.method == 'POST':
        payment = Payment.objects.create(
            member_id=member,
            amount=plan.price,
            method=request.POST.get('method'),
            date=date.today(),
            status='PAID'
        )
        
        # Update member's membership_id
        member.membership_id = plan.plan_id
        member.save()
        
        # Create notification for admin
        admin_users = User.objects.filter(role='ADMIN')
        for admin in admin_users:
            Notification.objects.create(
                user_id=admin,
                message=f"New payment of ${payment.amount} received from {user.name}",
                date=date.today(),
                status='UNREAD'
            )
        
        messages.success(request, 'Payment successful!')
        return redirect('member_dashboard')
    
    context = {
        'plan': plan,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'make_payment.html', context)

@login_required_custom
def payment_history(request):
    """View payment history"""
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)
    member = Member.objects.get(member_id=user)
    
    payments = Payment.objects.filter(member_id=member).order_by('-date')
    
    context = {
        'payments': payments,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'payment_history.html', context)

# ==================== SCHEDULE MANAGEMENT ====================

@login_required_custom
def view_schedules(request):
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)
    user_role = request.session.get('user_role')

    if user_role == 'TRAINER':
        trainer = Trainer.objects.get(trainer_id=user)
        schedules = Schedule.objects.filter(
            trainer_id=trainer
        ).order_by('date', 'time')

    elif user_role == 'MEMBER':
        # 🔥 MEMBERS SEE ALL SCHEDULES
        schedules = Schedule.objects.all().order_by('date', 'time')

    else:  # ADMIN
        schedules = Schedule.objects.all().order_by('date', 'time')

    return render(request, 'schedules.html', {
        'schedules': schedules,
        'user_name': request.session.get('user_name'),
        'user_role': user_role
    })

@login_required_custom
def create_schedule(request):
    """Create new schedule (Admin/Trainer only)"""
    if request.session.get('user_role') not in ['ADMIN', 'TRAINER']:
        messages.error(request, 'Unauthorized access')
        return redirect('member_dashboard')
    
    if request.method == 'POST':
        trainer_id = request.POST.get('trainer_id')
        trainer_user = User.objects.get(user_id=trainer_id)
        trainer = Trainer.objects.get(trainer_id=trainer_user)
        
        Schedule.objects.create(
            trainer_id=trainer,
            type=request.POST.get('type'),
            date=request.POST.get('date'),
            time=request.POST.get('time')
        )
        
        messages.success(request, 'Schedule created successfully')
        return redirect('view_schedules')
    
    trainers = Trainer.objects.select_related('trainer_id').all()
    context = {
        'trainers': trainers,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'create_schedule.html', context)

@login_required_custom
def book_schedule(request, schedule_id):
    if request.session.get('user_role') != 'MEMBER':
        messages.error(request, "Only members can book schedules")
        return redirect('view_schedules')

    user = User.objects.get(user_id=request.session.get('user_id'))
    member = Member.objects.get(member_id=user)

    schedule = get_object_or_404(Schedule, schedule_id=schedule_id)

    if schedule.member_id:
        messages.error(request, "This schedule is already booked")
        return redirect('view_schedules')

    schedule.member_id = member
    schedule.save()

    # 🔔 Optional Notification
    Notification.objects.create(
        user_id=schedule.trainer_id.trainer_id,
        message=f"{member.member_id.name} booked your {schedule.type} session",
        date=date.today(),
        status='UNREAD'
    )

    messages.success(request, "Session booked successfully")
    return redirect('view_schedules')


# ==================== WORKOUT & DIET PLAN MANAGEMENT ====================

@login_required_custom
def workout_plans(request):
    user = User.objects.get(user_id=request.session.get('user_id'))
    user_role = request.session.get('user_role')

    if user_role == 'MEMBER':
        member = Member.objects.get(member_id=user) 
        plans = WorkoutPlan.objects.filter(member_id=member)
    else:
        plans = WorkoutPlan.objects.all()

    return render(request, 'workout_plans.html', {
        'plans': plans,
        'user_name': request.session.get('user_name')
    })



@login_required_custom
def create_workout_plan(request, member_user_id):
    """Create workout plan for member (Trainer only)"""
    if request.session.get('user_role') != 'TRAINER':
        messages.error(request, 'Only trainers can create workout plans')
        return redirect('member_dashboard')
    
    member_user = get_object_or_404(User, user_id=member_user_id)
    member = get_object_or_404(Member, member_id=member_user)
    
    if request.method == 'POST':
        WorkoutPlan.objects.create(
            member_id=member,
            duration=request.POST.get('duration'),
            level=request.POST.get('level'),
            description=request.POST.get('description')
        )
        
        # Notify member
        Notification.objects.create(
            user_id=member_user,
            message=f"A new workout plan has been created for you",
            date=date.today(),
            status='UNREAD'
        )
        
        messages.success(request, 'Workout plan created successfully')
        return redirect('trainer_dashboard')
    
    context = {
        'member': member_user,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'create_workout_plan.html', context)

@login_required_custom
def diet_plans(request):
    user = User.objects.get(user_id=request.session.get('user_id'))
    user_role = request.session.get('user_role')

    if user_role == 'MEMBER':
        member = Member.objects.get(member_id=user) 
        plans = DietPlan.objects.filter(member_id=member)
    else:
        plans = DietPlan.objects.all()

    return render(request, 'diet_plans.html', {
        'plans': plans,
        'user_name': request.session.get('user_name')
    })

@login_required_custom
def create_diet_plan(request, member_user_id):
    if request.session.get('user_role') != 'TRAINER':
        messages.error(request, 'Only trainers can create diet plans')
        return redirect('member_dashboard')

    member_user = get_object_or_404(User, user_id=member_user_id)
    member = get_object_or_404(Member, user_id=member_user)

    if request.method == 'POST':
        DietPlan.objects.create(
            member_id=member,
            calorie_limit=request.POST.get('calorie_limit'),
            restrictions=request.POST.get('restrictions'),
            description=request.POST.get('description')
        )

        Notification.objects.create(
            user_id=member_user,
            message="A new diet plan has been created for you",
            date=date.today(),
            status='UNREAD'
        )

        messages.success(request, 'Diet plan created successfully')
        return redirect('trainer_dashboard')

    return render(request, 'create_diet_plan.html', {
        'member': member_user
    })


# ==================== MESSAGES & NOTIFICATIONS ====================

@login_required_custom
def notifications(request):
    """View all notifications"""
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)
    
    user_notifications = Notification.objects.filter(user_id=user).order_by('-date')
    
    
    context = {
        'notifications': user_notifications,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'notifications.html', context)

@login_required_custom
def messages_inbox(request):
    """View inbox and sent messages"""
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)
    
    received = Message.objects.filter(receiver_id=user).select_related('sender_id').order_by('-date', '-time')
    sent = Message.objects.filter(sender_id=user).select_related('receiver_id').order_by('-date', '-time')
    
    context = {
        'received': received,
        'sent': sent,
        'user_name': request.session.get('user_name')
    }
    return render(request, 'messages.html', context)

@login_required_custom
def send_message(request):
    user_id = request.session.get('user_id')
    user = User.objects.get(user_id=user_id)

    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        receiver = get_object_or_404(User, user_id=receiver_id)
        message_text = request.POST.get('message')

        # Save message
        Message.objects.create(
            sender_id=user,
            receiver_id=receiver,
            message=message_text,
            date=date.today(),
            time=datetime.now().time()
        )

        # Create notification (NO message_id)
        Notification.objects.create(
            user_id=receiver,
            message=f"New message from {user.name}",
            date=date.today(),
            status='UNREAD'
        )

        messages.success(request, 'Message sent successfully')
        return redirect('messages_inbox')

    users = User.objects.exclude(user_id=user_id)
    return render(request, 'send_message.html', {
        'users': users,
        'user_name': request.session.get('user_name')
    })

@login_required_custom
def view_message_from_notification(request, notification_id):
    notification = get_object_or_404(Notification, notification_id=notification_id)

    # Security check
    if notification.user_id.user_id != request.session.get('user_id'):
        messages.error(request, "Unauthorized access")
        return redirect('notifications')
    if not notification.message_id:
        messages.error(request, "This notification has no message.")
        return redirect('notifications')
    message = get_object_or_404(Message, message_id=notification.message_id)

    notification.status = 'READ'
    notification.save()

    return render(request, 'view_message.html', {
        'message': message,
        'user_name': request.session.get('user_name')
    })
