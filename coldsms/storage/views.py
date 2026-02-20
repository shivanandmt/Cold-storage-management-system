from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import StorageUnit, Booking
from django.contrib.auth.models import User
from django.db.models import Q
from datetime import datetime
import random
import string
from decimal import Decimal

def is_not_authenticated(user):
    return not user.is_authenticated

def is_admin(user):
    return user.is_staff

def home(request):
    context = {}
    if request.user.is_authenticated:
        # Get available storage units
        available_units = StorageUnit.objects.filter(is_available=True)
        # Get user's active bookings
        user_bookings = Booking.objects.filter(user=request.user, status__in=['pending', 'approved'])
        context = {
            'available_units': available_units,
            'user_bookings': user_bookings,
        }
    return render(request, 'storage/home.html', context)

def about(request):
    return render(request, 'storage/about.html')

@user_passes_test(is_not_authenticated, login_url='home')
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None and not user.is_staff:
            login(request, user)
            messages.success(request, 'Login successful!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password!')
    return render(request, 'storage/login.html')

def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, 'Admin login successful!')
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid admin credentials!')
    return render(request, 'storage/admin_login.html')

def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('home')

@user_passes_test(is_not_authenticated, login_url='home')
def user_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return redirect('user_register')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('user_register')
        
        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        messages.success(request, 'Registration successful! Welcome to our platform.')
        return redirect('home')
    
    return render(request, 'storage/register.html')

@login_required
def dashboard(request):
    user_bookings = Booking.objects.filter(user=request.user).order_by('-start_date')
    return render(request, 'storage/dashboard.html', {'bookings': user_bookings})

@login_required
def book_storage(request):
    if request.method == 'POST':
        storage_id = request.POST.get('storage_id')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        storage_capacity = request.POST.get('storage_capacity')
        
        try:
            storage_unit = StorageUnit.objects.get(id=storage_id)
            
            # Convert string dates to datetime objects
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Convert storage_capacity to Decimal
            storage_capacity = Decimal(storage_capacity)
            
            # Calculate total days
            total_days = (end_date - start_date).days + 1
            
            # Calculate total price
            total_price = total_days * storage_unit.price_per_day
            
            # Create booking
            booking = Booking.objects.create(
                user=request.user,
                storage_unit=storage_unit,
                start_date=start_date,
                end_date=end_date,
                storage_capacity=storage_capacity,
                total_price=total_price
            )
            
            messages.success(request, 'Storage unit booked successfully!')
            return redirect('dashboard')
            
        except StorageUnit.DoesNotExist:
            messages.error(request, 'Storage unit not found!')
        except ValueError:
            messages.error(request, 'Invalid storage capacity value!')
        except Exception as e:
            messages.error(request, f'Error booking storage: {str(e)}')
    
    storage_units = StorageUnit.objects.filter(is_available=True)
    return render(request, 'storage/book_storage.html', {'storage_units': storage_units})

@login_required
def change_password(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(old_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('change_password')
        
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
            return redirect('change_password')
        
        request.user.set_password(new_password)
        request.user.save()
        
        # Re-authenticate user after password change
        user = authenticate(request, username=request.user.username, password=new_password)
        if user is not None:
            login(request, user)
        
        messages.success(request, 'Password changed successfully')
        return redirect('dashboard')
    
    return render(request, 'storage/change_password.html')

@login_required
def storage_view(request):
    storage_units = StorageUnit.objects.all()
    return render(request, 'storage/storage_view.html', {'storage_units': storage_units})

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    # Get all storage units and bookings
    storage_units = StorageUnit.objects.all()
    bookings = Booking.objects.all().order_by('-start_date')
    
    # Calculate statistics
    total_units = storage_units.count()
    available_units = storage_units.filter(is_available=True).count()
    pending_bookings = bookings.filter(status='pending').count()
    total_bookings = bookings.count()
    
    context = {
        'storage_units': storage_units,
        'bookings': bookings,
        'total_units': total_units,
        'available_units': available_units,
        'pending_bookings': pending_bookings,
        'total_bookings': total_bookings,
    }
    
    return render(request, 'storage/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def update_booking_status(request, booking_id):
    if request.method == 'POST':
        booking = Booking.objects.get(id=booking_id)
        new_status = request.POST.get('status')
        
        if new_status in ['approved', 'rejected']:
            booking.status = new_status
            booking.save()
            
            if new_status == 'approved':
                # Update storage unit availability
                storage_unit = booking.storage_unit
                storage_unit.is_available = False
                storage_unit.save()
            
            messages.success(request, f'Booking {new_status} successfully!')
        else:
            messages.error(request, 'Invalid status!')
    
    return redirect('admin_dashboard')

@user_passes_test(is_admin)
def add_storage_unit(request):
    if request.method == 'POST':
        storage_id = request.POST.get('storage_id')
        storage_name = request.POST.get('storage_name')
        capacity = request.POST.get('capacity')
        temperature = request.POST.get('temperature')
        price_per_day = request.POST.get('price_per_day')
        location = request.POST.get('location')
        is_available = request.POST.get('is_available') == 'on'
        image = request.FILES.get('image')
        
        StorageUnit.objects.create(
            storage_id=storage_id,
            storage_name=storage_name,
            capacity=capacity,
            temperature=temperature,
            price_per_day=price_per_day,
            location=location,
            is_available=is_available,
            image=image
        )
        messages.success(request, 'Storage unit added successfully!')
        return redirect('admin_dashboard')
    
    return render(request, 'storage/add_storage_unit.html')

@user_passes_test(is_admin)
def edit_storage_unit(request, unit_id):
    unit = get_object_or_404(StorageUnit, id=unit_id)
    
    if request.method == 'POST':
        unit.storage_id = request.POST.get('storage_id')
        unit.storage_name = request.POST.get('storage_name')
        unit.capacity = request.POST.get('capacity')
        unit.temperature = request.POST.get('temperature')
        unit.price_per_day = request.POST.get('price_per_day')
        unit.location = request.POST.get('location')
        unit.is_available = request.POST.get('is_available') == 'on'
        
        # Handle image upload
        if 'image' in request.FILES:
            unit.image = request.FILES['image']
        
        # Validate capacity changes
        try:
            if float(unit.capacity) < unit.get_used_capacity():
                messages.error(request, 'New capacity cannot be less than currently used capacity!')
                return render(request, 'storage/edit_storage_unit.html', {'unit': unit})
        except ValueError:
            messages.error(request, 'Invalid capacity value!')
            return render(request, 'storage/edit_storage_unit.html', {'unit': unit})
        
        unit.save()
        messages.success(request, 'Storage unit updated successfully!')
        return redirect('admin_dashboard')
    
    return render(request, 'storage/edit_storage_unit.html', {'unit': unit})

@user_passes_test(is_admin)
def delete_storage_unit(request, unit_id):
    unit = get_object_or_404(StorageUnit, id=unit_id)
    unit.delete()
    messages.success(request, 'Storage unit deleted successfully!')
    return redirect('admin_dashboard')

@user_passes_test(is_admin)
def delete_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    booking.delete()
    messages.success(request, 'Booking deleted successfully!')
    return redirect('admin_dashboard')

@user_passes_test(is_admin)
def user_list(request):
    users = User.objects.filter(is_staff=False).order_by('username')
    context = {
        'users': users,
        'total_users': users.count(),
    }
    return render(request, 'storage/user_list.html', context)

@user_passes_test(is_admin)
def user_detail(request, user_id):
    user = get_object_or_404(User, id=user_id, is_staff=False)
    user_bookings = Booking.objects.filter(user=user).order_by('-created_at')
    
    context = {
        'user_detail': user,
        'bookings': user_bookings,
        'total_bookings': user_bookings.count(),
    }
    return render(request, 'storage/user_detail.html', context)

@user_passes_test(is_admin)
def edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id, is_staff=False)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        is_active = request.POST.get('is_active') == 'on'
        
        # Check if username already exists (excluding current user)
        if User.objects.filter(username=username).exclude(id=user_id).exists():
            messages.error(request, 'Username already exists!')
            return redirect('user_list')
        
        # Check if email already exists (excluding current user)
        if User.objects.filter(email=email).exclude(id=user_id).exists():
            messages.error(request, 'Email already exists!')
            return redirect('user_list')
        
        user.username = username
        user.email = email
        user.is_active = is_active
        user.save()
        
        messages.success(request, f'User {username} updated successfully!')
        return redirect('user_list')
    
    return redirect('user_list')

@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id, is_staff=False)
    username = user.username
    
    # Delete all bookings associated with this user
    Booking.objects.filter(user=user).delete()
    
    # Delete the user
    user.delete()
    
    messages.success(request, f'User {username} deleted successfully!')
    return redirect('user_list')

def generate_reset_code():
    """Generate a random 6-digit code for password reset"""
    return ''.join(random.choices(string.digits, k=6))

@user_passes_test(is_not_authenticated, login_url='home')
def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            # Generate a reset code
            reset_code = generate_reset_code()
            # Store the reset code in the session
            request.session['reset_code'] = reset_code
            request.session['reset_email'] = email
            
            # In a real application, you would send this code via email
            # For now, we'll just show it in a message
            messages.success(request, f'Password reset code has been sent to your email: {reset_code}')
            return redirect('reset_password')
        except User.DoesNotExist:
            messages.error(request, 'No user found with this email address.')
    
    return render(request, 'storage/forgot_password.html')

@user_passes_test(is_not_authenticated, login_url='home')
def reset_password(request):
    if 'reset_code' not in request.session or 'reset_email' not in request.session:
        messages.error(request, 'Invalid password reset request.')
        return redirect('forgot_password')
    
    if request.method == 'POST':
        code = request.POST.get('code')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if code != request.session['reset_code']:
            messages.error(request, 'Invalid reset code.')
            return render(request, 'storage/reset_password.html')
        
        if new_password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'storage/reset_password.html')
        
        try:
            user = User.objects.get(email=request.session['reset_email'])
            user.set_password(new_password)
            user.save()
            
            # Clear the session
            del request.session['reset_code']
            del request.session['reset_email']
            
            messages.success(request, 'Password has been reset successfully. Please login with your new password.')
            return redirect('user_login')
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
            return redirect('forgot_password')
    
    return render(request, 'storage/reset_password.html')

@login_required
def delete_user_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        booking.delete()
        messages.success(request, 'Booking deleted successfully!')
        return redirect('dashboard')
    return redirect('dashboard')

@login_required
def edit_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        storage_capacity = request.POST.get('storage_capacity')
        
        try:
            # Convert string dates to datetime objects
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Convert storage_capacity to Decimal
            storage_capacity = Decimal(storage_capacity)
            
            # Calculate total days
            total_days = (end_date - start_date).days + 1
            
            # Calculate total price
            total_price = total_days * booking.storage_unit.price_per_day
            
            # Update booking
            booking.start_date = start_date
            booking.end_date = end_date
            booking.storage_capacity = storage_capacity
            booking.total_price = total_price
            booking.save()
            
            messages.success(request, 'Booking updated successfully!')
            return redirect('dashboard')
            
        except ValueError:
            messages.error(request, 'Invalid date or capacity value!')
        except Exception as e:
            messages.error(request, f'Error updating booking: {str(e)}')
    
    storage_units = StorageUnit.objects.filter(is_available=True)
    return render(request, 'storage/edit_booking.html', {'booking': booking, 'storage_units': storage_units})
