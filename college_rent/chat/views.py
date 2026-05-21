from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Message

@login_required
def chat_room(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('timestamp')
    
    # Mark messages as read
    Message.objects.filter(sender=other_user, receiver=request.user, is_read=False).update(is_read=True)
    
    return render(request, 'chat/chat_room.html', {
        'other_user': other_user,
        'chat_messages': messages
    })

@login_required
def send_message(request, user_id):
    if request.method == 'POST':
        receiver = get_object_or_404(User, id=user_id)
        content = request.POST.get('content')
        if content:
            Message.objects.create(sender=request.user, receiver=receiver, content=content)
            
        if request.headers.get('HX-Request'):
             # If HTMX, we might want to return the updated message list or just a success
             return redirect('get_messages', user_id=user_id)
             
        return redirect('chat_room', user_id=user_id)
    return redirect('home')

@login_required
def get_messages(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('timestamp')
    
    # Mark messages as read
    Message.objects.filter(sender=other_user, receiver=request.user, is_read=False).update(is_read=True)
    
    return render(request, 'chat/message_list.html', {
        'chat_messages': messages,
        'other_user': other_user
    })

@login_required
def inbox(request):
    # Get all users the current user has chatted with
    sent_to = Message.objects.filter(sender=request.user).values_list('receiver', flat=True)
    received_from = Message.objects.filter(receiver=request.user).values_list('sender', flat=True)
    
    user_ids = set(list(sent_to) + list(received_from))
    chat_users = User.objects.filter(id__in=user_ids)
    
    return render(request, 'chat/inbox.html', {
        'chat_users': chat_users
    })
