from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserStats
from datetime import date, timedelta

@receiver(post_save, sender='core.XXXActivityModelXXX')  # ← CHANGE XXXActivityModelXXX to YOUR actual model!
def update_user_stats(sender, instance, created, **kwargs):
    if created and hasattr(instance, 'user'):  # Only if activity has user
        stats, _ = UserStats.objects.get_or_create(user=instance.user)
        stats.points += 10
        today = date.today()
        
        if stats.last_activity == (today - timedelta(days=1)):
            stats.streak_days += 1
        elif stats.last_activity != today:
            stats.streak_days = 1
        stats.last_activity = today
        
        if stats.points >= 500: stats.badge_level = "Gold"
        elif stats.points >= 100: stats.badge_level = "Silver"
        stats.save()

@receiver(post_save, sender=User)
def create_user_stats(sender, instance, created, **kwargs):
    if created:
        UserStats.objects.get_or_create(user=instance)
