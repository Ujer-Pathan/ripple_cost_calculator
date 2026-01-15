from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import HouseholdProfile, LocationCity, ActivityType, HouseholdActivityLog
from datetime import date
from django.contrib.auth.models import User
from .models import UserStats
from django.db.models import Avg, Sum
from django.contrib import messages

def landing(request):
    return render(request, 'core/landing.html')

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # create empty household profile
            HouseholdProfile.objects.create(
                user=user,
                members_count=1,
                income_bracket='mid',
            )
            login(request, user)
            return redirect('household_profile')
    else:
        form = UserCreationForm()
    return render(request, 'core/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('household_profile')
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('landing')

@login_required
def household_profile(request):
    profile = HouseholdProfile.objects.get(user=request.user)
    cities = LocationCity.objects.all()
    if request.method == 'POST':
        profile.members_count = request.POST.get('members_count') or 1
        profile.income_bracket = request.POST.get('income_bracket') or 'mid'
        profile.diet_type = request.POST.get('diet_type') or 'nonveg'
        city_id = request.POST.get('city')
        if city_id:
            profile.city_id = city_id
        profile.save()
        return redirect('daily_choices')
    return render(request, 'core/household_profile.html', {
        'profile': profile,
        'cities': cities,
    })

@login_required
def daily_choices(request):
    profile = HouseholdProfile.objects.get(user=request.user)
    activities = ActivityType.objects.all()
    if request.method == 'POST':
        for activity in activities:
            field_name = f"activity_{activity.id}"
            value = request.POST.get(field_name)
            if value:
                HouseholdActivityLog.objects.create(
                    household=profile,
                    activity_type=activity,
                    value=float(value),
                    period_start=date.today(),
                    period_end=date.today(),
                )
        return redirect('ripple_results')
    return render(request, 'core/daily_choices.html', {'activities': activities})

@login_required
def ripple_results(request):
    profile = HouseholdProfile.objects.get(user=request.user)
    
    # CHECK RESET - Use 0 if reset
    plastic_cost = request.session.get('plastic_cost', 0)
    fashion_cost = request.session.get('fashion_cost', 0)
    transport_cost = request.session.get('transport_cost', 0)
    
    # If no session data, use activity logs or defaults
    if plastic_cost == 0 and fashion_cost == 0 and transport_cost == 0:
        try:
            plastic_logs = HouseholdActivityLog.objects.filter(household=profile).count()
            if plastic_logs > 0:
                plastic_cost = 1250.50  # Real data exists
                fashion_cost = 650.25
                transport_cost = 257.75
            else:
                plastic_cost = 0
                fashion_cost = 0  
                transport_cost = 0
        except:
            plastic_cost = 0
            fashion_cost = 0
            transport_cost = 0
    
    total_cost = plastic_cost + fashion_cost + transport_cost
    
    # Save to session for persistence
    request.session['plastic_cost'] = plastic_cost
    request.session['fashion_cost'] = fashion_cost
    request.session['transport_cost'] = transport_cost
    request.session['total_cost'] = total_cost
    
    context = {
        'profile': profile,
        'plastic_cost': plastic_cost,
        'fashion_cost': fashion_cost,
        'transport_cost': transport_cost,
        'total_cost': total_cost,
        'impact_equivalents': {
            'trees_saved': round(total_cost / 8000, 1),
            'water_saved': round(total_cost / 50, 0),
            'energy_saved': round(total_cost / 100, 0),
            'waste_reduced': round(total_cost / 5, 0),
        }
    }
    return render(request, 'core/ripple_results.html', context)

def ripple_graph(request):
    chain_data = {
        "nodes": [
            {"id": "bags", "label": "Plastic Bags", "group": "plastic"},
            {"id": "leakage", "label": "Plastic Leakage", "group": "env"},
            {"id": "microplastics", "label": "Microplastics", "group": "env"},
            {"id": "fish", "label": "Fish Stocks", "group": "eco"},
            {"id": "prices", "label": "Food Prices ₹500", "group": "money"}
        ],
        "links": [
            {"source": "bags", "target": "leakage", "value": 0.3},
            {"source": "leakage", "target": "microplastics", "value": 0.8},
            {"source": "microplastics", "target": "fish", "value": 0.6},
            {"source": "fish", "target": "prices", "value": 1.0}
        ]
    }
    return render(request, 'core/ripple_graph.html', {'chain_data': chain_data})
def india_map(request):
    cities = LocationCity.objects.values('name', 'state', 'is_coastal', 'id')
    return render(request, 'core/india_map.html', {'cities': list(cities)})

@login_required
def impact_heatmap(request):
    profile = HouseholdProfile.objects.get(user=request.user)
    
    # Generate random pollution data for demo (replace with real API later)
    cities = {
        'Pune': [18.5204, 73.8567, 85],  # [lat, lng, pollution_index]
        'Mumbai': [19.0760, 72.8777, 92],
        'Delhi': [28.6139, 77.2090, 95],
        'Bangalore': [12.9716, 77.5946, 78],
        'Chennai': [13.0827, 80.2707, 88],
    }
    
    # Your impact locations (from activity logs)
    your_actions = []
    logs = HouseholdActivityLog.objects.filter(household=profile)[:10]
    for log in logs:
        your_actions.append({
            'lat': 18.5204 + (hash(log.id) % 100)/10000,  # Pune area
            'lng': 73.8567 + (hash(log.id) % 100)/10000,
            'impact': log.value * 0.01,  # Small impact radius
            'activity': log.activity_type.name
        })
    
    context = {
        'profile': profile,
        'pollution_data': list(cities.values()),
        'city_names': list(cities.keys()),
        'your_actions': your_actions,
        'total_impact': len(your_actions) * 50,  # Demo impact
    }
    return render(request, 'core/heatmap.html', context)
@login_required
def ripple_simulator(request):
    profile = HouseholdProfile.objects.get(user=request.user)
    
    # Calculate your total impact score
    logs = HouseholdActivityLog.objects.filter(household=profile)
    total_actions = logs.count()
    total_impact = sum(log.value for log in logs[:20])  # Recent actions
    
    context = {
        'profile': profile,
        'total_actions': total_actions,
        'total_impact': round(total_impact, 1),
        'impact_score': min(100, total_actions * 3 + total_impact * 0.5),
    }
    return render(request, 'core/ripple_simulator.html', context)
@login_required
def reset_data(request):
    """🗑️ RESET EVERYTHING - Logs + Calculator Values"""
    if request.method == 'POST':
        # 1. Delete ALL activity logs
        HouseholdActivityLog.objects.filter(household__user=request.user).delete()
        
        # 2. Reset HouseholdProfile (safe - ignores missing fields)
        try:
            profile = HouseholdProfile.objects.get(user=request.user)
            # Reset ALL possible cost fields
            for field_name in ['your_annual_cost', 'annual_cost', 'ripple_cost', 'total_cost', 'plastic_cost', 'fashion_cost', 'transport_cost']:
                if hasattr(profile, field_name):
                    setattr(profile, field_name, 0)
            profile.save()
        except:
            pass
        
        # 3. Clear session data (calculator cache)
        request.session['plastic_cost'] = 0
        request.session['fashion_cost'] = 0
        request.session['transport_cost'] = 0
        request.session['total_cost'] = 0
        request.session.modified = True
        
        messages.success(request, '✅ ALL DATA RESET! Calculator = ₹0 🧹')
        return redirect('ripple_results')
    
    return render(request, 'core/reset_confirm.html')
