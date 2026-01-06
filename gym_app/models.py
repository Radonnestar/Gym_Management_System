# gym_app/models.py
# Copy this ENTIRE file to: gym_app/models.py

from django.db import models

class User(models.Model):
    """User model matching existing database"""
    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('TRAINER', 'Trainer'),
        ('MEMBER', 'Member'),
    ]
    
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]
    
    user_id = models.AutoField(primary_key=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    name = models.CharField(max_length=100)
    email = models.CharField(max_length=120, unique=True)
    password = models.CharField(max_length=255)
    age = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    height = models.FloatField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    street = models.CharField(max_length=150, null=True, blank=True)
    zipcode = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'users'
        managed = False

    def __str__(self):
        return f"{self.name} ({self.role})"


class Trainer(models.Model):
    """Trainer model matching existing database"""
    trainer_id = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column='trainer_id'
    )
    expertise = models.CharField(max_length=150, null=True, blank=True)
    experience = models.IntegerField(null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = 'trainers'
        managed = False

    def __str__(self):
        return f"Trainer: {self.trainer_id.name}"


class Member(models.Model):
    """Member model matching existing database"""
    member_id = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column='member_id'
    )
    membership_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = 'members'
        managed = False

    def __str__(self):
        return f"Member: {self.member_id.name}"


class MembershipPlan(models.Model):
    """Membership plan model matching existing database"""
    plan_id = models.AutoField(primary_key=True)
    plan_name = models.CharField(max_length=100, null=True, blank=True)
    duration = models.IntegerField(null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = 'membership_plans'
        managed = False

    def __str__(self):
        return f"{self.plan_name} - ${self.price}"


class Payment(models.Model):
    """Payment model matching existing database"""
    STATUS_CHOICES = [
        ('PAID', 'Paid'),
        ('PENDING', 'Pending'),
        ('FAILED', 'Failed'),
    ]
    
    payment_id = models.AutoField(primary_key=True)
    member_id = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        db_column='member_id'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    method = models.CharField(max_length=50, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, null=True, blank=True)

    class Meta:
        db_table = 'payments'
        managed = False

    def __str__(self):
        return f"Payment #{self.payment_id} - ${self.amount}"


class Schedule(models.Model):
    """Schedule model matching existing database"""
    schedule_id = models.AutoField(primary_key=True)
    member_id = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        db_column='member_id',
        null=True,
        blank=True
    )
    trainer_id = models.ForeignKey(
        Trainer,
        on_delete=models.CASCADE,
        db_column='trainer_id',
        null=True,
        blank=True
    )
    date = models.DateField(null=True, blank=True)
    time = models.TimeField(null=True, blank=True)
    type = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'schedules'
        managed = False

    def __str__(self):
        return f"Schedule #{self.schedule_id} - {self.type}"


class WorkoutPlan(models.Model):
    """Workout plan model matching existing database"""
    workout_id = models.AutoField(primary_key=True)
    member_id = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        db_column='member_id',
        null=True,
        blank=True
    )
    description = models.TextField(null=True, blank=True)
    duration = models.IntegerField(null=True, blank=True)
    level = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'workout_plans'
        managed = False

    def __str__(self):
        return f"Workout Plan #{self.workout_id}"


class DietPlan(models.Model):
    """Diet plan model matching existing database"""
    diet_id = models.AutoField(primary_key=True)
    member_id = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        db_column='member_id',
        null=True,
        blank=True
    )
    calorie_limit = models.IntegerField(null=True, blank=True)
    restrictions = models.TextField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'diet_plans'
        managed = False

    def __str__(self):
        return f"Diet Plan #{self.diet_id}"


class Message(models.Model):
    """Message model matching existing database"""
    message_id = models.AutoField(primary_key=True)
    sender_id = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        db_column='sender_id',
        null=True,
        blank=True
    )
    receiver_id = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_messages',
        db_column='receiver_id',
        null=True,
        blank=True
    )
    message = models.TextField(null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    time = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = 'messages'
        managed = False

    def __str__(self):
        return f"Message #{self.message_id}"


class Notification(models.Model):
    """Notification model matching existing database"""
    STATUS_CHOICES = [
        ('READ', 'Read'),
        ('UNREAD', 'Unread'),
    ]
    
    notification_id = models.AutoField(primary_key=True)
    user_id = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        db_column='user_id',
        null=True,
        blank=True
    )
    message = models.TextField(null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, null=True, blank=True)

    class Meta:
        db_table = 'notifications'
        managed = False

    def __str__(self):
        return f"Notification #{self.notification_id}"