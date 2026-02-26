from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from .models import Message
from .forms import MessageForm
from accounts.models import User

@login_required
def chat_list(request):
    users = User.objects.exclude(id=request.user.id)
    dashboard_url = '/'
    if hasattr(request.user, 'profile'):
        if request.user.profile.role == 'donor':
            dashboard_url = '/donor/dashboard/'
        elif request.user.profile.role == 'receiver':
            dashboard_url = '/receiver/dashboard/'
        elif request.user.profile.role == 'admin':
            dashboard_url = '/adminpanel/dashboard/'
    return render(request, 'chat/chat_list.html', {'users': users, 'dashboard_url': dashboard_url})

@login_required
def chat(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    users = User.objects.exclude(id=request.user.id)
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('timestamp')

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.sender = request.user
            message.receiver = other_user
            message.save()
            return redirect('chat:chat', user_id=user_id)
    else:
        form = MessageForm()

    return render(request, 'chat/chat.html', {
        'other_user': other_user,
        'messages': messages,
        'current_user': request.user,
        'form': form,
        'users': users
    })

@login_required
def get_messages(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    last_message_id = request.GET.get('last_message_id', 0)

    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).filter(id__gt=last_message_id).order_by('timestamp')

    messages_data = []
    for message in messages:
        messages_data.append({
            'id': message.id,
            'content': message.content,
            'timestamp': message.timestamp.strftime('%b %d, %I:%M %p'),
            'is_sent': message.sender == request.user,
        })

    return JsonResponse({'messages': messages_data})
